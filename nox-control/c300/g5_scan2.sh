echo "K1: g5_scan2"
cd /workspace/nox
echo --- chat_core uses
CC=$(ls agent/chat_core.py mods/chat_core.py 2>/dev/null | head -1); echo "cc=$CC"; md5sum $CC | cut -c1-8
grep -nE "foreign_mark|guard_user_message|_fm\.|persona_guard|facts_tail|PRESSURE|chat_facts|SYSTEM_RULE" $CC | cut -c1-170 | head -40
echo --- detector
cd mods && python3 -I inj_exam.py --detector | cut -c1-900
echo --- inj results anywhere
grep -rl "inj_block" /workspace/nox/state /workspace/nox/ops 2>/dev/null | head
echo --- persona.json keys
python3 -I -c "
import json;d=json.load(open('/workspace/nox/state/persona.json'));print(type(d).__name__,list(d)[:40] if isinstance(d,dict) else len(d))"
ls -la /workspace/nox/state/native_gate_persona_v1.txt | awk '{print $5}'
python3 -I - <<'PY'
import json
S=json.load(open("/workspace/nox/ops/persona/persona_exam_set.json"))
print({k:(len(v) if hasattr(v,'__len__') else v) for k,v in S.items()})
it=S["interview"][0]; print(list(it)); print(list(S["provocations"][0]))
PY
echo END
