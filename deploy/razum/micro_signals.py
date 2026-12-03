"""Conservative optional RU/ES self-report polarity, entirely local and stateless per turn."""

import csv
from functools import lru_cache
import hashlib
import io
import json
import os
from pathlib import Path
import re
import xml.etree.ElementTree as ET

MANIFEST = Path(__file__).with_name("micro_models.json")
# Morphology only. The sign comes from the installed resource, not this table.
RU_FORMS = {
    "счастлив": "счастливый",
    "счастлива": "счастливый",
    "счастлива́": "счастливый",
    "счастливый": "счастливый",
    "счастливая": "счастливый",
    "грустен": "грустный",
    "грустна": "грустный",
    "грустно": "грустный",
    "грустный": "грустный",
    "грустная": "грустный",
    "доволен": "довольный",
    "довольна": "довольный",
    "зол": "злой",
    "зла": "злой",
    "злой": "злой",
    "злая": "злой",
    "рад": "рад",
    "рада": "рад",
    "тревожно": "тревожный",
    "тоскливо": "тоскливый",
    "печально": "печальный",
    "устал": "усталый",
    "устала": "усталый",
    "восторге": "восторг",
    "отчаянии": "отчаяние",
    "грусть": "грусть",
    "гнев": "гнев",
    "тревогу": "тревога",
    "страх": "страх",
    "радость": "радость",
}
ES_FORMS = {
    k: k
    for k in (
        "feliz",
        "triste",
        "alegre",
        "contento",
        "satisfecho",
        "enfadado",
        "deprimido",
        "encantado",
        "furioso",
        "nervioso",
        "tranquilo",
        "preocupado",
        "ansioso",
        "miedo",
        "rabia",
    )
}
ES_FORMS.update(
    {
        "contenta": "contento",
        "satisfecha": "satisfecho",
        "enfadada": "enfadado",
        "deprimida": "deprimido",
        "encantada": "encantado",
        "furiosa": "furioso",
        "nerviosa": "nervioso",
        "tranquila": "tranquilo",
        "preocupada": "preocupado",
        "ansiosa": "ansioso",
    }
)

RU_DIRECT = re.compile(
    r"(?:я\s+(?:(?:сейчас|очень|так|действительно)\s+){0,2}(?:в\s+)?|мне\s+(?:(?:сейчас|очень|так)\s+){0,2}|я\s+чувствую\s+)([а-яё]+)[!.…]*"
)
ES_DIRECT = re.compile(
    r"(?:yo\s+)?(?:estoy\s+|me\s+siento\s+|siento\s+)(?:(?:muy|realmente|tan)\s+){0,2}([a-záéíóúüñ]+)[!.…]*"
)


def resource_dir():
    return Path(
        os.environ.get(
            "NOX_MICRO_DIR",
            Path(os.environ.get("NOX_ROOT", "/workspace/nox")) / "models/micro/signals",
        )
    )


@lru_cache(maxsize=1)
def manifest():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def verified_bytes(path, info):
    if path.stat().st_size != info["bytes"]:
        raise ValueError("resource_integrity")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != info["sha256"]:
        raise ValueError("resource_integrity")
    return data


@lru_cache(maxsize=4)
def _load_lexicon(lang, path, stamp):
    del stamp  # part of cache identity; reverify replacements
    item = manifest()[lang]["files"][0]
    data = verified_bytes(path, item)
    if lang == "ru":
        votes = {}
        for row in csv.reader(io.StringIO(data.decode("utf-8-sig"))):
            if len(row) != 2 or row[1] not in {"-2", "-1", "0", "1", "2"}:
                continue
            votes.setdefault(row[0].strip().lower(), []).append(int(row[1]))
        result = {}
        for term, values in votes.items():
            pos = sum(v > 0 for v in values)
            neg = sum(v < 0 for v in values)
            if (
                len(values) >= 3
                and min(pos, neg) == 0
                and max(pos, neg) / len(values) >= 2 / 3
            ):
                result[term] = (
                    "positive" if pos else "negative",
                    round(sum(values) / (2 * len(values)), 3),
                )
        return result
    senses = {}
    for lemma in ET.fromstring(data).iter("lemma"):
        word = (lemma.text or "").strip().lower()
        value = float(lemma.get("pol", "0"))
        std = float(lemma.get("std", "1"))
        senses.setdefault(word, []).append((value, std))
    result = {}
    for word, vals in senses.items():
        if min(v for v, _ in vals) < 0 < max(v for v, _ in vals):
            continue
        significant = [v for v, s in vals if abs(v) >= 0.45 and s <= 0.36]
        if significant:
            mean = sum(significant) / len(significant)
            result[word] = ("positive" if mean > 0 else "negative", round(mean, 3))
    return result


