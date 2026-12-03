"""Local, receipt-gated multi-teacher distillation of Russian lexical polarity.

The supervised object is one Russian term and its NEG/NEUT/POS polarity.
Audio activity, implication, language detection and generation have different
input/label contracts and remain separate. No downloads or deletions.
"""

import argparse
import csv
import fcntl
import hashlib
import io
import json
import math
import os
import random
import re
import tempfile
from collections import Counter, defaultdict
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

FAMILY = "ru_lexical_polarity_v1"
CLASSES = ("negative", "neutral", "positive")
TEACHERS = ("rubert_tiny_sentiment_int8", "polsentilex_human_votes")
POL_HASH = "0b476e467938b5c1a3ea0908ae0427a37073b336b3e3387816df2c6ceb1decee"
GOLD_HASH = "33270b10a8dfd53892b7333355282a57aadf4d5b608e2f10b577da955aca8e92"
NEURAL_HASH = "a824418c57cca8ee64b6ed883d8c2623a5fb3e9b62ea714490b7aab85b60ab8a"
GOLD_SOURCE = "https://github.com/dkulagin/kartaslov/blob/261eb5a10f558da87c5d8c0bfc51c3cd79719799/dataset/kartaslovsent/kartaslovsent.csv"
DIM, EPOCHS, SEED = 2048, 14, 37029
# Set before the first real holdout was scored. These are release gates, not measured scores.
GATES = {
    "min_train_per_class": 20,
    "min_gold_per_class": 10,
    "min_gold_macro_f1": 0.60,
    "max_gap_from_best_teacher": 0.07,
    "min_worst_teacher_agreement": 0.60,
    "max_active_macro_f1_drop": 0.015,
}
PROTOCOL = "ru-term/softmax-char2-4/1"
COVERAGE = {
    TEACHERS[0]: (
        FAMILY,
        "eligible",
        "Russian term; independent sigmoid class scores renormalized to a simplex.",
    ),
    TEACHERS[1]: (
        FAMILY,
        "eligible",
        "Russian term; three bins of human polarity votes with additive 0.5 smoothing.",
    ),
    "mMARCO multilingual cross-encoder": (
        "passage_ranking",
        "hold",
        "Query/document relevance needs query-level MRR and production recall coverage.",
    ),
    "ML-SentiCon": (
        "es_lexical_polarity",
        "hold",
        "Spanish inputs need their own independent Spanish gold set.",
    ),
    "Silero VAD": (
        "voice_activity_16khz",
        "hold",
        "Audio frames and speech/silence labels need separate recordings and a streaming evaluation.",
    ),
    "RuBERT tiny NLI": (
        "ru_pair_entailment",
        "hold",
        "Ordered premise/hypothesis and binary entailment need a separate labelled pair cohort.",
    ),
    "fastText language ID": (
        "language_identification",
        "hold",
        "Language labels cannot be projected into polarity.",
    ),
    "Tesseract rus/spa": (
        "optical_character_recognition",
        "hold",
        "Page images and character error rate require a separate student and corpus.",
    ),
    "ctx-14b-1m and generative GGUF roles": (
        "generative_roles",
        "hold",
        "Text generation, base context and tool/authorization contracts lack a parity benchmark here.",
    ),
    "night_preference": (
        "interface_preference",
        "hold",
        "Teacher target is the owner's star rating conditioned on the interface context.",
    ),
}


def coverage():
    items = {
        name: {"family": row[0], "status": row[1], "reason": row[2]}
        for name, row in COVERAGE.items()
    }
    path = Path(__file__).resolve().parent.parent / "model_map.json"
    try:
        entries = json.loads(path.read_text(encoding="utf-8"))
        for entry in entries:
            if isinstance(entry, dict) and isinstance(entry.get("name"), str):
                items.setdefault(
                    entry["name"],
                    {
                        "family": entry.get("fn_role", "other"),
                        "status": "hold",
                        "reason": "Registered route has no separate parity benchmark and verified replacement in this lexical protocol.",
                        "repository": entry.get("repo"),
                    },
                )
    except (OSError, ValueError, TypeError):
        pass
    return items


