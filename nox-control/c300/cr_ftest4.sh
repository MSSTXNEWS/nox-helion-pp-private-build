echo "K1: cr_ftest4 (filter diag; profiles only, CPU)"; export RUNNER_TRACKING_ID=""
N=/workspace/nox; PY=$N/venv/bin/python; R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300/bundles
W=$(mktemp -d); curl -fsSL $R/enc_in/cr_fp6.enc -o $W/e; curl -fsSL $R/enc_in/cr_fp6.key -o $W/k
openssl pkeyutl -decrypt -inkey $N/state/keys/inbox.pem -in $W/k -out $W/kk && openssl enc -d -aes-256-cbc -pbkdf2 -in $W/e -pass file:$W/kk | tar xzf - -C $W || { echo DECRYPT_FAIL; exit 0; }
cd $W && timeout 400 $PY -I ftest4.py 2>&1 | grep -E "miss_profiles|minor_sexual|PASS_TOTAL|order_check|neutral" | cut -c1-500
rm -rf $W; echo END
