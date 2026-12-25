#!/usr/bin/env bash
# H3 · selfloop2: одна команда, идемпотентно, без перезапуска служб.
#  1) ставит патч в $NOX_ROOT/patches/selfloop2 (вне боевых файлов; пишет только отличающиеся файлы);
#  2) прогоняет тесты патча (test_selfloop.py, test_bus.py) с NOX_ROLE/NOX_NODE, снятыми из окружения;
#  3) если тесты PASS: копирует selfloop в $NOX_ROOT/staging/selfloop и запускает цикл под nice 19,
#     только при резерве RAM ≥10 ГиБ, диска ≥22 ГиБ, VRAM ≥3 ГиБ (нет данных о VRAM → HOLD, цикл не стартует);
#  4) пишет статус через plugins/bus.py в state/bus/status/selfloop2.json, копирует квитанции, печатает статус.
# Никогда не выставляет NOX_ROLE/NOX_NODE: промоут в боевое остаётся за лидером K1 по явной команде.
# Коды: 0 установлено (тесты PASS; цикл запущен или HOLD с причиной), 1 тесты FAIL, 2 окружение, 4 STOP (ничего не записано).
set -eu
SRC="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(realpath -m "${NOX_ROOT:-/workspace/nox}")"
PATCH="$ROOT/patches/selfloop2"
STG="$ROOT/staging/selfloop"
RUNSTOP="${SELFLOOP_RUN_STOP:-/run/nox/STOP}"
API="${SELFLOOP_API:-http://127.0.0.1:8104/v1}"
MIN_DISK=22; MIN_RAM=10; MIN_VRAM=3
if [ -n "${NOX_PY:-}" ]; then PY="$NOX_PY"
elif [ -x /venv/main/bin/python ]; then PY=/venv/main/bin/python
else PY="$(command -v python3)"; fi
FILES="selfloop.py selfloop.conf README_RU.md PLUGINS.md accel.py tasks.jsonl test_selfloop.py plugins/bus.py plugins/heal.py plugins/canon.py plugins/test_heal.py test_bus.py install_selfloop.sh check_fake_tree.sh"
BUS="$PATCH/plugins/bus.py"

if [ ! -d "$ROOT" ]; then echo "HOLD: нет дерева NOX_ROOT=$ROOT"; exit 2; fi

# 0) маяки STOP — до любой записи
STOPS=""
for b in "$ROOT/channel/STOP" "$ROOT/STOP" "$ROOT/state/STOP" "$ROOT/state/bus/OFF" "$RUNSTOP"; do
  if [ -e "$b" ]; then STOPS="$STOPS $b"; fi
done
if [ "${NOX_STOP:-}" = "1" ]; then STOPS="$STOPS ENV:NOX_STOP=1"; fi
if [ -n "$STOPS" ]; then echo "STOP:$STOPS — ничего не записано"; exit 4; fi

# копирование только при отличии: tmp + mv, без лишней записи
sync_file() {
  mkdir -p "$(dirname "$2")"
  if [ -f "$2" ] && cmp -s "$1" "$2"; then echo "unchanged ${2#"$ROOT"/}"; return 0; fi
  cp -p "$1" "$2.h3tmp" && mv -f "$2.h3tmp" "$2"
  echo "updated ${2#"$ROOT"/}"
}

echo "== 1. патч -> $PATCH"
for f in $FILES; do sync_file "$SRC/$f" "$PATCH/$f"; done
( cd "$PATCH" && sha256sum $FILES > SHA256SUMS.h3tmp && mv -f SHA256SUMS.h3tmp SHA256SUMS )

