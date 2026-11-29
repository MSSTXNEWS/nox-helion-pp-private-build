echo "K1: t1_dep2 (train speedup: CPU test, atomic install; numbers only)"; export RUNNER_TRACKING_ID=""
N=/workspace/nox; PY=$N/venv/bin/python; D=$N/ops/dpo; R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300/bundles
echo "state: trainer=$(pgrep -f 'train_dpo.py' | wc -l) gates=$(pgrep -f 'rel_gates.py|gates_only.py|ext_eval.py' | wc -l) h8104=$(curl -s -o /dev/null -w %{http_code} http://127.0.0.1:8104/health) vram_used_mib=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1) mem_avail_mb=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)"
W=$(mktemp -d); curl -fsSL $R/enc_in/t1b.enc -o $W/e; curl -fsSL $R/enc_in/t1b.key -o $W/k
openssl pkeyutl -decrypt -inkey $N/state/keys/inbox.pem -in $W/k -out $W/kk && openssl enc -d -aes-256-cbc -pbkdf2 -in $W/e -pass file:$W/kk | tar xzf - -C $W || { echo DECRYPT_FAIL; rm -rf $W; echo END; exit 0; }
$PY -I -m py_compile $W/train_dpo.py $W/dpo_fast.py $W/t1_test.py && echo "py_compile ok" || { echo PYFAIL; rm -rf $W; echo END; exit 0; }
cd $W && CUDA_VISIBLE_DEVICES= HF_HUB_OFFLINE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 TOKENIZERS_PARALLELISM=false timeout 900 nice -n 19 $PY -I -u t1_test.py > $W/t.out 2>&1; echo "test_rc=$?"
grep -E "^(T |est|A=|fast_loss|legacy_loss|eval |ALL_OK|SOME_FAIL|LEGACY|FAST)" $W/t.out | cut -c1-260; grep -E "Traceback|Error" $W/t.out | head -4 | cut -c1-220
[ "$(grep -c ALL_OK $W/t.out)" = 1 ] || { echo "TEST_NOT_OK -> not installed"; tail -5 $W/t.out | cut -c1-200; rm -rf $W; echo END; exit 0; }
pgrep -f "python -I train_dpo.py" >/dev/null && { echo "TRAINER_RUNNING -> not installed (retry)"; rm -rf $W; echo END; exit 0; }
ts=$(date +%s); mkdir -p $D/refcache
cp -a $D/train_dpo.py $D/train_dpo.py.bak_w3t1_$ts
cp $W/dpo_fast.py $D/dpo_fast.py.new && mv $D/dpo_fast.py.new $D/dpo_fast.py; cp $W/train_dpo.py $D/train_dpo.py.new && mv $D/train_dpo.py.new $D/train_dpo.py
cp $W/t1_test.py $D/t1_test.py
$PY -I -m py_compile $D/train_dpo.py $D/dpo_fast.py && echo "installed ts=$ts md5=$(md5sum < $D/train_dpo.py | cut -c1-8) $(md5sum < $D/dpo_fast.py | cut -c1-8)"
C=$D/char_cycle.sh; n=$(grep -c -- "--max-len 640" $C)
if [ "$n" = 1 ]; then cp -a $C $C.bak_w3t1_$ts; sed 's/--max-len 640/--max-len 448/' $C > $C.new && bash -n $C.new && chmod --reference=$C $C.new && mv -f $C.new $C && echo "cc max-len 640->448 ok" || { rm -f $C.new; echo "cc edit failed"; }; else echo "cc max-len pattern count=$n (skip)"; fi
touch $N/state/p3/t1_fast_unverified_gpu; echo "dry-run on GPU: pending (after circle)"
rm -rf $W; echo END
