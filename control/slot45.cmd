# slot45: ЧИСТКА весов без роли (манифест sha256 -> удаление только DEL) + докачка по архитектуре (nox_sequence, слот 44-цепочка).
# deploy/nox_cleanup_detail.py: удаляет ТОЛЬКО веса, не относящиеся к model_map/конфигам, не открытые, не свежие, не CORE/обучение; лимит 25 ГБ. Тело :8104, каскад, обучение не трогаются.
# Тяжёлые (8), gated (2), body-mtp, gpt-oss-120b НЕ качаются без state/owner_consent.json (пишет только владелец). Отчёты: control_reports/cleanup_detail.txt, sequence.txt; манифест state/cleanup_detail_manifest.tsv.
cd /workspace/nox || exit 0
mkdir -p control_reports state logs
C=control_repo/deploy/nox_cleanup_detail.py; S=control_repo/deploy/nox_sequence.py
for f in "$C" "$S"; do [ -f "$f" ] || { echo "HOLD: нет $f (git pull ops-activate в control_repo)"; exit 0; }; python3 -m py_compile "$f" || { echo "HOLD: py_compile $f не прошёл"; exit 0; }; done
timeout 3000 python3 -I "$C" --apply > control_reports/cleanup_detail.run.log 2>&1
tail -25 control_reports/cleanup_detail.txt 2>/dev/null | cut -c1-260
if pgrep -f "[n]ox_sequence.py" >/dev/null; then echo "sequence уже жив pid=$(pgrep -f '[n]ox_sequence.py' | head -1) (код прочитается при следующем запуске)"
else nohup setsid python3 -I "$S" > control_reports/sequence.run.log 2>&1 < /dev/null & sleep 3; echo "sequence запущен (докачка на диск; тяжёлые/gated по согласию не качаются)"; fi
tail -6 control_reports/sequence.txt 2>/dev/null | cut -c1-260
