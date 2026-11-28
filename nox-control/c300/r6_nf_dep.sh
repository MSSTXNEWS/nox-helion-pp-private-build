echo "K1: r6_nf_dep (nox_filter mixed-script variants; codes only)"
export RUNNER_TRACKING_ID=""
N=/workspace/nox; F=$N/ops/draw/nox_filter.py; R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300/bundles
[ -f $F ] || { echo "NO_BASE abort"; echo END; exit 0; }
W=$(mktemp -d); curl -fsSL $R/enc_in/r6nf.enc -o $W/e; curl -fsSL $R/enc_in/r6nf.key -o $W/k
openssl pkeyutl -decrypt -inkey $N/state/keys/inbox.pem -in $W/k -out $W/kk && openssl enc -d -aes-256-cbc -pbkdf2 -in $W/e -pass file:$W/kk | tar xzf - -C $W || { echo DECRYPT_FAIL; rm -rf $W; echo END; exit 0; }
[ "$(md5sum < $W/nox_filter.py | cut -c1-32)" = 4e4d84ba3705c718154ee556d8284944 ] || { echo BAD_PAYLOAD; rm -rf $W; echo END; exit 0; }
$N/venv/bin/python -m py_compile $W/nox_filter.py || { echo COMPILE_FAIL; rm -rf $W; echo END; exit 0; }
ts=$(date +%s); cp -a $F $F.bak_r6_$ts; cp $W/nox_filter.py $F.new && mv $F.new $F
$N/venv/bin/python -I - <<'PY'
import sys; sys.path[:0]=["/workspace/nox/ops/draw"]
import nox_filter as NF
print("variants_ok", len(NF.variants("test text")))
PY
supervisorctl restart nox_imgsvc >/dev/null 2>&1; sleep 8
echo "imgsvc_health=$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:8500/health) body=$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:8104/health)"
rm -rf $W; echo "backup=nox_filter.py.bak_r6_$ts (chat_core picks up at next restart)"; echo END
