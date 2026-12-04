#!/bin/bash
# МЕГА-ПРИМЕНЕНИЕ NOX: веб-адаптер + мозг (совет через рабочий шлюз :8793, скорость, персист) +
# загрузка новых MX-моделей 01-04 в фоне + тест совета. Идемпотентно. Лог: logs/mega_apply.txt
cd /workspace/nox/control_repo 2>/dev/null || cd /workspace/nox || exit 1
OUT=/workspace/nox/logs/mega_apply.txt; exec >"$OUT" 2>&1
echo "=== МЕГА-ПРИМЕНЕНИЕ $(date -u +%FT%TZ) ==="

echo
echo "-- 1) веб-адаптер :8080 (фикс глубины + CORS, проксирует в мозг) --"
bash deploy/serve_web_8080.sh 2>&1 | tail -5

echo
echo "-- 2) мозг: совет через шлюз :8793 (локальные llm7) + скорость + персист --"
bash deploy/activate_seniors.sh 2>&1 | tail -20

echo
echo "-- 3) новые модели 01-04 (память+зрение+самооценка) — загрузка в фоне --"
if [ -f deploy/download_mx_models.sh ]; then
  setsid env MX_ONLY=01,02,03,04 nohup bash deploy/download_mx_models.sh >/dev/null 2>&1 < /dev/null &
  echo "   загрузка запущена -> logs/download_mx.txt (проверить: tail -30 logs/download_mx.txt)"
else
  echo "   download_mx_models.sh не найден — пропуск"
fi

echo
echo "=== ГОТОВО $(date -u +%FT%TZ) ==="
echo "Дальше: обновить Резонанс (Ctrl+Shift+R). «Глубоко»/«Совет» -> совет локальных моделей через шлюз."
