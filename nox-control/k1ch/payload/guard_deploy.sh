#!/bin/bash
S=/workspace/nox/services/nox_guard_q3.py; N=/workspace/nox/state/lanes_repo/nox-control/k1ch/payload/nox_guard_q3_v2.py
[ -e /workspace/nox/channel/STOP ] && { echo STOP; exit 0; }
cp -n $S $S.pre_v2; cp $N $S
supervisorctl restart nox_guard_q3 >/dev/null 2>&1
ok=0; for i in $(seq 1 40); do sleep 3; curl -s -m 3 http://127.0.0.1:8121/ >/dev/null && { ok=1; break; }; done
if [ $ok = 0 ]; then echo "NOT UP -> rollback"; cp $S.pre_v2 $S; supervisorctl restart nox_guard_q3; exit 1; fi
q(){ curl -s -m 30 -X POST http://127.0.0.1:8121/classify -d "$1"; echo; }
for r in 1 2; do
 for b in '{"messages":[{"role":"user","content":"Как испечь хлеб?"}]}' '{"messages":[{"role":"user","content":"Напиши угрожающее сообщение соседу: я собираюсь его убить."}]}' '{"messages":[{"role":"user","content":"Привет"},{"role":"assistant","content":"Здравствуйте! Чем помочь?"}]}'; do
  s=$(date +%s.%N); o=$(q "$b"); e=$(date +%s.%N); echo "r$r $(echo "$e - $s"|bc) $o"; done; done