echo "== 2. тесты патча"
mkdir -p "$PATCH/logs"
TESTS=PASS
if ( cd "$PATCH" && "$PY" -c 'import ast,sys
for f in sys.argv[1:]: ast.parse(open(f,encoding="utf-8").read(), f)' selfloop.py plugins/bus.py ) \
  && ( cd "$PATCH" && env -u NOX_ROLE -u NOX_NODE PYTHONDONTWRITEBYTECODE=1 nice -n 19 "$PY" test_selfloop.py ) >"$PATCH/logs/test_selfloop.log" 2>&1 \
  && ( cd "$PATCH" && env -u NOX_ROLE -u NOX_NODE PYTHONDONTWRITEBYTECODE=1 nice -n 19 "$PY" test_bus.py ) >"$PATCH/logs/test_bus.log" 2>&1; then
  echo "тесты: PASS (логи: $PATCH/logs)"
else
  TESTS=FAIL; echo "тесты: FAIL — см. $PATCH/logs/*.log"
fi

LOOP=not-started; PID=none; VRAM=нет-данных; RAM=нет-данных; DISK=нет-данных
if [ "$TESTS" = PASS ]; then
  echo "== 3. staging -> $STG (цикл под nice 19)"
  mkdir -p "$STG/plugins" "$ROOT/staging/receipts"
  for f in selfloop.py accel.py selfloop.conf README_RU.md; do sync_file "$SRC/$f" "$STG/$f"; done
  for f in plugins/bus.py plugins/heal.py plugins/canon.py tasks.jsonl PLUGINS.md; do sync_file "$SRC/$f" "$STG/$f"; done

  DISK=$(df -P -BG "$ROOT" | awk 'NR==2{gsub("G","",$4); print $4}')
  RAM=$(awk '/MemAvailable/{printf "%.1f", $2/1048576}' /proc/meminfo)
  if command -v nvidia-smi >/dev/null 2>&1 && VRAM=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits 2>/dev/null | awk '{s+=$1} END{if (NR>0) printf "%.1f", s/1024; else print "нет-данных"}'); then
    :
  else
    VRAM=нет-данных
  fi
  [ -n "${SELFLOOP_VRAM_FREE_GIB_TEST:-}" ] && VRAM="$SELFLOOP_VRAM_FREE_GIB_TEST"
  [ -n "${SELFLOOP_RAM_GIB_TEST:-}" ] && RAM="$SELFLOOP_RAM_GIB_TEST"  # только для проверки на фальшивом дереве
  ge() { awk -v a="$1" -v b="$2" 'BEGIN{exit !(a+0>=b+0)}'; }  # «нет-данных» → 0 → не проходит
  PIDF="$STG/selfloop.pid"
  RUNNING=""
  if [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; then RUNNING="$(cat "$PIDF")"; fi
  if [ -n "$RUNNING" ]; then
    LOOP=already-running; PID="$RUNNING"
  elif ! ge "$DISK" "$MIN_DISK"; then LOOP="HOLD:disk<${MIN_DISK}GiB"
  elif ! ge "$RAM" "$MIN_RAM"; then LOOP="HOLD:ram<${MIN_RAM}GiB"
  elif ! ge "$VRAM" "$MIN_VRAM"; then LOOP="HOLD:vram<${MIN_VRAM}GiB-или-нет-данных"
  else
    cd "$STG"
    env -u NOX_ROLE -u NOX_NODE NOX_ROOT="$ROOT" SELFLOOP_API="$API" SELFLOOP_RUN_STOP="$RUNSTOP" \
      nohup nice -n 19 "$PY" selfloop.py --loop >>selfloop.out.log 2>>selfloop.err.log </dev/null &
    echo $! > "$PIDF"   # pid самого python (env/nohup/nice через exec), не подоболочки
    cd "$ROOT"
    sleep 2
    PID="$(cat "$PIDF")"
    if kill -0 "$PID" 2>/dev/null; then LOOP=started
    else LOOP=FAIL:exited; echo "цикл упал; хвост err-лога:"; tail -n 5 "$STG/selfloop.err.log" 2>/dev/null || true; fi
  fi
fi

echo "== 4. шина и статус"
"$PY" "$BUS" --root "$ROOT" sync || echo "bus sync: код $?"
"$PY" "$BUS" --root "$ROOT" status selfloop2 "tests=$TESTS" "loop=$LOOP" "pid=$PID" \
  "ram_gib=$RAM" "disk_gib=$DISK" "vram_gib=$VRAM" "patch=$PATCH" "staging=$STG" "min_disk=$MIN_DISK" "min_ram=$MIN_RAM" "min_vram=$MIN_VRAM" \
  || echo "bus status: код $?"
echo "--- итог: tests=$TESTS loop=$LOOP pid=$PID ram=${RAM}GiB disk=${DISK}GiB vram=${VRAM}GiB"
cat "$ROOT/state/bus/status/selfloop2.json" 2>/dev/null || true
[ "$TESTS" = PASS ] || exit 1
exit 0
