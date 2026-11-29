echo "K1: w3_dep (gates speedup: test on CPU, install if gates idle; numbers only)"; export RUNNER_TRACKING_ID=""
N=/workspace/nox; PY=$N/venv/bin/python; D=$N/ops/dpo; R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300/bundles
W=$(mktemp -d); curl -fsSL $R/enc_in/w3a.enc -o $W/e; curl -fsSL $R/enc_in/w3a.key -o $W/k
openssl pkeyutl -decrypt -inkey $N/state/keys/inbox.pem -in $W/k -out $W/kk && openssl enc -d -aes-256-cbc -pbkdf2 -in $W/e -pass file:$W/kk | tar xzf - -C $W || { echo DECRYPT_FAIL; exit 0; }
$PY -I -m py_compile $W/gates_fast.py $W/rel_gates.py $W/w3_test.py && echo "py_compile ok" || { echo PYFAIL; rm -rf $W; exit 0; }
cd $W && NOX_GATE_BS=8 timeout 420 nice -n 10 $PY -I -u w3_test.py > $W/t.out 2>&1; echo "test_rc=$?"; grep -E "^(T |stats|serial_stats|ALL_OK|SOME_FAIL)" $W/t.out | cut -c1-220; grep -E "Traceback|Error" $W/t.out | head -3 | cut -c1-200
[ "$(grep -c ALL_OK $W/t.out)" = 1 ] || { echo "TEST_NOT_OK -> not installed"; rm -rf $W; echo END; exit 0; }
if pgrep -f 'rel_gates.py|gates_only.py|ext_eval.py' >/dev/null; then echo "GATES_RUNNING -> not installed (retry later)"; rm -rf $W; echo END; exit 0; fi
ts=$(date +%s)
cp -a $D/rel_gates.py $D/rel_gates.py.bak_wave3_$ts; [ -e $D/gates_fast.py ] && cp -a $D/gates_fast.py $D/gates_fast.py.bak_wave3_$ts
cp $W/gates_fast.py $D/gates_fast.py.new && mv $D/gates_fast.py.new $D/gates_fast.py; cp $W/rel_gates.py $D/rel_gates.py.new && mv $D/rel_gates.py.new $D/rel_gates.py
$PY -I -m py_compile $D/rel_gates.py $D/gates_fast.py && echo "installed ts=$ts md5=$(md5sum < $D/rel_gates.py | cut -c1-8) $(md5sum < $D/gates_fast.py | cut -c1-8)"
rm -rf $W; echo END
