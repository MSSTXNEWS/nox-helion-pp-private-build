#!/bin/bash
# Аудит диска: что занимает место и что БЕЗОПАСНО убрать. НИЧЕГО НЕ УДАЛЯЕТ (только отчёт).
cd /workspace/nox 2>/dev/null || exit 1
echo "==== DISK AUDIT $(date -u +%FT%TZ) ===="
echo "=== df (свободно) ==="; df -h /workspace | tail -2
echo
echo "=== крупнейшие папки в models/ (топ-25, ГБ) ==="
du -h -d2 models 2>/dev/null | sort -rh | head -25
echo
echo "=== крупные папки в /workspace/nox (топ-15) ==="
du -h -d1 /workspace/nox 2>/dev/null | sort -rh | head -15
echo
echo "=== БИТЫЕ/ЧАСТИЧНЫЕ/БЭКАПЫ (.part/.bak/.tmp/.incomplete) — кандидаты на удаление ==="
find /workspace/nox -maxdepth 7 \( -name '*.part' -o -name '*.bak' -o -name '*.bak_*' -o -name '*.tmp' -o -name '*.incomplete' -o -name '*.download' \) -printf '%10s  %p\n' 2>/dev/null | sort -rn | head -30
echo "--- суммарно в этих файлах: ---"
find /workspace/nox -maxdepth 7 \( -name '*.part' -o -name '*.bak' -o -name '*.bak_*' -o -name '*.tmp' -o -name '*.incomplete' -o -name '*.download' \) -printf '%s\n' 2>/dev/null | awk '{s+=$1} END{printf "%.2f GB\n", s/1073741824}'
echo
echo "=== кэш HuggingFace / root (часто крупный, безопасно чистить) ==="
du -sh ~/.cache/huggingface 2>/dev/null; du -sh /root/.cache 2>/dev/null; du -sh /tmp 2>/dev/null
echo
echo "=== что НЕЛЬЗЯ трогать: активные роли (топология) ==="
python3 -c "import json
t=json.load(open('state/nox_topology.json'))
b=t.get('body'); print('ТЕЛО:', (b.get('model') if isinstance(b,dict) else t.get('body_url')))
print('советники up:',[k for k,v in (t.get('advisors') or {}).items() if v.get('status')=='up'])" 2>/dev/null || echo "(нет топологии)"
echo
echo "=== student (обучающая, ~72 ГБ) — размер ==="
du -sh models/student 2>/dev/null || echo "(нет models/student)"
echo "AUDIT_DONE"
