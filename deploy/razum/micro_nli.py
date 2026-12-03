"""Optional two-way RU textual entailment on one authorized source excerpt per request.

Explicit setup: python micro_nli.py --install
The ONNX export and its upstream do not declare a weight license.
"""
import argparse
import json
import math
import os
import re
import threading
from functools import lru_cache
from pathlib import Path

from micro_weights import install_pinned, verify_pinned

MODEL = "Stepami/rubert-tiny-bilingual-nli-onnx"
REVISION = "7af4923a3c2c4b6ffc633dbc37e0a2009337f4e2"
FILES = {
    "model.onnx": (47219789, "aeb85d1b156a0a206e7fa9d2f7bc483330e1b88775969c3ee4ef89ccf5b2b94a"),
    "tokenizer.json": (468145, "b177f8e2180f8c6e966217bafa371a76523c1d079a1a83e089ffcb2296845231"),
    "config.json": (875, "65c3373895526af377152c0a3edea1d2eb8119ca359934e61a019027d68fbd0d"),
}
_CYR = re.compile("[А-Яа-яЁё]")
_NUMERIC = re.compile(r"\d")
_NEGATED = re.compile(r"\b(?:не|нет|ни|без|никто|никогда|отнюдь|нельзя)\b", re.I)
_TEMPORAL = re.compile(r"\b(?:вчера|сегодня|завтра|позавчера|послезавтра|ранее|позже|раньше|затем|после|прежде)\b", re.I)
_WORD = re.compile(r"[А-Яа-яЁё]+")
_lock = threading.Lock()


def model_dir():
    override = os.environ.get("NOX_MICRO_NLI_DIR")
    return Path(override) if override else Path(os.environ.get("NOX_ROOT", "/workspace/nox")) / "models/micro/ru-nli"


def install(directory=None):
    return install_pinned(model_dir() if directory is None else directory, MODEL, REVISION, FILES)


@lru_cache(maxsize=1)
def _session(root):
    import onnxruntime as ort
    from tokenizers import Tokenizer
    for path, spec in FILES.items():
        verify_pinned(root / path, path, spec)
    cfg = json.loads((root / "config.json").read_text(encoding="utf-8"))
    labels = tuple(cfg["id2label"][str(i)] for i in range(2))
    if set(labels) != {"entailment", "not_entailment"} or any(cfg["label2id"].get(x) != i for i, x in enumerate(labels)):
        raise ValueError("Ambiguous two-way NLI class map")
    tok = Tokenizer.from_file(str(root / "tokenizer.json"))
    tok.no_truncation()
    tok.no_padding()
    settings = ort.SessionOptions()
    settings.intra_op_num_threads = settings.inter_op_num_threads = 1
    net = ort.InferenceSession(str(root / "model.onnx"), settings, providers=["CPUExecutionProvider"])
    return tok, net, labels, cfg["max_position_embeddings"]


def _infer(premise, hypothesis, root):
    import numpy as np
    with _lock:
        tok, net, labels, window = _session(root)
    pair = tok.encode(premise, hypothesis)
    if len(pair.ids) > window:
        return None
    fields = {"input_ids": pair.ids, "attention_mask": pair.attention_mask, "token_type_ids": pair.type_ids}
    logits = net.run(["logits"], {key: np.asarray([v], dtype=np.int64) for key, v in fields.items()})[0][0]
    if len(logits) != 2 or not all(math.isfinite(float(x)) for x in logits):
        raise ValueError("Invalid NLI output")
    weights = np.exp(logits.astype(np.float64) - max(logits))
    return dict(zip(labels, (weights / weights.sum()).tolist()))


def check_pair(premise, hypothesis):
    """Return a fallible directional entailment signal. A negative result cannot establish contradiction."""
    result = {"status": "abstain", "label": None, "confidence": None, "scores": None,
              "reason": "invalid_input", "model": MODEL, "revision": REVISION, "authoritative": False}
    if not all(isinstance(x, str) and x.strip() for x in (premise, hypothesis)):
        return result
    if len(premise) + len(hypothesis) > 8192:
        return dict(result, reason="input_too_long")
    if not all(_CYR.search(x) for x in (premise, hypothesis)):
        return dict(result, reason="outside_ru_scope")
    try:
        scores = _infer(premise, hypothesis, model_dir())
    except Exception:
        return dict(result, status="unavailable", reason="runtime_or_verified_weights_unavailable")
    if scores is None:
        return dict(result, reason="pair_exceeds_token_window")
    result["scores"] = {k: round(v, 4) for k, v in scores.items()}
    joined = premise + "\n" + hypothesis
    if _NUMERIC.search(joined):
        return dict(result, reason="numeric_check_required")
    if _NEGATED.search(joined):
        return dict(result, reason="negation_check_required")
    if _TEMPORAL.search(joined):
        return dict(result, reason="temporal_check_required")
    # Capitalized words beyond the initial token may identify a participant. Morphological
    # role reversals are unreliable for this model; this filter does not resolve entities.
    for clause in (premise, hypothesis):
        if any(word.istitle() for word in _WORD.findall(clause)[1:]):
            return dict(result, reason="participant_check_required")
    label = max(scores, key=scores.get)
    if scores[label] < 0.85:
        return dict(result, reason="weak_model_score")
    return dict(result, status="signal", label=label, confidence=round(scores[label], 4), reason="two_way_model_score")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", required=True, action="store_true")
    parser.add_argument("--directory", type=Path)
    args = parser.parse_args()
    print(install(args.directory))
