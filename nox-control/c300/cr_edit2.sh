echo "K1: cr_edit2 (edit sidecar v2 + inpaint test; numbers/codes)"; export RUNNER_TRACKING_ID=""
N=/workspace/nox; PY=$N/venv/bin/python; R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300/bundles
W=$(mktemp -d); curl -fsSL $R/enc_in/cr_fp5.enc -o $W/e; curl -fsSL $R/enc_in/cr_fp5.key -o $W/k
openssl pkeyutl -decrypt -inkey $N/state/keys/inbox.pem -in $W/k -out $W/kk && openssl enc -d -aes-256-cbc -pbkdf2 -in $W/e -pass file:$W/kk | tar xzf - -C $W || { echo DECRYPT_FAIL; exit 0; }
cp -a $N/mods/nox_edit.py $N/mods/nox_edit.py.bak_$(date +%s); cp $W/nox_edit.py $N/mods/nox_edit.py
pkill -f 'mods/nox_edit.py'; sleep 2
cd $N/mods && setsid nohup $PY -I $N/mods/nox_edit.py >> $N/state/nox_edit.out 2>&1 < /dev/null &
sleep 4; echo "edit_health=$(curl -s -m 5 http://127.0.0.1:18799/health | head -c 40)"
A=$(ls -t $N/state/assets | head -1); echo "asset=$A free_MiB=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits)"
$PY -I - "$A" <<'PY' 2>&1 | tail -8 | cut -c1-260
import sys, json, base64, io, time, urllib.request, urllib.error
import numpy as np
from PIL import Image
a = sys.argv[1]
def call(path, body=None):
    q = urllib.request.Request("http://127.0.0.1:18799" + path, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json", "X-NOX-User": "owner"})
    try: return urllib.request.urlopen(q, timeout=400).read()
    except urllib.error.HTTPError as e: return b"HTTP%d " % e.code + e.read()[:120]
m = json.loads(call("/api/asset/%s/meta" % a)); W, H = m["w"], m["h"]
mk = Image.new("L", (W, H), 0); mk.paste(255, (W // 3, H // 3, 2 * W // 3, 2 * H // 3)); b = io.BytesIO(); mk.save(b, "PNG")
t = time.time(); r = call("/api/edit/inpaint", {"asset_id": a, "mask_b64": base64.b64encode(b.getvalue()).decode(), "prompt": "красный воздушный шар в небе", "strength": 0.7})
print("inpaint", r[:160], "sec", round(time.time() - t, 1))
if r[:1] == b"{":
    A = Image.open(io.BytesIO(call("/api/asset/%s?v=orig" % a))).convert("RGB"); B = Image.open(io.BytesIO(call("/api/asset/%s?v=cur" % a))).convert("RGB")
    d = np.abs(np.asarray(A, int) - np.asarray(B, int)).sum(2); mm = np.asarray(mk) > 0
    print("outside_mask_changed_px", int((d[~mm] > 12).sum()), "of", int((~mm).sum()), "inside_changed_share", round(float((d[mm] > 12).mean()), 3), "compare_png_bytes", len(call("/api/edit/compare/%s" % a)))
PY
rm -rf $W; echo END
