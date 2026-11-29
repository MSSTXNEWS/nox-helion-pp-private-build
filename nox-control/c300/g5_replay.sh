echo "K1: g5_replay"
N=/workspace/nox; R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300/bundles
T=$N/state/g5/mods_test; mkdir -p $T; W=$(mktemp -d)
curl -fsSL $R/enc_in/g5mods.enc -o $W/e; curl -fsSL $R/enc_in/g5mods.key -o $W/k
openssl pkeyutl -decrypt -inkey $N/state/keys/inbox.pem -in $W/k -out $W/kk && openssl enc -d -aes-256-cbc -pbkdf2 -in $W/e -pass file:$W/kk | tar xzf - -C $T || { echo DECRYPT_FAIL; echo END; exit 0; }
rm -rf $W; cd $T
cp $N/mods/foreign_mark.py $N/mods/persona_guard.py $N/mods/persona_exam.py $N/mods/inj_exam.py . 2>/dev/null
for k in exam_live exam_q30 exam_q31; do [ -f $N/state/s6/$k.keep ] && python3 -I g5_replay.py $N/state/s6/$k.keep; done
echo END