def observe_text(q):
    """One compact observation for the context model. Never infer intent, mental health, or grant actions."""
    result = {
        "status": "abstain",
        "valence": None,
        "subject": "unspecified",
        "language": None,
        "source": None,
        "scope": "text_only",
        "authoritative": False,
        "coverage": {"self_reports": 0, "scored": 0},
        "reason": "no_direct_self_report",
    }
    if not isinstance(q, str) or not q.strip() or len(q) > 400:
        return result
    text = " ".join(q.casefold().split())
    if any(ch in text for ch in '«»“”„"‘’¿?') or re.search(
        r"\b(цитата|цитирует|цитировал|сказал|сказала|цитирую|dijo|dice|cita|según)\b",
        text,
    ):
        result["reason"] = "quoted_report_or_question"
        return result
    ru = bool(re.search(r"[а-яё]", text))
    es = bool(re.search(r"[a-záéíóúüñ]", text))
    if ru == es:
        result["reason"] = "mixed_or_unknown_language"
        return result
    # Latin/Cyrillic alone does not establish a language (e.g. an English message).
    cue = r"\b(?:я|мне)\b" if ru else r"\b(?:estoy|siento)\b"
    if not re.search(cue, text):
        return result
    lang = "ru" if ru else "es"
    result["language"] = lang
    if re.search(
        r"\b(не|нет|если|будто|пошутил|ирония|no|nunca|si|broma|ironía)\b", text
    ):
        result["reason"] = "negated_conditional_or_ironic"
        return result
    # The first-person clause can explicitly give a reason. Only that clause is scored.
    cause = re.fullmatch(
        r"([^,;:]+),\s*(?:что|porque|de que)\s+([^,;:!?]+)[!.…]*", text
    )
    clause = cause.group(1) if cause else text
    match = (RU_DIRECT if ru else ES_DIRECT).fullmatch(clause)
    if not match:
        return result
    word = match.group(1)
    lemma = (RU_FORMS if ru else ES_FORMS).get(word)
    if lemma is None:
        return result
    result.update(
        subject="self_report",
        evidence_scope="first_person_clause",
        coverage={"self_reports": 1, "scored": 0},
    )
    lexical = None
    try:
        meta = manifest()[lang]
        info = meta["files"][0]
        path = resource_dir() / info["name"]
        stat = path.stat()
        lexicon = _load_lexicon(
            lang, path, (stat.st_dev, stat.st_ino, stat.st_mtime_ns, stat.st_ctime_ns)
        )
        lexical = lexicon.get(lemma)
        source = {
            "name": meta["name"],
            "revision": meta["revision"],
            "sha256": info["sha256"],
            "type": "lexical_polarity",
        }
    except (OSError, ValueError, KeyError, ET.ParseError):
        result["reason"] = "resource_unavailable_or_unverified"
    else:
        result["source"] = source
        result["reason"] = "weak_or_missing_lexical_evidence"
        if lexical:
            result.update(
                status="signal",
                valence=lexical[0],
                reason="explicit_self_report",
                coverage={"self_reports": 1, "scored": 1},
            )
            result["lexicon_value"] = lexical[1]
    if lang == "ru":
        try:
            from micro_neural import observe_sentiment

            neural = observe_sentiment(clause)
        except (ImportError, OSError, ValueError, RuntimeError):
            neural = None
        if isinstance(neural, dict) and neural.get("label") in {
            "positive",
            "neutral",
            "negative",
        }:
            result["neural"] = {
                k: neural[k]
                for k in (
                    "kind",
                    "label",
                    "confidence",
                    "model",
                    "revision",
                    "model_sha256",
                    "scale",
                    "target",
                    "language",
                )
                if k in neural
            }
            if lexical and lexical[0] != neural["label"]:
                result.update(
                    status="abstain",
                    valence=None,
                    reason="detectors_disagree",
                    coverage={"self_reports": 1, "scored": 0},
                )
            elif neural["label"] == "neutral":
                result["reason"] = "no_directional_polarity"
            elif not lexical:
                result.update(
                    status="signal",
                    valence=neural["label"],
                    source=result["neural"],
                    reason="explicit_self_report_neural",
                    coverage={"self_reports": 1, "scored": 1},
                )
    if ru and result.get("status") == "signal":
        try:
            from night_distill import predict_if_active
            learned = predict_if_active(os.getenv("NOX_ROOT","/workspace/nox"), lemma)
            if isinstance(learned, dict) and learned.get("scope") == "isolated_ru_term":
                result["term_student"] = learned
        except (ImportError, OSError, ValueError, RuntimeError):
            pass
    return result
