echo "K1: t1_probe7"
N=/workspace/nox; PY=$N/venv/bin/python
cd /tmp && CUDA_VISIBLE_DEVICES= HF_HUB_OFFLINE=1 nice -n 19 $PY -I - <<'PY2' 2>&1 | grep -v -E "^W11|Unsloth|xformers|unsloth" | cut -c1-170 | head -150
import inspect, re
from trl import DPOTrainer
src=inspect.getsource(DPOTrainer)
print(src[35300:36300]); print("=====B"); print(src[45900:46700]); print("=====C"); print(src[70500:71300]); print("=====D"); print(src[72300:73200]); print("=====E"); print(src[81800:82700])
PY2
echo END
