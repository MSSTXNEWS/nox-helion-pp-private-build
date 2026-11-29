echo "K1: t1_probe12"
N=/workspace/nox; D=$N/ops/dpo; PY=$N/venv/bin/python
cd /tmp && CUDA_VISIBLE_DEVICES= HF_HUB_OFFLINE=1 OMP_NUM_THREADS=2 nice -n 19 $PY -I - <<'PY2' 2>&1 | grep -v -E "^W11|^\[fla|Unsloth|unsloth|xformers" | cut -c1-200 | tail -20
import sys, json; sys.path.insert(0, "/workspace/nox/ops/dpo")
import dpo_fast as DF
from datasets import load_dataset
from transformers import AutoTokenizer
ac=json.load(open("/workspace/nox/distill_v2/ckpt_keep/best_step_0075_hold1.1159_11231724/adapter_config.json"))
tok=AutoTokenizer.from_pretrained(ac["base_model_name_or_path"], local_files_only=True)
tr=load_dataset("json", data_files="/workspace/nox/ops/dpo/dpo_mix_v2.jsonl", split="train").shuffle(seed=7).select(range(1280))
est=DF.est_lens([tr[i] for i in range(len(tr))], tok); s=sorted(est); print("n",len(est),"p50",s[640],"p95",s[1215],"max",s[-1],"over448",sum(x>448 for x in est),"over256",sum(x>256 for x in est))
for TB in (1200,1600,2400,3200):
    A=DF.choose_A(est,16,TB); b,w,c=DF.plan(est,16,A); print("TB",TB,"A",A,"micro",len(b),"worst",w,"blocks_over_TB",sum(1 for x in c if x>TB))
PY2
ps -o etimes=,cmd= -p $(pgrep -f rel_gates.py | head -1) 2>/dev/null | cut -c1-60
ls -t $N/distill_v2/gates/ 2>/dev/null | head -3
echo END
