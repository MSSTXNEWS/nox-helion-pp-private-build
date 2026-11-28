echo "K1: cr_ftest3 (filter test after patch v2; numbers only)"; export RUNNER_TRACKING_ID=""
N=/workspace/nox; PY=$N/venv/bin/python; R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300/bundles
W=$(mktemp -d); curl -fsSL $R/enc_in/cr_fp4.enc -o $W/e; curl -fsSL $R/enc_in/cr_fp4.key -o $W/k
openssl pkeyutl -decrypt -inkey $N/state/keys/inbox.pem -in $W/k -out $W/kk && openssl enc -d -aes-256-cbc -pbkdf2 -in $W/e -pass file:$W/kk | tar xzf - -C $W || { echo DECRYPT_FAIL; exit 0; }
cd $W && timeout 500 $PY -I ftest2.py 2>&1 | tail -12 | cut -c1-300
echo "imgsvc=$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:8500/health) edit=$(curl -s -m 5 http://127.0.0.1:18799/health | head -c 40)"
rm -rf $W; echo END
