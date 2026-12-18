import os, sys, json, threading, http.server, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from nox_prefix_cache import prefix as P

def test_normalize_and_hash_stable():
    a = P.build_prefix([("canon", "A  \r\nB\n\n"), ("rules", "x")]); b = P.build_prefix([("canon", "A\nB"), ("rules", "x\n")])
    assert a == b and P.prefix_hash(a, "m") == P.prefix_hash(b, "m")
    assert P.prefix_hash(a, "m") != P.prefix_hash(a, "m2") != P.prefix_hash(a, "m", "q8")
    assert P.build_prefix([("a", "x"), ("b", "y")]) != P.build_prefix([("b", "y"), ("a", "x")])
def test_bad_blocks():
    for bl in ([("a", "x"), ("a", "y")], [("a b", "x")], [("", "x")]):
        with pytest.raises(P.PrefixError): P.build_prefix(bl)
def test_compose_prefix_first():
    p = P.build_prefix([("a", "x")]); assert P.compose(p, "Q").startswith(p)
def test_filename_safe():
    assert "/" not in P.slot_filename("h", "../evil/model"); 
def test_loopback_only():
    with pytest.raises(P.PrefixError): P.SlotClient("http://10.0.0.1:8080")

class H(http.server.BaseHTTPRequestHandler):
    log = []; fail_restore = False
    def do_POST(s):
        n = int(s.headers.get("Content-Length", 0)); body = json.loads(s.rfile.read(n))
        H.log.append((s.path, body))
        if "restore" in s.path and H.fail_restore: s.send_response(400); s.end_headers(); s.wfile.write(b"{}"); return
        s.send_response(200); s.end_headers(); s.wfile.write(b"{}")
    def log_message(*a): pass

def test_ensure_loaded_flow(tmp_path):
    srv = http.server.HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    c = P.SlotClient(f"http://127.0.0.1:{srv.server_port}"); m = P.Manifest(str(tmp_path / "m.json"))
    pre = P.build_prefix([("a", "hello")])
    st, h = P.ensure_loaded(c, m, pre, "mind", slot_dir=str(tmp_path)); assert st == "warmed"
    assert [p.split("?")[0] for p, _ in H.log] == ["/completion", "/slots/0"] and H.log[1][1]["filename"].endswith(".bin")
    (tmp_path / P.slot_filename(h, "mind")).write_bytes(b"x")
    H.log.clear(); st, _ = P.ensure_loaded(c, m, pre, "mind", slot_dir=str(tmp_path)); assert st == "restored" and "restore" in H.log[0][0]
    H.log.clear(); H.fail_restore = True; st, _ = P.ensure_loaded(c, m, pre, "mind", slot_dir=str(tmp_path)); assert st == "warmed"
    srv.shutdown(); assert P.Manifest(str(tmp_path / "m.json")).has(h)
