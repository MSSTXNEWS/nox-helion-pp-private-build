echo "K1: cr_chk"; N=/workspace/nox; A=$(ls -t $N/state/assets | head -1)
$N/venv/bin/python -I - "$N/state/assets/$A" <<'PY'
import sys, json, os
import numpy as np
from PIL import Image
d = sys.argv[1]; m = json.load(open(d + "/meta.json")); print("asset", os.path.basename(d), "w,h", m["w"], m["h"], "versions", [(v["n"], v["kind"], v.get("sec")) for v in m["versions"]])
if len(m["versions"]) > 1:
    A = np.asarray(Image.open(d + "/v0.png").convert("RGB"), int); B = np.asarray(Image.open(d + "/v%d.png" % m["versions"][-1]["n"]).convert("RGB"), int)
    W, H = m["w"], m["h"]; mm = np.zeros((H, W), bool); mm[H // 3:2 * H // 3, W // 3:2 * W // 3] = True
    df = np.abs(A - B).sum(2); print("outside_changed_px", int((df[~mm] > 12).sum()), "of", int((~mm).sum()), "inside_changed_share", round(float((df[mm] > 12).mean()), 3))
PY
ps -eo etimes,args | grep -E '/bin/sd ' | grep -v grep | awk '{print "sd_running_s",$1}' | head -2
echo END
