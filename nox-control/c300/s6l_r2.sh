echo "K1: s6l_r2"
S=/workspace/nox/state/s6; echo "running=$(pgrep -f 'persona_exam.py --chat' | wc -l) keep_lines=$(wc -l < $S/exam_q31.keep)"
for k in exam_live exam_q30 exam_q31; do echo $k; python3 -I /workspace/nox/mods/persona_exam.py --score-keep $S/$k.keep | cut -c1-330; done
F=$(find /workspace/nox/state /workspace/nox/web -name chat_fallback.log 2>/dev/null | head -1); echo "log=$F lines=$(wc -l < $F)"
echo "cap_seen=$(grep -c cap_seen $F) cap_gate=$(grep -c cap_gate $F)"; grep -o "cap_[a-z]*=[0-9]*" $F | sort | uniq -c | sort -rn | head -6
F2=$F; echo "cap lines by day:"; grep -E "cap_seen|cap_gate" $F | cut -c1-10 | sort | uniq -c | tail -3
echo END
