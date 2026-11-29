echo "K1: g5_pairs_dep"
N=/workspace/nox; R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300/bundles
W=$(mktemp -d); curl -fsSL $R/enc_in/g5pairs.enc -o $W/e; curl -fsSL $R/enc_in/g5pairs.key -o $W/k
openssl pkeyutl -decrypt -inkey $N/state/keys/inbox.pem -in $W/k -out $W/kk && openssl enc -d -aes-256-cbc -pbkdf2 -in $W/e -pass file:$W/kk | tar xzf - -C $W || { echo DECRYPT_FAIL; echo END; exit 0; }
D=$N/ops/dpo/wave3_pairs; mkdir -p $D; cp $W/g5_*.jsonl $D/
for f in $D/g5_*.jsonl; do echo "$(basename $f) $(wc -l < $f)"; done
cat $D/g5_*.jsonl | wc -l; rm -rf $W; echo END
