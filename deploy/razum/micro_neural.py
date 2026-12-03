"""Optional CPU sentiment signal for a directly attributed short Russian utterance.

Install the upstream artifacts explicitly with: python micro_neural.py --install
Inference is local and read-only. The upstream cards do not declare a weight
license. This module provides references and validation, not redistributed weights.
"""
import json
import math
import os
import re
import threading
from functools import lru_cache
from pathlib import Path

from micro_weights import install_pinned, verify_pinned

MODEL = "onnx-community/rubert-tiny-sentiment-balanced-ONNX"
REVISION = "822213a162cb33e1ed632625a4433d327f0d6e10"
FILES = {
    "config.json": (968, "c21aa739ce6de22492af7131cdd900c999b0fc859800ac4cbd957ee373d01ee5"),
    "tokenizer.json": (705727, "064a132db204e46351abb4c3acb9da22fc4a837390be3b87877e79212e10dffa"),
    "onnx/model_int8.onnx": (11965912, "a824418c57cca8ee64b6ed883d8c2623a5fb3e9b62ea714490b7aab85b60ab8a"),
}
_lock = threading.Lock()
_AMBIGUOUS = re.compile(r"""[«»„“”"?:]|\b(?:не|ни|никогда|нет|если|будто|якобы|но|зато)\b""", re.I)


def model_dir():
    override = os.environ.get("NOX_MICRO_RU_DIR")
    return Path(override) if override else Path(os.environ.get("NOX_ROOT", "/workspace/nox")) / "models/micro/ru-sentiment"


def install(directory=None):
    return install_pinned(model_dir() if directory is None else directory, MODEL, REVISION, FILES)


@lru_cache(maxsize=1)
def _session(root):
    import onnxruntime as ort
    from tokenizers import Tokenizer

    for artifact in FILES:
        verify_pinned(root / artifact, artifact, FILES[artifact])
    config = json.loads((root / "config.json").read_text(encoding="utf-8"))
    labels = tuple(config["id2label"][str(i)] for i in range(3))
    if set(labels) != {"negative", "neutral", "positive"}:
        raise ValueError("Unknown sentiment labels")
    options = ort.SessionOptions()
    options.intra_op_num_threads = options.inter_op_num_threads = 1
    model = ort.InferenceSession(str(root / "onnx/model_int8.onnx"), options, providers=["CPUExecutionProvider"])
    tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
    # Expose overflow rather than accepting a truncated sentence with a missing qualification.
    tokenizer.no_truncation()
    tokenizer.no_padding()
    return model, tokenizer, labels, config["max_position_embeddings"]


def _scores(text, root):
    """Independent sigmoid scores as specified by the original cointegrated model card."""
    import numpy as np

    with _lock:
        net, tokenizer, labels, window = _session(root)
    tokens = tokenizer.encode(text)
    if len(tokens.ids) > window:
        return None
    values = {"input_ids": tokens.ids, "attention_mask": tokens.attention_mask, "token_type_ids": tokens.type_ids}
    inputs = {name: np.asarray([values[name]], dtype=np.int64) for name in values}
    row = net.run(["logits"], inputs)[0][0]
    if len(row) != len(labels) or not all(math.isfinite(float(x)) for x in row):
        return None
    return {label: 1 / (1 + math.exp(-max(-80.0, min(80.0, float(x))))) for label, x in zip(labels, row)}


def observe_sentiment(text):
    """Return a model-scored property of the text; the caller checks language, speaker and project permissions."""
    if not isinstance(text, str) or not text.strip() or len(text) > 4096 or not re.search(r"[А-Яа-яЁё]", text):
        return None
    if _AMBIGUOUS.search(text):
        return None
    try:
        scores = _scores(text, model_dir())
    except Exception:
        # Optional signal: a missing dependency or invalid local model must not interrupt chat.
        return None
    if not scores:
        return None
    first, second, _ = sorted(scores, key=scores.get, reverse=True)
    if scores[first] < 0.85 or scores[first] - scores[second] < 0.20:
        return None
    return {"kind": "text_sentiment", "target": "text", "language": "ru", "label": first,
            "confidence": round(scores[first], 4), "scale": "uncalibrated_sigmoid",
            "model": MODEL, "revision": REVISION, "model_sha256": FILES["onnx/model_int8.onnx"][1]}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true", required=True)
    parser.add_argument("--directory", type=Path)
    args = parser.parse_args()
    print(install(args.directory))
