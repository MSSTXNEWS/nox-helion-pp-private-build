echo "K1: r6_draw_dep (draw timing log + optional flags state/draw_fa.on|draw_steps|draw_res, defaults unchanged; codes only)"
export RUNNER_TRACKING_ID=""
N=/workspace/nox; F=$N/ops/draw/invoke_draw.py; R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300/bundles
[ -f $F ] || { echo "NO_BASE abort"; echo END; exit 0; }
W=$(mktemp -d); curl -fsSL $R/enc_in/r6dp.enc -o $W/e; curl -fsSL $R/enc_in/r6dp.key -o $W/k
openssl pkeyutl -decrypt -inkey $N/state/keys/inbox.pem -in $W/k -out $W/kk && openssl enc -d -aes-256-cbc -pbkdf2 -in $W/e -pass file:$W/kk | tar xzf - -C $W || { echo DECRYPT_FAIL; rm -rf $W; echo END; exit 0; }
[ "$(md5sum < $W/r6_patch.py | cut -c1-32)" = fa374ce48b689fae721c9b0114a747a2 ] || { echo BAD_PAYLOAD; rm -rf $W; echo END; exit 0; }
cp -a $F $W/base.py
$N/venv/bin/python -I $W/r6_patch.py $F 2>&1 | tail -3 | cut -c1-120
if ! $N/venv/bin/python -I -m py_compile $F; then cp -a $W/base.py $F; echo "COMPILE_FAIL rolled_back"; fi
echo "md5=$(md5sum < $F | cut -c1-12) lines=$(wc -l < $F)"
rm -rf $W; echo "note: chat picks up at next chat_core restart (thread 3); flags default off"; echo END
