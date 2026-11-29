echo "K1: t1_probe1"
N=/workspace/nox; D=$N/ops/dpo; PY=$N/venv/bin/python
echo "md5 train_dpo=$(md5sum < $D/train_dpo.py | cut -c1-8) cc=$(md5sum < $D/char_cycle.sh | cut -c1-8) rel_gates=$(md5sum < $D/rel_gates.py | cut -c1-8) lines_td=$(wc -l < $D/train_dpo.py)"
ls $D | tr '\n' ' ' | cut -c1-1500; echo
$PY -I - <<'PY' 2>&1 | tail -12
import importlib
for m in ["torch","transformers","trl","unsloth","peft","bitsandbytes","flash_attn","xformers","datasets","accelerate","triton","unsloth_zoo"]:
    try:
        x=importlib.import_module(m); print(m, getattr(x,"__version__","?"))
    except Exception as e: print(m,"NO",type(e).__name__)
PY
nvidia-smi --query-gpu=index,name,compute_cap,memory.used,memory.total,utilization.gpu --format=csv,noheader
pgrep -af 'train_dpo|rel_gates|char_cycle|llama-server' | sed -E 's/--data [^ ]+/--data X/' | cut -c1-230
ls -la --time-style=+%m-%d_%H:%M $D/run7.log $D/dpo_mix_v2.jsonl $D/dpo_mix.jsonl $D/dpo3_eval.jsonl $D/char_cycle.sh 2>&1 | awk '{print $5,$6,$7}'
echo "now=$(date -u +%m-%d_%H:%M)"
grep -a -E '[0-9]+/[0-9]+ \[' $D/run7.log | tail -2 | tr '\r' '\n' | tail -3 | cut -c1-200
grep -a -c "char_cycle" $D/run7.log
nproc; free -g | sed -n 2p; df -h $N | tail -1
ls -d $N/distill_v2/ckpt_keep/cand_dpo_* 2>/dev/null | tail -4
for f in $N/distill_v2/ckpt_keep/cand_dpo_*/../../../ops/dpo/dpo_report.json $D/dpo_report.json; do [ -f $f ] && python3 -c "import json;r=json.load(open('$f'));print({k:r[k] for k in r if k in('steps','sec','loss','peak_vram_mib','pairs','t')})"; done 2>/dev/null | tail -3
echo END
