import os, sys, socket, struct, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from nox_codec import *
import nox_codec.codec as C

def rt(op, body, src="service:nox_mem"):
    r = make(op, body, src=src); return r, decode(encode(r))

def test_roundtrip_all_ops():
    cases = [("PING", {}), ("REQ", {"role": "mind", "text": "hi", "max_tokens": 5}), ("RESP", {"role": "mind", "text": "x"}),
             ("THOUGHT", {"kind": "plan", "text": "t", "conf": 0.5, "refs": ["a"]}), ("MEM_PUT", {"tier": 3, "key": "k", "text": "t"}),
             ("MEM_GET", {"tier": 0, "key": "k"}), ("ROUTE", {"role": "think", "to": "x"}), ("SWAP", {"model": "m", "action": "load"}),
             ("PREFIX", {"hash": "ab", "model": "m", "action": "save"}), ("EVENT", {"name": "e", "data": {"a": 1}}), ("ERR", {"code": "E"})]
    for op, b in cases:
        r, d = rt(op, b); assert d == r and opname(d) == op

def test_compress_large_and_small():
    big = make("THOUGHT", {"kind": "k", "text": "аб" * 2000}, src="model:a")
    f = encode(big); assert f[3] == 1 and len(f) < 4000 and decode(f) == big
    assert encode(make("PING"))[3] == 0

def test_digest_independent_of_key_order():
    a = make("MEM_PUT", {"tier": 1, "key": "k", "text": "t", "meta": {"a": 1, "b": 2}}, src="service:x", seq=1, ts=1)
    b = make("MEM_PUT", {"meta": {"b": 2, "a": 1}, "text": "t", "key": "k", "tier": 1}, src="service:x", seq=1, ts=1)
    assert a["dg"] == b["dg"]

def test_tamper_detected():
    r = make("REQ", {"role": "mind", "text": "hi"}, src="owner:x")
    r["body"]["text"] = "evil"
    with pytest.raises(DigestError): verify(r)
    r2 = make("PING"); r2["seq"] += 1
    with pytest.raises(DigestError): verify(r2)

NEG = [
 ("REQ", {"role": "m"}), ("REQ", {"role": "m", "text": 1}), ("REQ", {"role": "m", "text": "t", "zzz": 1}),
 ("REQ", {"role": "m", "text": "t", "max_tokens": True}), ("MEM_PUT", {"tier": 9, "key": "k", "text": "t"}),
 ("MEM_PUT", {"tier": -1, "key": "k", "text": "t"}), ("SWAP", {"model": "m", "action": "explode"}),
 ("THOUGHT", {"kind": "k", "text": "t", "refs": "notlist"}), ("EVENT", {"name": "e", "data": []}), ("ERR", {}),
]
@pytest.mark.parametrize("op,body", NEG)
def test_negative_fields(op, body):
    with pytest.raises(CodecError): make(op, body, src="owner:o")

def test_unknown_op_and_permissions():
    with pytest.raises(CodecError): make("NOPE")
    with pytest.raises(PermError): make("SWAP", {"model": "m", "action": "load"}, src="model:inkling")
    with pytest.raises(PermError): make("MEM_PUT", {"tier": 1, "key": "k", "text": "t"}, src="journal:selfheal")
    make("SWAP", {"model": "m", "action": "load"}, src="service:nox_model_manager")

def test_frame_negative():
    f = encode(make("PING"))
    for bad in (b"", f[:5], b"XX" + f[2:], f[:2] + b"\x09" + f[3:], f[:3] + b"\x02" + f[4:], f + b"x", f[:-1]):
        with pytest.raises(CodecError): decode(bad)
    with pytest.raises(CodecError): decode(f[:4] + struct.pack(">I", 1 << 30) + f[8:])
    # corrupted payload byte -> msgpack/digest error
    g = bytearray(encode(make("REQ", {"role": "a", "text": "hello"}, src="owner:o"))); g[-2] ^= 0xFF
    with pytest.raises(CodecError): decode(bytes(g))

def test_schema_version_rejected():
    r = make("PING"); r["v"] = 2
    with pytest.raises(CodecError): verify(r)

def test_text_boundary():
    r = from_text("RESP", '{"role":"mind","text":"ok"}', src="model:inkling")
    assert "RESP" in to_text(r)
    for t in ("not json", "[1]", '{"role":"mind"}'):
        with pytest.raises(CodecError): from_text("RESP", t, src="model:inkling")

def test_journal_adapter():
    r = from_journal_line('{"kind":"heal","msg":"restarted x"}'); assert r["body"] == {"kind": "heal", "text": "restarted x"}
    assert from_journal_line('{"a":1}')["body"]["kind"] == "event"
    with pytest.raises(CodecError): from_journal_line("garbage")

def test_socket_stream():
    a, b = socket.socketpair()
    recs = [make("PING"), make("EVENT", {"name": "e"}, src="swarm:w1")]
    for r in recs: write_frame(a, r)
    assert [read_frame(b) for _ in recs] == recs

def test_bus_call(tmp_path):
    import threading, time
    from nox_codec import bus
    p = str(tmp_path / "s.sock")
    threading.Thread(target=bus.serve, args=("t", lambda r: make("RESP", {"role": "x", "text": "pong"}, src="service:t"), p), daemon=True).start()
    for _ in range(50):
        if os.path.exists(p): break
        time.sleep(0.02)
    r = bus.call("t", make("REQ", {"role": "x", "text": "ping"}, src="owner:o"), p)
    assert r["body"]["text"] == "pong" and oct(os.stat(p).st_mode & 0o777) == "0o600"
