"""Optional multilingual pair reranking for memory records already cleared by the caller.

Install locally and intentionally with python cpu_rerank.py --install.
Inference never downloads data, expands a result set or evaluates factual truth.
"""

import argparse
import json
import os
import threading
from functools import lru_cache
from pathlib import Path

from micro_weights import install_pinned, verify_pinned

MODEL = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
REVISION = "1427fd652930e4ba29e8149678df786c240d8825"
CARD = f"https://huggingface.co/{MODEL}/blob/{REVISION}/README.md"
LICENSE = "Apache-2.0 (model card)"
FILES = {
    "config.json": (
        891,
        "cc2cfe51aa3fd759d21d21acf5dfd6994aa67a3c9210636d22e143699d336c77",
    ),
    "tokenizer.json": (
        17082660,
        "62c24cdc13d4c9952d63718d6c9fa4c287974249e16b7ade6d5a85e7bbb75626",
    ),
    "onnx/model_quint8_avx2.onnx": (
        118620016,
        "6c2513767fb63d008a4377bef7a7a3555433d9436342bb53e35a3a72ffc52d4b",
    ),
}
MAX_CANDIDATES = 32
MAX_TOKENS = 512
BATCH = 8
_load_lock = threading.Lock()


def model_dir():
    value = os.getenv("NOX_CPU_RERANK_DIR")
    return (
        Path(value)
        if value
        else Path(os.getenv("NOX_ROOT", "/workspace/nox")) / "models/cpu/mmarco-rerank"
    )


def install(directory=None):
    return install_pinned(
        Path(directory) if directory is not None else model_dir(),
        MODEL,
        REVISION,
        FILES,
    )


@lru_cache(maxsize=1)
def _session(root):
    import onnxruntime as ort
    from tokenizers import Tokenizer

    for artifact, spec in FILES.items():
        verify_pinned(root / artifact, artifact, spec)
    config = json.loads((root / "config.json").read_text())
    if (
        config.get("model_type") != "xlm-roberta"
        or config.get("max_position_embeddings") != 514
    ):
        raise ValueError("Unexpected encoder geometry")
    tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
    tokenizer.no_truncation()
    tokenizer.no_padding()
    pad_id = tokenizer.token_to_id("<pad>")
    if pad_id != config.get("pad_token_id"):
        raise ValueError("Tokenizer padding mismatch")
    opt = ort.SessionOptions()
    opt.intra_op_num_threads = 1
    opt.inter_op_num_threads = 1
    session = ort.InferenceSession(
        str(root / "onnx/model_quint8_avx2.onnx"),
        opt,
        providers=["CPUExecutionProvider"],
    )
    if [x.name for x in session.get_inputs()] != ["input_ids", "attention_mask"] or [
        x.name for x in session.get_outputs()
    ] != ["logits"]:
        raise ValueError("Unexpected ONNX input/output contract")
    return session, tokenizer, pad_id


def rerank(query, candidates):
    """Rank only supplied IDs. A failure returns no partial order and the caller retains its order."""
    meta = {
        "model": MODEL,
        "revision": REVISION,
        "provider": "CPUExecutionProvider",
        "ranking": [],
    }
    if not isinstance(query, str) or not query.strip() or len(query) > 8192:
        return dict(meta, status="invalid_input", reason="invalid_query")
    if not isinstance(candidates, (list, tuple)) or len(candidates) > MAX_CANDIDATES:
        return dict(meta, status="invalid_input", reason="invalid_candidate_count")
    ids = []
    texts = []
    for record in candidates:
        if not isinstance(record, dict):
            return dict(meta, status="invalid_input", reason="invalid_record")
        key = record.get("id")
        text = record.get("text")
        if (
            not isinstance(key, str)
            or not key.strip()
            or key in ids
            or not isinstance(text, str)
            or not text.strip()
            or len(text) > 24000
        ):
            return dict(
                meta, status="invalid_input", reason="invalid_or_duplicate_record"
            )
        ids.append(key)
        texts.append(text)
    if not ids:
        return dict(meta, status="ready")
    try:
        import numpy as np

        with _load_lock:
            session, tok, pad_id = _session(model_dir())
        paired = [tok.encode(query, text).ids for text in texts]
        lengths = [len(x) for x in paired]
        if max(lengths) > MAX_TOKENS:
            return dict(
                meta,
                status="over_budget",
                reason="full_pair_exceeds_window",
                ids_over_budget=[k for k, n in zip(ids, lengths) if n > MAX_TOKENS],
            )
        scores = []
        for start in range(0, len(ids), BATCH):
            rows = paired[start : start + BATCH]
            width = max(map(len, rows))
            tokens = np.full((len(rows), width), pad_id, dtype=np.int64)
            mask = np.zeros_like(tokens)
            for i, row in enumerate(rows):
                tokens[i, : len(row)] = row
                mask[i, : len(row)] = 1
            logits = session.run(
                ["logits"], {"input_ids": tokens, "attention_mask": mask}
            )[0]
            if logits.shape != (len(rows), 1) or not np.isfinite(logits).all():
                raise ValueError("invalid ranking scores")
            scores.extend(float(v) for v in logits[:, 0])
    except Exception:  # noqa: BLE001 - optional ONNX backends expose several unrelated native failure classes
        return dict(
            meta,
            status="unavailable",
            reason="cpu_runtime_or_verified_model_unavailable",
        )
    indices = sorted(range(len(ids)), key=lambda i: -scores[i])
    ranking = [
        {"id": ids[i], "score": scores[i], "tokens": lengths[i]} for i in indices
    ]
    return dict(
        meta,
        status="ready",
        ranking=ranking,
        score_scale="raw_pair_relevance_logit",
        authoritative=False,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true", required=True)
    parser.add_argument("--directory", type=Path)
    args = parser.parse_args()
    print(install(args.directory))
