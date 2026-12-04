#!/bin/bash
# slot160 — NOX Лист 4, первый срез: ПРОВЕРКА (staging, applied=false). Только чтение репо + запись JSON-квитанций в state/eval/.
# Не качает, не удаляет, не обучает, не рестартует службы, не меняет живой код (control_repo — клон ветки ops-activate).
# Реальный эффект на модели-теле НЕ меряется (fixture/unit): задержка, качество RU/ES, VRAM-peak = NOT_RUN.
cd /workspace/nox || exit 0
mkdir -p state/eval control_reports
C=control_repo
[ -f "$C/tools/nox_model_probe.py" ] || { echo "HOLD: нет $C/tools/nox_model_probe.py (git pull ops-activate в control_repo)"; exit 0; }
echo "=== slot160 $(date -u +%FT%TZ) head=$(git -C $C rev-parse --short HEAD 2>/dev/null) ==="
for f in $C/deploy/nox_v4/*.py $C/tools/nox_model_probe.py $C/deploy/nox_consolidate_remove.py $C/deploy/razum/selfwork.py $C/deploy/razum/smart_chat.py $C/deploy/studii/vibe_code.py; do
  python3 -m py_compile "$f" 2>&1 | tail -1 || true
done
timeout 900 python3 -I $C/tools/nox_model_probe.py --suite v4-all --output state/eval/v4-all.json
timeout 120 python3 -I $C/tools/nox_model_probe.py --suite v4-critical-path --profile state/model_profiles/k1_v4.json --output state/eval/c2-01.json
timeout 120 python3 -I $C/tools/nox_model_probe.py --suite v4-strata-manifest --profile state/model_profiles/k1_v4.json --output state/eval/c2-02.json
echo "--- receipts ---"; ls -l state/eval/v4-all.json state/eval/c2-01.json state/eval/c2-02.json 2>&1
echo "applied=false; обучение OFF; удаление моделей не выполнялось; скачивание не выполнялось"
