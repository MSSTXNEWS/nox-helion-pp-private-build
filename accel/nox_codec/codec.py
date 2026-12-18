import hashlib, json, struct, time, itertools
import msgpack
try:
    import zstandard as _zstd
except ImportError:  # compression optional
    _zstd = None

SCHEMA_VERSION = 1
MAGIC = b"NX"
MAX_FRAME = 16 * 1024 * 1024
ZSTD_MIN = 256

class CodecError(ValueError): pass
class DigestError(CodecError): pass
class PermError(CodecError): pass

# opcodes (stable ints; never renumber)
OPS = {"PING": 1, "REQ": 2, "RESP": 3, "THOUGHT": 4, "MEM_PUT": 5, "MEM_GET": 6,
       "ROUTE": 7, "SWAP": 8, "PREFIX": 9, "EVENT": 10, "ERR": 11}
OPNAME = {v: k for k, v in OPS.items()}

# permission bits
P_READ, P_WRITE, P_SWAP, P_MEM, P_ADMIN = 1, 2, 4, 8, 16
ROLE_PERMS = {  # src prefix -> allowed perms (least privilege); unknown src -> P_READ
    "model": P_READ | P_WRITE | P_MEM,
    "service": P_READ | P_WRITE | P_MEM | P_SWAP,
    "swarm": P_READ | P_WRITE,
    "journal": P_WRITE,
    "owner": P_READ | P_WRITE | P_MEM | P_SWAP | P_ADMIN,
}
OP_NEEDS = {"PING": 0, "REQ": P_READ, "RESP": P_WRITE, "THOUGHT": P_WRITE, "MEM_PUT": P_MEM,
            "MEM_GET": P_READ, "ROUTE": P_READ, "SWAP": P_SWAP, "PREFIX": P_MEM, "EVENT": P_WRITE, "ERR": 0}

# typed IR: field -> (types, required)
SCHEMAS = {
    "PING": {},
    "REQ": {"role": (str, True), "text": (str, True), "max_tokens": (int, False), "ref": (str, False)},
    "RESP": {"role": (str, True), "text": (str, True), "ref": (str, False), "tokens": (int, False)},
    "THOUGHT": {"kind": (str, True), "text": (str, True), "conf": ((int, float), False), "refs": (list, False)},
    "MEM_PUT": {"tier": (int, True), "key": (str, True), "text": (str, True), "meta": (dict, False)},
    "MEM_GET": {"tier": (int, True), "key": (str, True)},
    "ROUTE": {"role": (str, True), "to": (str, True)},
    "SWAP": {"model": (str, True), "action": (str, True)},
    "PREFIX": {"hash": (str, True), "model": (str, True), "action": (str, True)},
    "EVENT": {"name": (str, True), "data": (dict, False)},
    "ERR": {"code": (str, True), "msg": (str, False)},
}
ENUMS = {("SWAP", "action"): {"load", "unload", "pin", "unpin"},
         ("PREFIX", "action"): {"save", "restore", "drop"}}

def _validate_body(op, body):
    sch = SCHEMAS[op]
    if not isinstance(body, dict): raise CodecError("body must be dict")
    for k in body:
        if k not in sch: raise CodecError(f"{op}: unknown field {k!r}")
    for k, (t, req) in sch.items():
        if k not in body:
            if req: raise CodecError(f"{op}: missing field {k!r}")
            continue
        v = body[k]
        if isinstance(v, bool) and t in (int, (int, float)): raise CodecError(f"{op}.{k}: bool is not number")
        if not isinstance(v, t): raise CodecError(f"{op}.{k}: bad type {type(v).__name__}")
        if (op, k) in ENUMS and v not in ENUMS[(op, k)]: raise CodecError(f"{op}.{k}: bad value {v!r}")
    if op == "MEM_PUT" or op == "MEM_GET":
        if not 0 <= body["tier"] <= 7: raise CodecError("tier must be 0..7 (M0-M7)")

def _perm_for(src):
    return ROLE_PERMS.get(src.split(":", 1)[0], P_READ)

def _canon(x):
    return msgpack.packb(x, use_bin_type=True, strict_types=False)  # dict order is insertion; we sort below

def _canon_sorted(o):
    if isinstance(o, dict): return [[k, _canon_sorted(o[k])] for k in sorted(o)]
    if isinstance(o, (list, tuple)): return [_canon_sorted(i) for i in o]
    return o

def _digest(v, op, seq, ts, src, dst, body):
    h = hashlib.blake2b(digest_size=8)
    h.update(_canon([v, op, seq, ts, src, dst, _canon_sorted(body)]))
    return h.digest()

_seq = itertools.count(1)

