#!/bin/bash
# Возврат всего из карантина обратно по исходным путям из манифеста (models_manifest.json).
# Нужен, т.к. карантин отработал раньше, чем поднялся разнообразный совет, и забрал нужные модели.
set -u
ROOT=/workspace/nox; MDIR=$ROOT/models; Q=$MDIR/_to_delete; MAN=$ROOT/state/models_manifest.json
LOG=$ROOT/logs/restore_quarantine.txt; exec > >(tee "$LOG") 2>&1
echo "=== ВОЗВРАТ ИЗ КАРАНТИНА $(date -u +%FT%TZ) ==="
[ -d "$Q" ] || { echo "карантина нет ($Q) — нечего возвращать"; exit 0; }
[ -f "$MAN" ] || { echo "нет манифеста $MAN — не знаю исходные пути"; exit 1; }

python3 - "$MAN" "$Q" <<'PY'
import json,sys,os,shutil
man,Q=sys.argv[1],sys.argv[2]
rows=json.load(open(man))
ok=miss=skip=0
for r in rows:
    if r.get("keep")!="cand": continue
    dst=r["path"]; src=os.path.join(Q, os.path.basename(dst))
    if os.path.exists(dst): skip+=1; continue              # уже на месте
    if not os.path.exists(src): miss+=1; print("  нет в карантине:", os.path.basename(dst)); continue
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.move(src,dst); ok+=1; print("  возвращено:", dst)
print(f"ИТОГО: возвращено={ok} пропущено(уже на месте)={skip} отсутствует={miss}")
PY

echo "-- остаток в карантине --"; ls -la "$Q" 2>/dev/null | tail -n +2 | sed 's/^/  /' || echo "  (пусто)"
rmdir "$Q" 2>/dev/null && echo "карантин пуст, папка удалена"
echo "=== ГОТОВО ==="
