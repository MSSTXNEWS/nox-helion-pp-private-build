"""nox_bus: service around accel/nox_codec (unix-socket typed bus; msgpack+zstd). Ping/status handler. Needs accel venv."""
import os, sys, threading
from .common import *
NAME = "nox_bus"
sys.path.insert(0, os.path.join(ROOT, "accel"))
_t = None
def tick():
    global _t
    if _t is None or not _t.is_alive():
        from nox_codec import bus, codec
        h = lambda rec: codec.make("ACK", {"svc": NAME, "ts": iso(), "stop": stop_active()}, src="service:nox_bus")
        _t = threading.Thread(target=bus.serve, args=("nox_bus", h), daemon=True); _t.start()
    heartbeat(NAME, state="ok")
if __name__ == "__main__":
    run_service(NAME, tick, 30)
