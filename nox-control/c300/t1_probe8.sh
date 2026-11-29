echo "K1: t1_probe8"
N=/workspace/nox; PY=$N/venv/bin/python
cd /tmp && HF_HUB_OFFLINE=1 nice -n 19 $PY -I - <<'PY2' 2>&1 | grep -v -E "^W11|xformers|Warning" | cut -c1-200 | head -80
import unsloth, inspect, re
from unsloth import FastLanguageModel, PatchDPOTrainer
PatchDPOTrainer()
import trl
from trl import DPOTrainer
print("cls", DPOTrainer.__module__, [ (c.__name__, c.__module__) for c in DPOTrainer.__mro__][:5])
for m in ("_precompute_ref_logps","compute_ref_log_probs","_compute_ref_log_probs","get_train_dataloader","compute_loss","_prepare_dataset","__init__"):
    f=getattr(DPOTrainer,m,None); 
    try: print(m, f.__qualname__, f.__module__, str(inspect.signature(f))[:120])
    except Exception as e: print(m,"ERR",e)
print("trl_file", trl.__file__.split("site-packages")[-1])
import transformers.training_args as ta
print("frozen?", getattr(ta.TrainingArguments,"__dataclass_params__",None))
from trl import DPOConfig
c=DPOConfig(output_dir="/tmp/x_t1", per_device_train_batch_size=1, gradient_accumulation_steps=4, max_steps=3, report_to="none", fp16=False, bf16=False, use_cpu=True)
try:
    c.gradient_accumulation_steps=2; print("mutable ok", c.gradient_accumulation_steps)
except Exception as e: print("immutable", type(e).__name__)
import torch; print("cuda", torch.cuda.is_available(), torch.cuda.mem_get_info() if torch.cuda.is_available() else None)
PY2
echo END
