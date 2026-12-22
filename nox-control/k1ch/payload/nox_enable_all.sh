#!/bin/bash
# NOX: «включить всё, что в моей зоне» (только staging и свои службы). Идемпотентно. Чужие процессы и флаги лидера не трогает.
ROOT=/workspace/nox; ST=$ROOT/staging; D=$ST/selfloop; V=$ST/venv_ant; P=$(dirname "$0")
mkdir -p $D $ST/inbox $ST/needs $ST/bus; cd $D || exit 1
up(){ ps -eo args | grep -v grep | grep -qE "$1"; }
run(){ ( cd $D && exec nohup nice -n 19 "$@" >> $D/$LOG 2>&1 < /dev/null ) > /dev/null 2>&1 < /dev/null & }
[ -f nox_sysbus.py ] && ! up "nox_sysbus.py" && { LOG=sysbus.log; run /usr/bin/python3 $D/nox_sysbus.py; }
[ -f nox_tuner.py ] && ! up "nox_tuner.py --loop" && { LOG=tuner.log; run /usr/bin/python3 nox_tuner.py --loop; }
if [ -x ./selfloop_takeover.sh ] && ! up "selfloop_takeover.sh"; then LOG=takeover.out; run ./selfloop_takeover.sh; fi
# адаптер markitdown: файлы из staging/inbox -> needs/*.md (готовый конвертер, свой только тонкий цикл)
cat > inbox_md.sh <<'EOS'
#!/bin/bash
ST=/workspace/nox/staging
while true; do
  for f in $ST/inbox/*; do
    [ -f "$f" ] || continue
    n=$(basename "$f"); out=$ST/needs/NEED-inbox-${n%.*}.md
    $ST/venv_ant/bin/markitdown "$f" > "$out.tmp" 2>/dev/null && [ -s "$out.tmp" ] && mv "$out.tmp" "$out" && mkdir -p $ST/inbox/done && mv "$f" $ST/inbox/done/
    [ -f "$out.tmp" ] && mv "$out.tmp" $ST/inbox/failed_$n.log
  done
  sleep 120
done
EOS
chmod +x inbox_md.sh
[ -x $V/bin/markitdown ] && ! up "inbox_md.sh" && { LOG=inbox_md.log; run ./inbox_md.sh; }
# скрипт повторного запуска после перезагрузки K1 (запускает только это же)
cp "$0" $D/nox_start_all.sh 2>/dev/null; cp $P/selfloop.py $P/selfloop_bus.py $D/ 2>/dev/null
sleep 4
echo "== службы"; for n in nox_sysbus.py nox_tuner.py selfloop_takeover.sh "selfloop.py --loop" "fetch_integrate.py --loop" inbox_md.sh; do up "$n" && echo "ON   $n" || echo "OFF  $n"; done
echo "== готовые компоненты (import)"
for m in anthropic mcp claude_agent_sdk gepa markitdown openevolve browser_use letta; do
  $V/bin/python -c "import $m" >/dev/null 2>&1 && echo "OK   $m" || echo "FAIL $m"; done
echo "== инструменты"; ls $V/bin 2>/dev/null | grep -E "markitdown|mcp|openevolve|gepa" | head
echo "== веб"; for u in panel/panel.html panel/cards.js panel/live/sysbus.json; do echo "$u $(curl -s -o /dev/null -w %{http_code} http://127.0.0.1:8091/$u)"; done
python3 - <<'EP'
import json,time,sys
sys.path.insert(0,'/workspace/nox/staging/selfloop')
import selfloop as s, selfloop_bus as b
c=s.Cfg(); print("bus:",b.cycle_hook(c))
EP
