#!/bin/bash
cd /workspace/nox/swap
for r in "reflex 5900 8112 bolt" "translate 5910 8115 translator"; do set -- $r
 f=nox_role_$1.yaml; grep -q startPort $f || sed -i "1i startPort: $2" $f
 supervisorctl restart nox_role_$1 2>&1; sleep 4
 for i in 1 2 3 4 5; do curl -s -m 2 -o /dev/null http://127.0.0.1:$3/health && break; sleep 2; done
 s=$(date +%s.%N); o=$(curl -s -m 90 http://127.0.0.1:$3/v1/chat/completions -H 'Content-Type: application/json' -d "{\"model\":\"$4\",\"messages\":[{\"role\":\"user\",\"content\":\"ок\"}],\"max_tokens\":8}"|head -c 90); e=$(date +%s.%N); echo "$1 $(echo "$e - $s"|bc)s $o"
done
