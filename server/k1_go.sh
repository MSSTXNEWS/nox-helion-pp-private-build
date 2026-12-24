#!/bin/bash
# После перезагрузки: порты, веб (если не стоит), ответ K1 на письма.
ROOT=${NOX_ROOT:-/workspace/nox}; R=${NOX_REPO:-$ROOT/state/lanes_repo}; REF=refs/remotes/cl/apk
for p in 8091 8104 8122 8126 8127 8128 8190; do printf "$p=%s " "$(curl -s -m 2 -o /dev/null -w '%{http_code}' http://127.0.0.1:$p/health)"; done; echo
git -C "$R" fetch -q --depth=1 origin "+claude/nox-android-apk:$REF" || { echo FETCH=FAIL; exit 1; }
D="$ROOT/web/site/citadel-test"; [ -f "$D/index.html" ] || { mkdir -p "$D" && git -C "$R" archive $REF www | tar x --strip-components=1 -C "$D" --exclude=www/sw.js; }
echo "web_index=$([ -f "$D/index.html" ] && echo yes || echo no)"
git -C "$R" show $REF:server/k1_reply.py | python3 -; echo "== КВИТАНЦИЯ reply_rc=$?"
