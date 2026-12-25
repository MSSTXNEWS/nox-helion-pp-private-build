#!/usr/bin/env bash
# H3 · проверка установщика на фальшивом дереве NOX_ROOT во временной папке. Боевой /workspace/nox не трогает.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
T="$(mktemp -d /tmp/h3_fake.XXXXXX)"
SNAPDIR="$(mktemp -d /tmp/h3_snap.XXXXXX)"   # снимки вне фальшивого дерева
export NOX_ROOT="$T"                          # ВСЁ ниже работает только с фальшивым деревом
if [ "$NOX_ROOT" = /workspace/nox ] || [ -z "$NOX_ROOT" ]; then echo "отказ: NOX_ROOT не фальшивый"; exit 9; fi
FAILS=0
ok()   { echo "ok   - $1"; }
bad()  { echo "FAIL - $1"; FAILS=$((FAILS+1)); }
PYBIN="$(command -v python3)"
export SELFLOOP_RUN_STOP="$T/run_STOP" SELFLOOP_API="http://127.0.0.1:9/v1" NOX_PY="$PYBIN"
cleanup() {
  # гасим только циклы, чей cwd лежит внутри этого фальшивого дерева
  for p in $(pgrep -f "selfloop.py --loop" 2>/dev/null); do
    case "$(readlink /proc/$p/cwd 2>/dev/null)" in "$T"*) kill "$p" 2>/dev/null ;; esac
  done
  rm -rf "$T" "$SNAPDIR"
}
trap cleanup EXIT

mkdir -p "$T"/{channel,state,staging,core,services/nox_core,organs/channels,deploy/supervisor,secrets,bonds,config/soul,weights,models,bin,ops/generated,web}
echo "x=1" > "$T/core/a.py"; echo "y=1" > "$T/services/nox_core/b.py"
echo "soul: 1" > "$T/config/soul/core.yaml"; echo "w" > "$T/weights/w.bin"; echo "m" > "$T/models/m.txt"
echo "supervisor-conf" > "$T/deploy/supervisor/x.conf"; echo "s" > "$T/secrets/k"
echo "chan" > "$T/channel/state.json"

# снимок всего, кроме мест, куда патч имеет право писать
live_snap() {
  (cd "$T" && find . \( -path ./patches -o -path ./staging -o -path ./state/bus \) -prune -o -type f -print0 \
     | sort -z | xargs -0 sha256sum)
}
patch_snap() { (cd "$T/patches/selfloop2" 2>/dev/null && find . -type f -not -path "./logs/*" -print0 | sort -z | xargs -0 sha256sum); }  # логи тестов меняются каждый прогон
live_snap > "$SNAPDIR/before"

echo "== run1: без VRAM и RAM-резерва (нет GPU на фальшивом хосте) → цикл должен ждать (HOLD)"
env -u SELFLOOP_VRAM_FREE_GIB_TEST -u SELFLOOP_RAM_GIB_TEST bash "$HERE/install_selfloop.sh" > "$SNAPDIR/run1.log" 2>&1; rc1=$?
[ "$rc1" = 0 ] && ok "run1 код 0" || bad "run1 код $rc1 (лог: $T/run1.log)"
grep -q "tests=PASS\|тесты: PASS" "$SNAPDIR/run1.log" && ok "тесты патча PASS" || bad "тесты не PASS"
[ -f "$T/patches/selfloop2/selfloop.py" ] && ok "патч в patches/selfloop2" || bad "нет патча"
grep -q "loop=HOLD" "$SNAPDIR/run1.log" && ok "нет данных о резерве → HOLD, цикл не стартует" || bad "ожидался HOLD"
[ ! -f "$T/staging/selfloop/selfloop.pid" ] && ok "pid-файла нет (цикл не запущен)" || bad "pid появился без VRAM"

