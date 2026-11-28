echo "K1: e8_probe1 (read-only)"; N=/workspace/nox; S=$N/state/core; M=$N/state/mind
python3 -I - <<'PY'
import json
o=json.load(open("/workspace/nox/state/core/weekly_exam.json"))
print("ts",o["ts"],"score",o["score"],"passed",o["passed"],"measured",o["measured"],"probe",o["probe"])
for r in o["rows"]: print(r["test"][:44],"|",r["pass"],"|",json.dumps(r["value"],ensure_ascii=False)[:150],"|",r["reason"][:170],"|",r["sec"])
PY
echo hist; tail -6 $S/exam_history.jsonl | cut -c1-200; ls $S | grep exam_day | tail -3
supervisorctl status 2>/dev/null | grep -i -E "exam|chat|body|llama" | cut -c1-110
pgrep -fa 'char_cycle|train_dpo|rel_gates|weekly_exam' | cut -c1-110
ls $N/ops/dpo/*.off $N/state/*.off $N/state/orch 2>/dev/null | head -20
nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader
echo ece; cat $M/ece.json | cut -c1-900; wc -l $M/calibration.jsonl; tail -3 $M/calibration.jsonl | cut -c1-250
echo md5; md5sum $N/mods/weekly_exam.py $N/mods/ece_calc.py | cut -c1-12
date -u +%FT%TZ
echo END
