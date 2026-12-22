#!/bin/bash
# live_loop: разведка 9, только чтение
cd /workspace/nox/web/pkg/server || exit 1
grep -n "_turn_payload(" chat_core.py | while IFS=: read n r; do fn=$(awk -v n=$n 'NR<=n && /^def /{f=$0} NR==n{print f;exit}' chat_core.py | cut -c1-70); echo "$n [$fn] $(echo "$r" | tr -s ' ' | cut -c1-200)"; done
n=$(grep -n "def _speaker" chat_core.py | cut -d: -f1); sed -n "$n,$((n+14))p" chat_core.py | cut -c1-200
grep -nE "HTTPSConnection|https://|api\.anthropic|generativelanguage|openai\.com" chat_core.py | cut -c1-170 | head -15
