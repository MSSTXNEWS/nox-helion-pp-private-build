#!/bin/bash
# live_loop: разведка 5, только чтение
cd /workspace/nox
grep -nE "_glm_compat\(|_core_health_fast\(|p *(==|in) *\(?\"/(glm|api/core|core)|startswith\(\"/glm" web/pkg/server/web_server.py | cut -c1-200
for p in /glm/health /glm/v1/models /api/core/health; do echo "$p: $(curl -s -m 6 -w ' [%{http_code}]' http://127.0.0.1:8091$p | head -c 260 | tr '\n' ' ')"; done
python3 - <<'PY'
import sqlite3
c=sqlite3.connect("file:state/memory/s03_unified_mind.sqlite?mode=ro",uri=True)
T="v132_bitemporal_facts"
q=lambda s:c.execute(s).fetchall()
print("total",q("select count(*) from %s"%T))
for col in ("valid_to","invalid_at","superseded_by","valid_from","disputed","view_scope"):
    print(col,"types",q("select typeof(%s),count(*) from %s group by 1"%(col,T)))
    print(col,"top",q("select substr(cast(%s as text),1,25),count(*) from %s group by 1 order by 2 desc limit 4"%(col,T)))
PY
