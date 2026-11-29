echo "K1: t1_probe3"
N=/workspace/nox; D=$N/ops/dpo; PY=$N/venv/bin/python
cd /tmp && nice -n 19 env HF_HUB_OFFLINE=1 CUDA_VISIBLE_DEVICES= $PY -I - <<'PY' 2>&1 | grep -v -i -E "unsloth|xformers|Warning" | tail -40
import json, importlib, collections
for m in ["torch","transformers","trl"]:
    x=importlib.import_module(m); print(m, x.__version__)
N="/workspace/nox"; D=N+"/ops/dpo"
ac=json.load(open(N+"/distill_v2/ckpt_keep/best_step_0075_hold1.1159_11231724/adapter_config.json"))
print("base_len", len(ac["base_model_name_or_path"]), "r", ac.get("r"), "alpha", ac.get("lora_alpha"), "targets", len(ac.get("target_modules",[])))
rows=[json.loads(l) for l in open(D+"/dpo_mix_v2.jsonl") if l.strip()]
o=rows[0]; print("n", len(rows), "keys", sorted(o.keys()), {k:type(v).__name__ for k,v in o.items()})
if isinstance(o["prompt"],list): print("prompt_msgs", len(o["prompt"]), "roles", [m.get("role") for m in o["prompt"]])
from transformers import AutoTokenizer
tok=AutoTokenizer.from_pretrained(ac["base_model_name_or_path"], local_files_only=True); print("tok", type(tok).__name__, "base", ac["base_model_name_or_path"].split("/")[-1])
def ids(o):
    P,C,R=o["prompt"],o["chosen"],o["rejected"]
    if isinstance(P,list):
        pi=tok(tok.apply_chat_template(P,tokenize=False,add_generation_prompt=True),add_special_tokens=False)["input_ids"]
        ci=tok(C if isinstance(C,str) else C[-1]["content"],add_special_tokens=False)["input_ids"]; ri=tok(R if isinstance(R,str) else R[-1]["content"],add_special_tokens=False)["input_ids"]
        return len(pi),len(ci),len(ri)
    return len(tok(P)["input_ids"]),len(tok(C)["input_ids"]),len(tok(R)["input_ids"])
import statistics
L=[ids(o) for o in rows]
mx=sorted(max(p+c,p+r) for p,c,r in L); n=len(mx)
q=lambda a,x:a[min(len(a)-1,int(x*len(a)))]
print("maxlen p50 p90 p95 p98 p99 max", [q(mx,x) for x in (.5,.9,.95,.98,.99)], mx[-1])
pl=sorted(p for p,c,r in L); print("prompt p50 p95 max", q(pl,.5), q(pl,.95), pl[-1])
cl=sorted(max(c,r) for p,c,r in L); print("compl p50 p95 max", q(cl,.5), q(cl,.95), cl[-1])
for T in (256,320,384,448,512,576,640): print("trunc>",T, sum(1 for x in mx if x>T), "of", n, "mean_len", round(sum(min(x,T) for x in mx)/n,1))
PY
#grep -a -n -i -E "precompute|reference log|ref.*log" $D/run7.log | tail -3 | cut -c1-160
$PY -I - <<'PY2' 2>&1 | tail -30
import inspect, re, dataclasses
from trl import DPOConfig, DPOTrainer
names=[f.name for f in dataclasses.fields(DPOConfig)]
print([n for n in names if re.search(r"padding|precompute|dataset_num|truncation|max_len|max_prompt|logits_to_keep|loss_type|ref_|use_weighting|activation|liger|dataloader",n)])
src=inspect.getsource(DPOTrainer)
for k in ("precompute_ref_log_probs","precompute_ref_batch_size","padding_free","use_logits_to_keep","dataloader_num_workers"):
    print(k, len(re.findall(k,src)))
i=src.find("def compute_ref_log_probs"); print(src[i:i+1800])
PY2
echo END
