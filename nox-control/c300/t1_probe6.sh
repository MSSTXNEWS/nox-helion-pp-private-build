echo "K1: t1_probe6"
N=/workspace/nox; PY=$N/venv/bin/python
cd /tmp && CUDA_VISIBLE_DEVICES= HF_HUB_OFFLINE=1 nice -n 19 $PY -I - <<'PY2' 2>&1 | grep -v -E "^W11|Unsloth|xformers|unsloth" | cut -c1-190 | head -170
import inspect, re, dataclasses, trl
from trl import DPOTrainer
src=inspect.getsource(DPOTrainer)
i=src.find("_precompute_model_hash"); 
for m in re.finditer("_precompute_model_hash",src): print("MH at",m.start())
j=src.find("def _precompute_model_hash"); print(src[j-40:j+1500] if j>=0 else "no def")
k=src.find("ref_chosen_logps = torch.cat"); print(src[k-50:k+700])
print("=====COLLATOR")
import trl.trainer.dpo_trainer as T
print(inspect.getsource(T.DataCollatorForPreference)[:2600])
print("=====LOSS")
a=src.find("def _compute_loss"); print(src[a:a+300])
for kw in ("completion_mask","num_items_in_batch","sft"): print(kw,[m.start() for m in re.finditer(kw,src)][:12])
PY2
echo END
