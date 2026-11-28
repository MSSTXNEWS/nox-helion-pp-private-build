echo "K1: cr_gtest2 (inpaint only; numbers/codes)"; export RUNNER_TRACKING_ID=""
N=/workspace/nox; PY=$N/venv/bin/python
A=$(ls -t $N/state/assets | head -1); echo "asset=$A free_MiB=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits) flux_off=$([ -e $N/state/flux.off ] && echo 1 || echo 0) hold_age=$(( $(date +%s) - $(stat -c %Y $N/state/orch/chat_hold 2>/dev/null || echo 0) ))"
$PY -I - "$A" <<'PY' 2>&1 | tail -8 | cut -c1-260
import sys, json, base64, io, time, urllib.request, urllib.error
from PIL import Image
a = sys.argv[1]
def call(path, body=None):
    q = urllib.request.Request("http://127.0.0.1:18799" + path, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json", "X-NOX-User": "owner"})
    try: return urllib.request.urlopen(q, timeout=400).read()
    except urllib.error.HTTPError as e: return b"HTTP%d " % e.code + e.read()[:120]
m = json.loads(call("/api/asset/%s/meta" % a)); W, H = m["w"], m["h"]
mk = Image.new("L", (W, H), 0); mk.paste(255, (W // 3, H // 3, 2 * W // 3, 2 * H // 3)); b = io.BytesIO(); mk.save(b, "PNG")
t = time.time(); r = call("/api/edit/inpaint", {"asset_id": a, "mask_b64": base64.b64encode(b.getvalue()).decode(), "prompt": "красный воздушный шар в небе", "strength": 0.7})
print("inpaint", r[:200], "sec", round(time.time() - t, 1))
PY
echo END
