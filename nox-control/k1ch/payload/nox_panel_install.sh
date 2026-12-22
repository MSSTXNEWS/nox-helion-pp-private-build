#!/bin/bash
# Размещение панели v1.2 в НОВУЮ папку web/site/panel + запуск замера системы/шины. Существующие страницы не трогает.
ROOT=${NOX_ROOT:-/workspace/nox}; P=$(dirname "$(readlink -f "$0")"); ST=$ROOT/staging
[ -e $ROOT/state/STOP ] || [ -e $ST/STOP ] && { echo "HOLD: STOP"; exit 3; }
mkdir -p $ST/panel_src $ST/selfloop && rm -rf $ST/panel_src/panel && tar xzf $P/panel_v12.tgz -C $ST/panel_src || { echo FAIL_untar; exit 1; }
cp $P/deploy_panel.sh $ST/panel_src/ && chmod +x $ST/panel_src/deploy_panel.sh
PANEL_SRC=$ST/panel_src/panel NOX_ROOT=$ROOT bash $ST/panel_src/deploy_panel.sh 2>&1 | tail -15
cp $P/nox_sysbus.py $ST/selfloop/nox_sysbus.py
mkdir -p $ROOT/web/site/panel/live
if ! pgrep -f nox_sysbus.py >/dev/null; then
 ( cd $ST/selfloop && NOX_ROOT=$ROOT exec nohup nice -n 19 python3 nox_sysbus.py > sysbus.log 2>&1 < /dev/null ) > /dev/null 2>&1 < /dev/null &
fi
sleep 12
echo "--- sysbus.json:"; head -c 600 $ROOT/web/site/panel/live/sysbus.json 2>&1; echo
echo "--- http:"; for u in panel/panel.html panel/live/sysbus.json panel/sysbus.js; do curl -s -o /dev/null -w "$u %{http_code}\n" http://127.0.0.1:8091/web/$u; done
