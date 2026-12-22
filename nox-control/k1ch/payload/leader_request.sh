#!/bin/bash
ST=/workspace/nox/staging; mkdir -p $ST/requests
F=$ST/requests/LEADER_REQUEST_$(date +%Y%m%dT%H%M%S).md
cat > $F <<'EOF'
# Запрос владельца лидеру K1 (22.12.2026, 18:16 Мадрид): «включи все» — подключить к вебу рой, каскад, советников
Автор: канал nox_cl_lanes (Claude). Это ЗАПРОС, не исполнение: правки в зоне лидера канал сам не вносит.
1. Каскад в чате: включить foreground_cascade_v1.enabled (сейчас backend=fast, full_cascade_bound=false, core.ok=false). Учесть GPU: util 100%, VRAM 42.2/48 ГиБ.
2. Рой: swarm_247 PAUSED (reserves_ok=false, wave_done 9343/ok 9243/fail 100); ch100: 100 каналов активны, 0.0 задач/мин. Решить по резервам VRAM>=3 ГиБ / RAM>=10 ГиБ / SSD>=22 ГиБ (канон XXXIV.1) и возобновить.
3. Шина: в state/bus лежит пустой файл OFF с 10.12 — решение лидера (канал его не трогает).
4. Советники/подсказки для панели: источника нет; панель показывает «Нет данных». Нужен endpoint подсказок или подтверждение, что его нет.
5. Панель: /panel/panel.html (v1.4+). Замена главной страницы index.html — нужно «да» владельца (не получено) и лидер.
EOF
echo wrote $F; ls -t $ST/requests | head -3
