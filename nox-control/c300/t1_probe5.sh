echo "K1: t1_probe5"
N=/workspace/nox; PY=$N/venv/bin/python
cd /tmp && CUDA_VISIBLE_DEVICES= HF_HUB_OFFLINE=1 nice -n 19 $PY -I - <<'PY2' 2>&1 | grep -v -i -E "unsloth|xformers|Warning" | cut -c1-200 | head -120
import inspect, re, dataclasses
from trl import DPOConfig, DPOTrainer
names=[f.name for f in dataclasses.fields(DPOConfig)]
for f in dataclasses.fields(DPOConfig):
    if re.search(r"padding|precompute|dataset_num|truncation|max_len|max_prompt|loss_type|ref_|use_weighting|activation|liger|dataloader_num|pad_to|model_init|use_logits|gradient_check",f.name): print("F",f.name,repr(f.default)[:40])
src=inspect.getsource(DPOTrainer)
i=src.find("def _precompute_ref_logps"); print(src[i:i+2600])
i=src.find("precompute_ref_batch_size"); print(src[i-300:i+500])
PY2
echo END
