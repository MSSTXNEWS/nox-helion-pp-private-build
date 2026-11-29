echo "K1: t1_probe4"
N=/workspace/nox; PY=$N/venv/bin/python
cd /tmp && CUDA_VISIBLE_DEVICES= HF_HUB_OFFLINE=1 nice -n 19 $PY -I - <<'PY2' 2>&1 | grep -v -i -E "unsloth|xformers|Warning" | cut -c1-230 | head -90
import inspect, re, dataclasses
from trl import DPOConfig, DPOTrainer
names=[f.name for f in dataclasses.fields(DPOConfig)]
print([n for n in names if re.search(r"padding|precompute|dataset_num|truncation|max_len|max_prompt|logits_to_keep|loss_type|ref_|use_weighting|activation|liger|dataloader|group_by|pad_to",n)])
src=inspect.getsource(DPOTrainer)
for k in ("precompute_ref_log_probs","precompute_ref_batch_size","padding_free","use_logits_to_keep","dataloader_num_workers","group_by_length"):
    print(k, len(re.findall(k,src)))
i=src.find("precompute_ref_log_probs"); 
for m in re.finditer(r"def (get_train_dataloader|get_eval_dataloader|_precompute_ref_logps|_prepare_dataset|tokenize_row|_compute_loss|concatenated_forward|_get_train_sampler)",src): print("DEF",m.group(1))
i=src.find("def get_train_dataloader"); print(src[i:i+2600])
PY2
echo END
