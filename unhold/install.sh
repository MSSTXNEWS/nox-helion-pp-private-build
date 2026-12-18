#!/bin/bash
# Ставит nox_unhold (DIAGNOSE). Не перезапускает чужие программы.
cd /workspace/nox || exit 1
[ -e channel/STOP ] && { echo STOP; exit 0; }
BR=claude/nox-unhold-20261218; URL=https://github.com/MSSTXNEWS/nox-helion-pp-private-build
mkdir -p state/unhold/cache
if [ -d unhold_src/.git ]; then git -C unhold_src fetch -q --depth 1 origin $BR && git -C unhold_src reset -q --hard FETCH_HEAD
else rm -rf unhold_src; git clone -q --depth 1 --filter=blob:none --single-branch --branch $BR $URL unhold_src || exit 2; fi
[ -f state/unhold/MODE ] || echo diagnose > state/unhold/MODE
python3 -m py_compile unhold_src/unhold/nox_unhold.py || exit 3
(cd unhold_src/unhold && python3 tests/test_unhold.py 2>&1 | tail -3)
curl -fsS -m 30 -o state/unhold/cache/catalog_v2.json "https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/claude/catalog-v2-20261218/docs/catalog/CATALOG_V2_20261218.json" || echo "catalog fetch failed"
CD=$(ls -d /etc/supervisor/conf.d 2>/dev/null || echo /etc/supervisor/conf.d); mkdir -p $CD
cp unhold_src/unhold/supervisor/nox_unhold.conf $CD/nox_unhold.conf
supervisorctl reread 2>&1 | tail -2; supervisorctl update nox_unhold 2>&1 | tail -2
sleep 8; supervisorctl status nox_unhold
