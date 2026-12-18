"""nox_prefix_cache: shared mega-context prefix + llama.cpp slot save/restore (stock /slots API).
Rules: prefix must be byte-identical across calls (llama.cpp reuses KV only for an identical token prefix);
volatile content goes AFTER the prefix. Needs llama-server with --slot-save-path (and slots endpoint enabled).
UNVERIFIED on K1: ik_llama.cpp slot save/restore support (README does not list it) - probe() checks it read-only-ish.
"""
import hashlib, json, os, re, unicodedata, urllib.request, urllib.error

class PrefixError(RuntimeError): pass

def normalize(s):
    s = unicodedata.normalize("NFC", s).replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(l.rstrip() for l in s.split("\n")).strip("\n") + "\n"

def build_prefix(blocks):
    """blocks: list of (name, text). Order is as given (caller keeps it stable); stable header per block."""
    seen = set(); out = []
    for name, text in blocks:
        if name in seen or not re.fullmatch(r"[A-Za-z0-9_.-]+", name): raise PrefixError(f"bad/dup block {name!r}")
        seen.add(name); out.append(f"### {name}\n{normalize(text)}")
    return "".join(out)

def prefix_hash(prefix, model_id, quant_tag=""):
    return hashlib.sha256(f"{model_id}|{quant_tag}|".encode() + prefix.encode()).hexdigest()[:32]

def compose(prefix, volatile):
    """Prefix first, volatile tail last; never the other way."""
    return prefix + volatile

def slot_filename(h, model_id):
    return f"nox_{re.sub(r'[^A-Za-z0-9_.-]', '_', model_id)}_{h}.bin"

class SlotClient:
    def __init__(self, base_url, timeout=30, opener=None):
        if not base_url.startswith("http://127.0.0.1") and not base_url.startswith("http://localhost"):
            raise PrefixError("loopback only")
        self.base, self.timeout = base_url.rstrip("/"), timeout
    def _post(self, path, body):
        req = urllib.request.Request(self.base + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r: return json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e: raise PrefixError(f"HTTP {e.code}: {e.read()[:200]!r}")
        except urllib.error.URLError as e: raise PrefixError(str(e))
    def save(self, slot, filename): return self._post(f"/slots/{int(slot)}?action=save", {"filename": filename})
    def restore(self, slot, filename): return self._post(f"/slots/{int(slot)}?action=restore", {"filename": filename})
    def warm(self, prefix, slot=0):
        """Prefill prefix into slot with n_predict=0-ish call (1 token) so KV holds the prefix."""
        return self._post("/completion", {"prompt": prefix, "n_predict": 1, "id_slot": int(slot), "cache_prompt": True})

class Manifest:
    """Tracks which prefix hash has a saved slot file. Atomic JSON write."""
    def __init__(self, path):
        self.path = path; self.d = {}
        if os.path.exists(path):
            with open(path) as f: self.d = json.load(f)
    def has(self, h): return h in self.d
    def put(self, h, filename, model_id, ntok=None):
        self.d[h] = {"file": filename, "model": model_id, "ntok": ntok}
        tmp = self.path + ".tmp"
        with open(tmp, "w") as f: json.dump(self.d, f, sort_keys=True)
        os.replace(tmp, self.path)

def ensure_loaded(client, manifest, prefix, model_id, slot=0, quant_tag="", slot_dir=None):
    """restore if saved (and file exists), else warm+save. Returns ('restored'|'warmed', hash)."""
    h = prefix_hash(prefix, model_id, quant_tag); fn = slot_filename(h, model_id)
    if manifest.has(h) and (slot_dir is None or os.path.exists(os.path.join(slot_dir, fn))):
        try: client.restore(slot, fn); return "restored", h
        except PrefixError: pass  # stale file (e.g. model changed) -> re-warm
    client.warm(prefix, slot); client.save(slot, fn); manifest.put(h, fn, model_id)
    return "warmed", h
