"""Unix-socket bus: one local broker-less transport (stdlib, no extra deps). Participants = models, supervisor programs,
swarm workers, journal. Chosen over ZeroMQ/shared-memory: zero install, loopback-only, enough for local control-plane messages.
Bulk tensors / latent exchange are OUT OF SCOPE (only possible within one architecture with a trained projector)."""
import os, socket, stat
from .codec import make, read_frame, write_frame, verify

SOCK_DIR = os.environ.get("NOX_BUS_DIR", "/workspace/nox/accel/run/bus")

def participant_id(kind, name):
    assert kind in ("model", "service", "swarm", "journal", "owner")
    return f"{kind}:{name}"

def classify(program):
    """supervisor program name -> participant id (kind inferred; override via table if needed)."""
    return participant_id("service", program)

def serve(name, handler, path=None):
    """Blocking server: handler(rec)->rec|None. Socket mode 0600, loopback FS only."""
    path = path or os.path.join(SOCK_DIR, name + ".sock"); os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    if os.path.exists(path): os.unlink(path)
    s = socket.socket(socket.AF_UNIX); s.bind(path); os.chmod(path, 0o600); s.listen(16)
    while True:
        c, _ = s.accept()
        with c:
            try:
                while True:
                    r = handler(read_frame(c))
                    if r is not None: write_frame(c, r)
            except (EOFError, ConnectionError): pass
            except Exception as e: write_frame(c, make("ERR", {"code": "HANDLER", "msg": str(e)[:200]}, src=participant_id("service", name)))

def call(name, rec, path=None, timeout=10):
    path = path or os.path.join(SOCK_DIR, name + ".sock")
    with socket.socket(socket.AF_UNIX) as c:
        c.settimeout(timeout); c.connect(path); write_frame(c, rec); return read_frame(c)
