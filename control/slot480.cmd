# slot480: АГРЕССИВНЫЙ вынос (warm+cold), крупные первыми. verified HF-источник ИЛИ sha-копия на ПК; иначе ОСТАВИТЬ + need_owner. Занятые (/proc fd+maps) пропускаются. Только точечно по манифесту, rm -rf нет.
cd /workspace/nox || exit 0
T=control_repo/tools; REP=control_reports/slot480.txt; mkdir -p control_reports state
python3 -m py_compile $T/nox_refetch.py $T/nox_lymph_guard.py || { echo "HOLD: compile"; exit 0; }
supervisorctl stop nox_lymph_guard >/dev/null 2>&1   # чтобы не работать параллельно
if pgrep -f '[n]ox_refetch.py.*sweep' >/dev/null; then echo "sweep (slot471) ещё идёт — жду"; for i in $(seq 1 60); do pgrep -f '[n]ox_refetch.py.*sweep' >/dev/null || break; sleep 10; done; fi
nohup setsid bash -c '
  { echo "=== AGGR START $(date -u +%FT%TZ)"; echo "DISK_BEFORE: $(df -BG /workspace | tail -1)"
    echo "== ЭТАП 1: sweep (verified HF-источник)"; python3 -I '$T'/nox_refetch.py sweep
    echo "== ЭТАП 2: ПК-копия для остатка без HF-источника (нужен PCLINK_START + nox_pc_share_v2)"
    python3 -I - <<PY
import importlib.util, json
s = importlib.util.spec_from_file_location("g", "'$T'/nox_lymph_guard.py"); g = importlib.util.module_from_spec(s); s.loader.exec_module(g)
c = g.cfg(); c.update(target_pct=0, protect=set(), dry=False, mirror_pc=False)
print("PC_TUNNEL_UP", g.pc_up()); print("pass freed_gb=%.2f" % (g.one_pass(c)/1e9))
PY
    echo "== НУЖЕН ВЛАДЕЛЕЦ (оставлено без источника):"; cat state/lymph_guard_need_owner.json 2>/dev/null | head -c 3000
    echo; echo "== sweep-итог:"; python3 -I -c "import json;[print(\"%s|%s|%s|%.2f\"%tuple(r)) for r in json.load(open(\"state/refetch_sweep.json\"))]" 2>&1 | head -120
    echo "== sha вынесенного:"; python3 -I -c "
import json;m=json.load(open(\"state/refetch_manifest.json\"))[\"entries\"]
for n,e in m.items():
    if e.get(\"evicted\"):
        print(\"EVICTED\",n,e[\"revision\"],e[\"repo\"],\"pc=\",bool(e.get(\"pc_files\")))
        for f in e[\"files\"]: print(\"   \",f[\"local_sha256\"],f[\"file\"])
"
    echo "DISK_AFTER: $(df -BG /workspace | tail -1)"; echo AGGR_DONE $(date -u +%FT%TZ)
  } > '$REP' 2>&1
  echo "$(date -u +%FT%TZ) slot480: агрессивный вынос, см. '$REP'" >> control_reports/express_up.txt
  supervisorctl start nox_lymph_guard >/dev/null 2>&1' >/dev/null 2>&1 < /dev/null &
for i in $(seq 1 78); do grep -q AGGR_DONE $REP 2>/dev/null && break; sleep 10; done
tail -n 80 $REP 2>/dev/null | cut -c1-220
