# A5 (ЖДЁТ СОЗДАТЕЛЯ): РЕАЛЬНЫЙ запуск integrate_features_P0 в /workspace/nox (вне staging). Только после просмотра staging-результата ночи.
cd /workspace/nox || exit 0
[ -f state/overnight/done/s4.ok ] || { echo "HOLD: ночной staging-прогон S4 не завершён успешно (state/overnight/done/s4.ok) — сначала просмотреть control_reports/overnight.txt"; exit 0; }
F=$(ls control_repo/deploy/integrate_features_P0.sh control_repo/deploy/*/integrate_features_P0.sh 2>/dev/null | head -1); [ -n "$F" ] || { echo "HOLD: скрипта нет"; exit 0; }
# Интерфейс сверен: скрипт теперь staging по умолчанию; apply только при NOX_APPLY=1 И NOX_STAGING=0 (оба заданы ниже); `bash integrate_features_P0.sh --check` печатает MODE/WRITE_ROOT.
mkdir -p state/overnight; cp -p state/nox_env.json state/nox_env.json.bak.$(date +%s) 2>/dev/null
NOX_STAGING=0 NOX_APPLY=1 NOX_ROOT=/workspace/nox timeout 1800 bash "$F" 2>&1 | tail -30
