"""Optional local multilingual retrieval for an already-authorized shortlist of owner records.

rank(query, [{"id": "...", "text": "..."}]) returns candidate IDs and cosine
similarity only. Callers recheck permission/version before using the source.
Raw text and embeddings are neither cached between calls nor written to disk.
"""
import argparse
import json
import os
import threading
from functools import lru_cache
from pathlib import Path

from micro_weights import install_pinned, verify_pinned

MODEL = "Xenova/multilingual-e5-small"
REVISION = "761b726dd34fb83930e26aab4e9ac3899aa1fa78"
FILES = {
    "onnx/model_int8.onnx": (118054593, "4d24e2bc01a447951524466ef533e52944bf48509e6552810bcee1a2711cb02c"),
    "tokenizer.json": (17082730, "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39"),
    "config.json": (658, "cb99455288675345e1a4f411438d5d0adbba5fbd3a67ea4fb03c015433b996c1"),
}
MAX_RECORDS = 64
MAX_TEXT_CHARS = 4096
_active = threading.Lock()


def model_dir():
    return Path(os.environ.get("NOX_CPU_RECALL_DIR") or
                str(Path(os.environ.get("NOX_ROOT","/workspace/nox")) / "models/micro/multilingual-e5-small"))


def install(directory=None):
    return install_pinned(model_dir() if directory is None else directory, MODEL, REVISION, FILES)


@lru_cache(maxsize=1)
def _session(root):
    import onnxruntime as ort
    from tokenizers import Tokenizer

    for name, spec in FILES.items():
        verify_pinned(root / name, name, spec)
    config = json.loads((root / "config.json").read_text(encoding="utf-8"))
    if (config["hidden_size"], config["max_position_embeddings"]) != (384, 512):
        raise ValueError("incorrect E5 configuration")
    tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
    tokenizer.no_truncation()
    tokenizer.no_padding()
    options = ort.SessionOptions()
    options.intra_op_num_threads = options.inter_op_num_threads = 1
    net = ort.InferenceSession(str(root / "onnx/model_int8.onnx"), options, providers=["CPUExecutionProvider"])
    return tokenizer, net


def _vectors(batch, net, pad):
    import numpy as np

    width = max(len(row.ids) for row in batch)
    ids = np.full((len(batch), width), pad, dtype=np.int64)
    mask = np.zeros_like(ids)
    types = np.zeros_like(ids)
    for i, encoded in enumerate(batch):
        n = len(encoded.ids)
        ids[i,:n] = encoded.ids
        mask[i,:n] = encoded.attention_mask
        types[i,:n] = encoded.type_ids
    values = net.run(["last_hidden_state"], {"input_ids":ids,"attention_mask":mask,"token_type_ids":types})[0]
    weights = mask.astype(np.float32)[..., None]
    pooled = (values * weights).sum(axis=1) / weights.sum(axis=1)
    norm = np.linalg.norm(pooled, axis=1, keepdims=True)
    if not np.all(np.isfinite(norm)) or np.any(norm == 0):
        raise ValueError("invalid E5 output")
    return pooled / norm


def rank(query, passages, limit=5):
    """Rank at most 64 authorized records without silent truncation or a similarity-as-truth threshold."""
    result = {"status":"unavailable","model":MODEL,"revision":REVISION,"hits":[], "skipped":0,
              "authoritative":False}
    if (not isinstance(query,str) or not query.strip() or len(query)>MAX_TEXT_CHARS
            or not isinstance(passages,(list,tuple)) or not 0 < len(passages) <= MAX_RECORDS
            or type(limit) is not int or not 1 <= limit <= MAX_RECORDS):
        return dict(result,status="input_out_of_bounds")
    if not _active.acquire(blocking=False):
        return dict(result,status="busy")
    try:
        tokenizer, net = _session(model_dir())
        q = tokenizer.encode("query: "+query.strip())
        if len(q.ids)>512:
            return dict(result,status="input_out_of_bounds")
        ids, permitted = set(), []
        for row in passages:
            if not isinstance(row,dict) or not isinstance(row.get("id"),str) or not row["id"].strip() or row["id"] in ids:
                return dict(result,status="invalid_record_ids")
            ids.add(row["id"])
            value = row.get("text")
            if isinstance(value,str) and value.strip() and len(value) <= MAX_TEXT_CHARS:
                tokens = tokenizer.encode("passage: "+value.strip())
                if len(tokens.ids) <= 512:
                    permitted.append((row["id"], tokens))
        result["skipped"] = len(passages) - len(permitted)
        if not permitted:
            return dict(result,status="no_eligible_records")
        pad = tokenizer.token_to_id("<pad>")
        query_vector = _vectors([q],net,pad)[0]
        scores = []
        for start in range(0,len(permitted),4):
            batch = permitted[start:start+4]
            similarity = _vectors([row[1] for row in batch],net,pad) @ query_vector
            scores.extend((key,float(score)) for (key,_),score in zip(batch,similarity))
        scores.sort(key=lambda pair:(-pair[1],pair[0]))
        return dict(result,status="ranked", hits=[{"id":key,"score":round(score,6)} for key,score in scores[:limit]])
    except (OSError,ImportError,ValueError,RuntimeError,TypeError,KeyError):
        return result
    finally:
        _active.release()


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--install", action="store_true", required=True)
    args.add_argument("--directory", type=Path, default=None)
    options = args.parse_args()
    print(install(options.directory))
