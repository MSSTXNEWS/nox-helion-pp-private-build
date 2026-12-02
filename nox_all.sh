#!/usr/bin/env bash
# МАСТЕР NOX: всё одним заходом.
# 1) веб-виджеты богаче в ТВОЮ сборку  2) апгрейды память/знания/критик  3) свод Совета (тест супер-ответа)
set -u
B=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/ops-activate
N=/workspace/nox; mkdir -p "$N/ops"

echo "################## 1/3 · ВЕБ: богаче/живее виджеты в твою сборку ##################"
curl -fsSL "$B/nox_web_widgets.sh" -o "$N/ops/nox_web_widgets.sh" && bash "$N/ops/nox_web_widgets.sh" || echo "(веб-патч: см. сообщение выше)"

echo "################## 2/3 · АПГРЕЙДЫ: память / знания / критик ##################"
curl -fsSL "$B/nox_upgrades_setup.sh" -o "$N/ops/nox_upgrades_setup.sh" && bash "$N/ops/nox_upgrades_setup.sh" || echo "(апгрейды: часть пропущена — не критично)"

echo "################## 3/3 · СВОД СОВЕТА: первый супер-ответ (CPU, временно) ##################"
curl -fsSL "$B/nox_council.py" -o "$N/ops/nox_council.py"
curl -fsSL "$B/nox_megastart.sh" -o "$N/ops/nox_megastart.sh" && bash "$N/ops/nox_megastart.sh" || echo "(свод: см. вывод выше)"

echo "################## ВСЁ СДЕЛАНО ##################"
echo "Веб — пересобери в своей сборке: cd $N/web/v2/app && (npm run build || ./deploy.sh)"
echo "Пришли этот вывод Claude — по нему довожу связку в живой чат."