def make(op, body=None, src="service:unknown", dst="*", seq=None, ts=None):
    if op not in OPS: raise CodecError(f"unknown op {op!r}")
    body = {} if body is None else body
    _validate_body(op, body)
    if (OP_NEEDS[op] & _perm_for(src)) != OP_NEEDS[op]:
        raise PermError(f"{src} may not {op}")
    seq = next(_seq) if seq is None else seq
    ts = int(time.time() * 1000) if ts is None else ts
    return {"v": SCHEMA_VERSION, "op": OPS[op], "seq": seq, "ts": ts, "src": src, "dst": dst, "body": body,
            "dg": _digest(SCHEMA_VERSION, OPS[op], seq, ts, src, dst, body)}

def encode(rec, compress=True):
    payload = msgpack.packb(rec, use_bin_type=True)
    flags = 0
    if compress and _zstd and len(payload) >= ZSTD_MIN:
        c = _zstd.ZstdCompressor(level=3).compress(payload)
        if len(c) < len(payload): payload, flags = c, 1
    if len(payload) > MAX_FRAME: raise CodecError("frame too large")
    return MAGIC + bytes([SCHEMA_VERSION, flags]) + struct.pack(">I", len(payload)) + payload

def decode(frame):
    if len(frame) < 8 or frame[:2] != MAGIC: raise CodecError("bad magic")
    ver, flags = frame[2], frame[3]
    if ver != SCHEMA_VERSION: raise CodecError(f"unsupported schema version {ver}")
    if flags & ~1: raise CodecError("unknown flags")
    (n,) = struct.unpack(">I", frame[4:8])
    if n > MAX_FRAME or len(frame) != 8 + n: raise CodecError("length mismatch")
    payload = frame[8:]
    if flags & 1:
        if not _zstd: raise CodecError("zstd unavailable")
        try: payload = _zstd.ZstdDecompressor().decompress(payload, max_output_size=MAX_FRAME)
        except Exception as e: raise CodecError(f"zstd: {e}")
    try: rec = msgpack.unpackb(payload, raw=False, strict_map_key=False)
    except Exception as e: raise CodecError(f"msgpack: {e}")
    return verify(rec)

def verify(rec):
    need = {"v", "op", "seq", "ts", "src", "dst", "body", "dg"}
    if not isinstance(rec, dict) or set(rec) != need: raise CodecError("bad record fields")
    if rec["v"] != SCHEMA_VERSION: raise CodecError("bad schema version")
    if rec["op"] not in OPNAME: raise CodecError("bad opcode")
    op = OPNAME[rec["op"]]
    for k, t in (("seq", int), ("ts", int), ("src", str), ("dst", str)):
        if not isinstance(rec[k], t) or isinstance(rec[k], bool): raise CodecError(f"bad {k}")
    _validate_body(op, rec["body"])
    if _digest(rec["v"], rec["op"], rec["seq"], rec["ts"], rec["src"], rec["dst"], rec["body"]) != rec["dg"]:
        raise DigestError("digest mismatch")
    if (OP_NEEDS[op] & _perm_for(rec["src"])) != OP_NEEDS[op]: raise PermError(f"{rec['src']} may not {op}")
    return rec

def opname(rec): return OPNAME[rec["op"]]

# ---- stream framing (unix socket / pipe) ----
def read_frame(sock):
    def rn(n):
        b = b""
        while len(b) < n:
            c = sock.recv(n - len(b))
            if not c: raise EOFError
            b += c
        return b
    h = rn(8)
    if h[:2] != MAGIC: raise CodecError("bad magic")
    (n,) = struct.unpack(">I", h[4:8])
    if n > MAX_FRAME: raise CodecError("frame too large")
    return decode(h + rn(n))

def write_frame(sock, rec): sock.sendall(encode(rec))

# ---- text boundary (ONLY for user / text-LLM edges) ----
def to_text(rec):
    return f"[{opname(rec)} #{rec['seq']} {rec['src']}->{rec['dst']} dg={rec['dg'].hex()}] " + json.dumps(rec["body"], ensure_ascii=False, sort_keys=True)

def from_text(op, text, src="model:unknown", dst="*"):
    """Parse model text output (JSON object) into a validated record. Rejects anything non-conforming."""
    try: body = json.loads(text)
    except Exception as e: raise CodecError(f"not json: {e}")
    return make(op, body, src=src, dst=dst)

# ---- journal adapter: state/selfheal/journal.jsonl line -> THOUGHT/EVENT ----
def from_journal_line(line, src="journal:selfheal"):
    try: d = json.loads(line)
    except Exception as e: raise CodecError(f"journal line: {e}")
    if not isinstance(d, dict): raise CodecError("journal line not object")
    kind = str(d.get("kind") or d.get("type") or d.get("event") or "event")
    text = str(d.get("text") or d.get("msg") or d.get("message") or json.dumps(d, ensure_ascii=False, sort_keys=True))
    return make("THOUGHT", {"kind": kind, "text": text}, src=src)
