"""Тестовое окружение (ТОЛЬКО для сборочной проверки в клоне; не нативное доказательство K1). Ключ генерируется во временном каталоге."""
import hashlib, hmac, json, os, tempfile, time, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

def sign(d: dict, key: bytes) -> dict:
    d = {k: v for k, v in d.items() if k != "mac"}
    c = json.dumps(d, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    d["mac"] = hmac.new(key, c, hashlib.sha256).hexdigest(); return d

def make_env(stop=False, ttl=3600, budget=None, owner_seen=True, manifest=True):
    d = Path(tempfile.mkdtemp(prefix="nox_t_"))
    os.environ["NOX_STATE_DIR"] = str(d)
    import secrets; key = secrets.token_hex(32).encode(); (d / "k.bin").write_bytes(key); os.environ["NOX_OWNER_MAC_KEY_FILE"] = str(d / "k.bin")
    m = {"stop": stop, "not_after": time.time() + ttl, "budget": budget or {"seconds": 1e6, "tokens": 1e7, "units": 1e5}, "scope": ["sandbox"]}
    (d / "mandate.json").write_text(json.dumps(sign(m, key)))
    if owner_seen: (d / "owner_seen").write_text(str(time.time()))
    from nox.safety import protected_core
    if manifest: (d / "core_manifest.json").write_text(json.dumps(sign({"files": protected_core.core_digest()}, key)))
    return d, key

class FakeBackend:
    """Детерминированный бэкенд моделей для тестов (не нативные модели)."""
    def __init__(self): self.calls = []
    def generate(self, model, prompt, **kw):
        self.calls.append(model)
        if model.startswith("advisor") or model in ("auditor", "scout", "judge"):
            adv = model != "advisor-b"
            return json.dumps({"claims": [{"claim": "Ответ X корректен", "source": "doc:canon" if adv else "none", "confidence": 0.8}], "summary": f"от {model}"})
        if model in ("builder-b",): return "```python\nimport unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        self.assertEqual(add(1, 2), 3)\n```"
        return "```python\ndef add(a, b):\n    return a + b\n```"

def make_services():
    from nox.models.absorb import Registry, ModelSpec, ModelPort
    from nox.roles import Services
    reg = Registry()
    from nox.roles.passport_roles import TABLE
    names = {"builder-a", "builder-b", "builder-c", "builder-d", "builder-e", "verifier", "forge", "reflector", "advisor-a", "advisor-b", "auditor", "scout", "judge"} | {r[4] for r in TABLE if r[4] != "none"}
    for n in sorted(names):
        reg.add(ModelSpec(n, "org/" + n, "a" * 40, "apache-2.0", 4, "HOT"))
    fb = FakeBackend()
    return Services(model=ModelPort(reg, fb), registry=reg), fb