def _bytes(obj):
    return json.dumps(
        obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _root(root):
    return (
        Path(root or os.getenv("NOX_ROOT", "/workspace/nox"))
        / "state"
        / "night_distill"
    )


def _atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, path)
        descriptor = os.open(path.parent, os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    finally:
        temporary.unlink(missing_ok=True)


@contextmanager
def _locked(path):
    path.mkdir(parents=True, exist_ok=True)
    with (path / "state.lock").open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def _state(path):
    index = path / "state.json"
    if not index.exists():
        return {"active": None, "history": [], "last": None}
    value = json.loads(index.read_bytes())
    if (
        not isinstance(value, dict)
        or not isinstance(value.get("history"), list)
        or "active" not in value
        or "last" not in value
    ):
        raise ValueError("invalid distillation state")
    return value


def _object(path, group, digest):
    if not isinstance(digest, str) or not re.fullmatch("[a-f0-9]{64}", digest):
        raise ValueError("invalid content address")
    raw = (path / group / (digest + ".json")).read_bytes()
    if _sha(raw) != digest:
        raise ValueError("content hash mismatch")
    return json.loads(raw)


def _write_object(path, group, value):
    raw = _bytes(value)
    digest = _sha(raw)
    address = path / group / (digest + ".json")
    if not address.exists():
        _atomic(address, raw)
    else:
        _object(path, group, digest)
    return digest


def _normal(text):
    return " ".join(text.casefold().replace("ё", "е").split())


def _group(text):
    # Exact, case and common short-prefix morphological variants cannot cross train/eval.
    return _normal(text)[:5]


@lru_cache(maxsize=16384)
def _features(text):
    word = "^" + _normal(text) + "$"
    grams = Counter()
    for width in (2, 3, 4):
        for i in range(len(word) - width + 1):
            key = int.from_bytes(
                hashlib.blake2s(word[i : i + width].encode(), digest_size=4).digest(),
                "little",
            )
            grams[key % DIM] += 1.0
    norm = math.sqrt(sum(a * a for a in grams.values())) or 1.0
    return tuple((index, value / norm) for index, value in grams.items())


def _output(weights, bias, features):
    z = [b + sum(w[i] * x for i, x in features) for w, b in zip(weights, bias)]
    peak = max(z)
    u = [math.exp(v - peak) for v in z]
    total = sum(u)
    return [v / total for v in u]


def predict(model, text):
    if model["family"] != FAMILY or tuple(model["labels"]) != CLASSES:
        raise ValueError("incompatible student ontology")
    values = _output(model["weights"], model["bias"], _features(text))
    return dict(zip(CLASSES, values))


def _target(vector):
    if not isinstance(vector, (list, tuple)) or len(vector) != len(CLASSES):
        raise ValueError("teacher label dimension mismatch")
    if any(
        type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 1
        for v in vector
    ):
        raise ValueError("invalid teacher distribution")
    if abs(sum(vector) - 1) > 1e-5:
        raise ValueError("teacher distribution must be normalized")
    return vector


def _validate(train, holdout):
    seen = set()
    training_groups = set()
    counts = Counter()
    golds = Counter()
    for segment, rows in (("train", train), ("holdout", holdout)):
        for row in rows:
            text = row["text"]
            targets = row["teachers"]
            if not isinstance(text, str) or not 1 < len(text.strip()) <= 120:
                raise ValueError("invalid lexical term")
            key = _normal(text)
            if key in seen:
                raise ValueError("duplicate term across corpus")
            seen.add(key)
            if (
                row.get("family") != FAMILY
                or tuple(row.get("labels", ())) != CLASSES
                or set(targets) != set(TEACHERS)
            ):
                raise ValueError("incompatible teacher ontology or missing teacher")
            for v in targets.values():
                _target(v)
            if segment == "train":
                if "gold" in row:
                    raise ValueError("gold labels may only enter evaluation")
                training_groups.add(_group(text))
                counts[max(range(3), key=targets[TEACHERS[1]].__getitem__)] += 1
            else:
                if _group(text) in training_groups:
                    raise ValueError("train/holdout group overlap")
                if row.get("gold") not in CLASSES:
                    raise ValueError("missing independent gold label")
                golds[row["gold"]] += 1
    if (
        min(counts[i] for i in range(3)) < GATES["min_train_per_class"]
        or min(golds[k] for k in CLASSES) < GATES["min_gold_per_class"]
    ):
        raise ValueError("insufficient balanced train/holdout samples")


def _train(rows):
    weights = [[0.0] * DIM for _ in CLASSES]
    bias = [0.0] * 3
    rng = random.Random(SEED)
    data = [
        (
            _features(r["text"]),
            [
                sum(r["teachers"][t][i] for t in TEACHERS) / len(TEACHERS)
                for i in range(3)
            ],
        )
        for r in rows
    ]
    for epoch in range(EPOCHS):
        rng.shuffle(data)
        rate = 0.40 / (1 + epoch * 0.12)
        for features, soft in data:
            probs = _output(weights, bias, features)
            for i in range(3):
                delta = rate * (soft[i] - probs[i])
                bias[i] += delta
                for j, x in features:
                    weights[i][j] += delta * x
    return {
        "protocol": PROTOCOL,
        "family": FAMILY,
        "labels": list(CLASSES),
        "weights": [[round(v, 7) for v in w] for w in weights],
        "bias": [round(b, 7) for b in bias],
        "dim": DIM,
        "epochs": EPOCHS,
        "seed": SEED,
    }


def _score(gold, pred):
    conf = [[0] * 3 for _ in CLASSES]
    for a, b in zip(gold, pred):
        conf[a][b] += 1
    f1 = []
    for i in range(3):
        tp = conf[i][i]
        den = sum(conf[i]) + sum(row[i] for row in conf)
        f1.append(2 * tp / den if den else 0)
    return {
        "n": len(gold),
        "accuracy": sum(conf[i][i] for i in range(3)) / len(gold),
        "macro_f1": sum(f1) / 3,
        "per_class_f1": dict(zip(CLASSES, f1)),
        "confusion_rows_gold": conf,
    }


def _metrics(model, rows):
    gold = [CLASSES.index(r["gold"]) for r in rows]
    predicted = [
        max(
            range(3),
            key=_output(
                model["weights"], model["bias"], _features(r["text"])
            ).__getitem__,
        )
        for r in rows
    ]
    per_teacher = {}
    for name in TEACHERS:
        votes = [max(range(3), key=r["teachers"][name].__getitem__) for r in rows]
        agreement = sum(a == b for a, b in zip(votes, predicted)) / len(votes)
        per_teacher[name] = {
            "agreement_with_student": agreement,
            "against_gold": _score(gold, votes),
        }
    return {
        "student": _score(gold, predicted),
        "teachers": per_teacher,
        "worst_teacher_agreement": min(
            x["agreement_with_student"] for x in per_teacher.values()
        ),
    }


def _receipt_valid(path, receipt_sha, student_sha):
    receipt = _object(path, "receipts", receipt_sha)
    if not receipt["gate"]["accepted"] or receipt["student_sha256"] != student_sha:
        return False
    student = _object(path, "students", student_sha)
    return student.get("family") == receipt.get("family") == FAMILY


def verify_acceptance(root, receipt_sha, student_sha):
    path = _root(root)
    try:
        active = _state(path)["active"]
        return bool(
            active
            and active["receipt_sha"] == receipt_sha
            and active["student_sha256"] == student_sha
            and _receipt_valid(path, receipt_sha, student_sha)
        )
    except (OSError, ValueError, KeyError, TypeError):
        return False


def predict_if_active(root, term):
    """A verified lexical hint only; no human-state inference and no score on compound input."""
    if not isinstance(term, str) or not re.fullmatch(
        r"[А-Яа-яЁё]{2,48}(?:-[А-Яа-яЁё]{2,48})?", term
    ):
        return None
    path = _root(root)
    try:
        active = _state(path)["active"]
        if not active or not _receipt_valid(
            path, active["receipt_sha"], active["student_sha256"]
        ):
            return None
        student = _object(path, "students", active["student_sha256"])
        scores = predict(student, term)
        return {
            "status": "signal",
            "scope": "isolated_ru_term",
            "target": "lexical_polarity",
            "term": term,
            "label": max(scores, key=scores.get),
            "scores": scores,
            "scale": "uncalibrated_student_softmax",
            "authoritative": False,
            **active,
        }
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return None


def distill(root, train, holdout, *, provenance):
    """Fit fixed-policy CPU weights. Golds are held out and never used by fitting."""
    path = _root(root)
    train = list(train)
    holdout = list(holdout)
    _validate(train, holdout)
    corpus = _sha(
        _bytes(
            {
                "train": train,
                "holdout": holdout,
                "protocol": PROTOCOL,
                "provenance": provenance,
                "gates": GATES,
            }
        )
    )
    with _locked(path):
        state = _state(path)
        if state["active"] and not _receipt_valid(
            path, state["active"]["receipt_sha"], state["active"]["student_sha256"]
        ):
            raise ValueError("invalid active student")
        if state["last"]:
            last = _object(path, "receipts", state["last"])
            if last["corpus_sha256"] == corpus:
                _object(path, "students", last["student_sha256"])
                return {
                    "status": "unchanged",
                    "family": FAMILY,
                    "receipt_sha": state["last"],
                    "student_sha256": last["student_sha256"],
                    "gate": last["gate"],
                }
        model = _train(train)
        metrics = _metrics(model, holdout)
        teacher = metrics["teachers"]
        gold = metrics["student"]["macro_f1"]
        best = max(v["against_gold"]["macro_f1"] for v in teacher.values())
        prior = None
        if state["active"]:
            previous = state["active"]
            if not _receipt_valid(
                path, previous["receipt_sha"], previous["student_sha256"]
            ):
                raise ValueError("invalid active student")
            prior = _metrics(
                _object(path, "students", previous["student_sha256"]), holdout
            )["student"]["macro_f1"]
        checks = {
            "gold_floor": gold >= GATES["min_gold_macro_f1"],
            "best_teacher_gap": gold + GATES["max_gap_from_best_teacher"] >= best,
            "all_teachers": metrics["worst_teacher_agreement"]
            >= GATES["min_worst_teacher_agreement"],
            "active_non_regression": prior is None
            or gold + GATES["max_active_macro_f1_drop"] >= prior,
        }
        gate = {
            "accepted": all(checks.values()),
            "checks": checks,
            "thresholds": dict(GATES),
            "prior_macro_f1": prior,
        }
        student_sha = _write_object(path, "students", model)
        receipt = {
            "family": FAMILY,
            "protocol": PROTOCOL,
            "student_sha256": student_sha,
            "corpus_sha256": corpus,
            "teachers": list(TEACHERS),
            "provenance": provenance,
            "counts": {"train": len(train), "holdout": len(holdout)},
            "metrics": metrics,
            "gate": gate,
            "eval_sha256": _sha(_bytes([(r["text"], r["gold"]) for r in holdout])),
        }
        receipt_sha = _write_object(path, "receipts", receipt)
        if gate["accepted"]:
            state["history"].append(state["active"])
            state["active"] = {
                "receipt_sha": receipt_sha,
                "student_sha256": student_sha,
            }
        state["last"] = receipt_sha
        _atomic(path / "state.json", _bytes(state))
        return {
            "status": "accepted" if gate["accepted"] else "rejected",
            "family": FAMILY,
            "student_sha256": student_sha,
            "receipt_sha": receipt_sha,
            "gate": gate,
        }


def rollback(root=None):
    path = _root(root)
    with _locked(path):
        state = _state(path)
        if not state["history"]:
            return {"status": "no_previous", "active": state["active"]}
        previous = state["history"].pop()
        if previous and not _receipt_valid(
            path, previous["receipt_sha"], previous["student_sha256"]
        ):
            raise ValueError("previous snapshot is invalid")
        state["active"] = previous
        _atomic(path / "state.json", _bytes(state))
        return {"status": "rolled_back", "active": previous}


def status(root=None):
    path = _root(root)
    try:
        state = _state(path)
        latest = _object(path, "receipts", state["last"]) if state["last"] else None
        current = state["active"]
        verified = bool(
            current
            and verify_acceptance(
                root, current["receipt_sha"], current["student_sha256"]
            )
        )
        return {
            "status": ("ready" if verified else "hold") if current else "no_active",
            "active": current,
            "verified_active": verified,
            "history": state["history"],
            "last_receipt_sha": state["last"],
            "last": latest,
            "coverage": coverage(),
        }
    except (OSError, ValueError, KeyError, TypeError) as err:
        return {"status": "hold", "reason": str(err), "coverage": coverage()}


def _local_rows(root):
    from micro_neural import _scores, model_dir
    from micro_signals import resource_dir

    base = Path(root or os.getenv("NOX_ROOT", "/workspace/nox"))
    modelroot = (
        Path(os.getenv("NOX_MICRO_RU_DIR", base / "models/micro/ru-sentiment"))
        if root
        else model_dir()
    )
    lexroot = (
        Path(os.getenv("NOX_MICRO_DIR", base / "models/micro/signals"))
        if root
        else resource_dir()
    )
    pol = (lexroot / "pol_ru.csv").read_bytes()
    goldfile = Path(
        os.getenv("NOX_DISTILL_GOLD", base / "models/micro/distill/kartaslovsent.csv")
    )
    goldbytes = goldfile.read_bytes()
    if _sha(pol) != POL_HASH or _sha(goldbytes) != GOLD_HASH:
        raise ValueError("source SHA mismatch")
    votes = defaultdict(Counter)
    for word, raw in csv.reader(io.StringIO(pol.decode("utf-8-sig"))):
        if raw in {"-2", "-1", "0", "1", "2"}:
            n = int(raw)
            votes[_normal(word)][0 if n < 0 else 2 if n > 0 else 1] += 1
    gold = {}
    for row in csv.DictReader(
        io.StringIO(goldbytes.decode("utf-8-sig")), delimiter=";"
    ):
        term = _normal(row["term"])
        if row["tag"] in {"PSTV", "NGTV", "NEUT"}:
            gold[term] = {"PSTV": "positive", "NGTV": "negative", "NEUT": "neutral"}[
                row["tag"]
            ]
    training = []
    test = []
    ntrain = Counter()
    ntest = Counter()
    for term in sorted(votes, key=lambda x: _sha(("order:v1:" + x).encode())):
        if not re.fullmatch("[а-я-]{2,48}", term) or sum(votes[term].values()) < 3:
            continue
        ev = int(_sha(("split:v1:" + _group(term)).encode())[:8], 16) % 4 == 0
        if ev:
            if term not in gold or ntest[gold[term]] >= 60:
                continue
        else:
            majority = votes[term].most_common()
            if len(majority) > 1 and majority[0][1] == majority[1][1]:
                continue
            label = majority[0][0]
            if ntrain[label] >= 330:
                continue
        neural = _scores(term, modelroot)
        if not neural:
            raise ValueError("neural teacher did not score the verified term")
        raw = [neural[k] for k in CLASSES]
        z = sum(raw)
        v = votes[term]
        den = sum(v.values()) + 1.5
        sample = {
            "text": term,
            "family": FAMILY,
            "labels": CLASSES,
            "teachers": {
                TEACHERS[0]: [p / z for p in raw],
                TEACHERS[1]: [(v[i] + 0.5) / den for i in range(3)],
            },
        }
        if ev:
            sample["gold"] = gold[term]
            test.append(sample)
            ntest[gold[term]] += 1
        else:
            training.append(sample)
            ntrain[label] += 1
        if len(training) == 990 and len(test) == 180:
            break
    prov = {
        "training_source": {
            "rubert_onnx_sha256": NEURAL_HASH,
            "polsentilex_sha256": POL_HASH,
        },
        "gold_source": {
            "name": "KartaSlovSent published tag derived from human annotation votes",
            "url": GOLD_SOURCE,
            "sha256": GOLD_HASH,
        },
        "inputs": "isolated Russian lexical terms; no owner text",
        "split": "fixed hash of normalized 5-character group; gold labels only in held-out evaluation",
        "limitations": "Independent lexical annotation source; unknown overlap with the neural teacher's original pretraining. No sentence, speaker, emotion or dialogue validation.",
    }
    return training, test, prov


def tick(root=None):
    """No network or asset installation. Caller owns schedule and opt-in."""
    try:
        train, test, prov = _local_rows(root)
        return distill(root, train, test, provenance=prov)
    except (OSError, ImportError, ValueError, KeyError, TypeError, RuntimeError) as err:
        return {
            "status": "hold",
            "family": FAMILY,
            "reason": str(err),
            "coverage": coverage(),
        }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=("tick", "status", "rollback"))
    p.add_argument("--root")
    a = p.parse_args()
    print(
        json.dumps(
            {"tick": tick, "status": status, "rollback": rollback}[a.action](a.root),
            ensure_ascii=False,
            indent=2,
        )
    )