echo "== run2: с резервом VRAM 8 ГиБ → цикл стартует в staging под nice 19"
SELFLOOP_RAM_GIB_TEST=12 SELFLOOP_VRAM_FREE_GIB_TEST=8 bash "$HERE/install_selfloop.sh" > "$SNAPDIR/run2.log" 2>&1; rc2=$?
[ "$rc2" = 0 ] && ok "run2 код 0" || bad "run2 код $rc2"
PID2="$(cat "$T/staging/selfloop/selfloop.pid" 2>/dev/null)"
kill -0 "$PID2" 2>/dev/null && ok "цикл жив, pid $PID2" || bad "цикл не жив"
grep -q "loop=started" "$SNAPDIR/run2.log" && ok "статус loop=started" || bad "нет loop=started"
ni=$(ps -o ni= -p "$PID2" 2>/dev/null | tr -d ' ')
[ "$ni" = 19 ] && ok "nice=19 у цикла" || bad "nice у цикла: '$ni'"
pe=$(tr '\0' '\n' < /proc/"$PID2"/environ 2>/dev/null | grep -c '^NOX_ROLE=' )
[ "$pe" = 0 ] && ok "NOX_ROLE не выставлен (промоут в боевое закрыт)" || bad "NOX_ROLE выставлен в цикле"
[ -f "$T/state/bus/status/selfloop2.json" ] && ok "статус в state/bus/status" || bad "нет статуса"
"$PYBIN" -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["tests"]=="PASS" and d["loop"]=="started"' "$T/state/bus/status/selfloop2.json" \
  && ok "статус JSON корректен" || bad "статус JSON некорректен"

echo "== run3: повтор (идемпотентность): без изменений файлов, цикл не дублируется"
patch_before="$(patch_snap)"
SELFLOOP_RAM_GIB_TEST=12 SELFLOOP_VRAM_FREE_GIB_TEST=8 bash "$HERE/install_selfloop.sh" > "$SNAPDIR/run3.log" 2>&1; rc3=$?
[ "$rc3" = 0 ] && ok "run3 код 0" || bad "run3 код $rc3"
[ "$(patch_snap)" = "$patch_before" ] && ok "файлы патча не изменились" || bad "файлы патча изменились"
grep -q "already-running" "$SNAPDIR/run3.log" && ok "цикл уже запущен, второй не стартован" || bad "нет already-running"
[ "$(cat "$T/staging/selfloop/selfloop.pid")" = "$PID2" ] && ok "pid тот же" || bad "pid сменился"
grep -q "^unchanged" "$SNAPDIR/run3.log" && ok "копии помечены unchanged" || bad "нет unchanged"

echo "== run4: STOP-маяк → код 4, ничего не записано"
mkdir -p "$T/state/bus"; : > "$T/state/bus/OFF"
patch_before="$(patch_snap)"; st_before="$(cat "$T/state/bus/status/selfloop2.json")"
bash "$HERE/install_selfloop.sh" > "$SNAPDIR/run4.log" 2>&1; rc4=$?
[ "$rc4" = 4 ] && ok "код 4 при STOP" || bad "код $rc4 при STOP"
[ "$(patch_snap)" = "$patch_before" ] && ok "патч не тронут при STOP" || bad "патч тронут при STOP"
[ "$(cat "$T/state/bus/status/selfloop2.json")" = "$st_before" ] && ok "статус не тронут при STOP" || bad "статус тронут при STOP"
rm -f "$T/state/bus/OFF"

echo "== run5: тесты FAIL → код 1, цикл не стартует"
mkdir -p "$SNAPDIR/bad" && cp "$HERE"/*.py "$HERE"/*.sh "$HERE"/*.conf "$HERE"/*.md "$SNAPDIR/bad/" && cp -r "$HERE/plugins" "$SNAPDIR/bad/"
{ echo 'import sys; sys.exit(1)'; cat "$SNAPDIR/bad/test_bus.py"; } > "$SNAPDIR/bad/t.tmp" && mv "$SNAPDIR/bad/t.tmp" "$SNAPDIR/bad/test_bus.py"
rm -rf "$T/staging/selfloop"
bash "$SNAPDIR/bad/install_selfloop.sh" > "$SNAPDIR/run5.log" 2>&1; rc5=$?
[ "$rc5" = 1 ] && ok "код 1 при FAIL тестов" || bad "код $rc5 при FAIL"
[ ! -f "$T/staging/selfloop/selfloop.pid" ] && ok "цикл не стартовал при FAIL" || bad "цикл стартовал при FAIL"
grep -q '"tests": "FAIL"' "$T/state/bus/status/selfloop2.json" && ok "статус tests=FAIL записан" || bad "статус FAIL не записан"
rm -rf "$T/patches/selfloop2"  # восстановим чистый патч для run6
bash "$HERE/install_selfloop.sh" > "$SNAPDIR/run6.log" 2>&1 && ok "восстановление после FAIL: код 0" || bad "восстановление не удалось"

echo "== боевые файлы (вне patches/staging/state/bus) не изменились"
live_snap > "$SNAPDIR/after"
cmp -s "$SNAPDIR/before" "$SNAPDIR/after" && ok "live-дерево без изменений" || { bad "live-дерево изменено:"; diff "$SNAPDIR/before" "$SNAPDIR/after" | head -10; }

echo "== итог: провалов $FAILS"
[ "$FAILS" = 0 ]
