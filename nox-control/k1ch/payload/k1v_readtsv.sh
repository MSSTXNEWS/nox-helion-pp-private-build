# usage: k1v_readtsv.sh OFFSET  -> prints 5200 bytes of V.tsv from OFFSET (waits for file)
T=/workspace/nox/state/audit_live/V.tsv
for i in $(seq 1 50); do [ -s $T ] && break; sleep 5; done
head -c 300 /workspace/nox/state/k1v_aud1.txt; wc -c $T
tail -c +$((${1:-0}+1)) $T | head -c 5200
