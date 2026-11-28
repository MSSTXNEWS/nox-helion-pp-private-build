echo "K1: cr_gtest (GPU short: 1 draw + VLM + 1 inpaint; numbers only)"; export RUNNER_TRACKING_ID=""
N=/workspace/nox; PY=$N/venv/bin/python; R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300/bundles
W=$(mktemp -d); curl -fsSL $R/enc_in/cr_fp4.enc -o $W/e; curl -fsSL $R/enc_in/cr_fp4.key -o $W/k
openssl pkeyutl -decrypt -inkey $N/state/keys/inbox.pem -in $W/k -out $W/kk && openssl enc -d -aes-256-cbc -pbkdf2 -in $W/e -pass file:$W/kk | tar xzf - -C $W || { echo DECRYPT_FAIL; exit 0; }
echo "pre: vram_pct=$(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits | awk -F', ' '{print int($1*100/$2)}') trainer=$(pgrep -fc 'train_dpo|rel_gates') chat=$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:8104/health) chat_hold_age=$(( $(date +%s) - $(stat -c %Y $N/state/orch/chat_hold 2>/dev/null || echo 0) ))"
cd $W && timeout 600 $PY -I k1test.py 2>&1 | tail -10 | cut -c1-260
echo "post: vram_pct=$(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits | awk -F', ' '{print int($1*100/$2)}') chat=$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:8104/health)"
rm -rf $W; echo END
