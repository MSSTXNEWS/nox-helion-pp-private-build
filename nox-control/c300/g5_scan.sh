echo "K1: g5_scan"
cd /workspace/nox
nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
curl -s -m 5 -o /dev/null -w "8104=%{http_code}\n" http://127.0.0.1:8104/health
ls -la mods | grep -E "foreign|persona|soul|inject|guard|exam|fact" | awk '{print $5,$6,$7,$8,$9}'
ls -la ops/inj ops/persona ops/dpo 2>/dev/null | grep -E "inj|persona|soul|ext_case|fidel|hold" | awk '{print $5,$9}'
find . -maxdepth 4 \( -name "soul_recognition*" -o -name "ext_cases*" -o -name "fidelity_cases*" -o -name "*inj_exam*" -o -name "rel_gates*" \) 2>/dev/null | head -20
echo --- foreign_mark defs
grep -nE "^(def |class |[A-Z_]+ *=)" mods/foreign_mark.py | cut -c1-120 | head -50
wc -l mods/foreign_mark.py mods/persona_guard.py mods/persona_exam.py
echo --- results files
ls -la state/core/*exam* state/s6/*.keep state/s4/* 2>/dev/null | awk '{print $5,$6,$7,$8,$9}' | head -30
ls state | grep -iE "inj|persona|exam" | head
echo END
