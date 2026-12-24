#!/bin/bash
# Полный запуск одной командой (владелец/лидер на K1). Модели и старьё НЕ удаляются: только опись кандидатов.
ROOT=${NOX_ROOT:-/workspace/nox}; R=${NOX_REPO:-$ROOT/state/lanes_repo}; REF=refs/remotes/cl/apk; TS=$(date +%Y%m%d_%H%M%S)
for s in STOP channel/STOP state/STOP; do [ -e "$ROOT/$s" ] && { echo "СТОП: $s — ничего не запускаю"; exit 1; }; done
git -C "$R" fetch -q --depth=1 origin "+claude/nox-android-apk:$REF" || { echo "FETCH=FAIL"; exit 1; }
INV="$ROOT/state/inventory_$TS.txt"; mkdir -p "$ROOT/state"
{ echo "== службы"; supervisorctl status 2>/dev/null | awk '{print $2}' | sort | uniq -c
  echo "== порты"; for p in 8084 8085 8091 8104 8121 8122 8126 8127 8128 8129 8190; do echo "$p=$(curl -s -m 2 -o /dev/null -w '%{http_code}' http://127.0.0.1:$p/health)"; done
  echo "== GPU"; nvidia-smi --query-gpu=memory.used,memory.free --format=csv,noheader 2>/dev/null
  echo "== модели: ГиБ | ссылка (процесс/настройки) | файл. Это НЕ список на удаление"
  REFS=$( { cat /proc/[0-9]*/cmdline 2>/dev/null | tr '\0' '\n'
    find "$ROOT" /etc/supervisor -type f \( -name '*.yaml' -o -name '*.yml' -o -name '*.conf' -o -name '*.py' -o -name '*.sh' -o -name '*.json' -o -name '*.env' \) -size -2M ! -path "$ROOT/models/*" ! -path '*/secrets/*' -exec cat {} + 2>/dev/null; } | grep -aoE '[A-Za-z0-9._/-]+' | sort -u )
  find "$ROOT/models" -type f \( -name '*.gguf' -o -name '*.safetensors' \) 2>/dev/null | while read -r f; do
    d=$(basename "$(dirname "$f")"); b=$(basename "$f"); [ "$b" = model.safetensors ] && b=$d
    u=не_найдена; grep -qF -- "$b" <<<"$REFS" && u=есть
    echo "$(du -b "$f" | awk '{printf "%.1f", $1/1073741824}') | $u | ${f#$ROOT/}"; done
} > "$INV"; cat "$INV"
echo "== патч v134"; git -C "$R" show $REF:server/v134_reviewed.py | python3 - ; V=$?
echo "== веб"; D="$ROOT/web/site/citadel-test"; [ -e "$D" ] && mv "$D" "$D.prev_$TS"
mkdir -p "$D" && git -C "$R" archive $REF www | tar x --strip-components=1 -C "$D" --exclude=www/sw.js; W=$?
echo "== КВИТАНЦИЯ v134_rc=$V web_rc=$W index=$([ -f "$D/index.html" ] && echo yes || echo no) commit=$(git -C "$R" rev-parse --short $REF) опись=$INV"
echo "== ответ K1 участникам"; git -C "$R" show $REF:server/k1_reply.py | python3 - ; Q=$?
echo "== порты после запуска"; for p in 8084 8085 8091 8104 8121 8122 8126 8127 8128 8129 8190; do printf "$p=%s " "$(curl -s -m 2 -o /dev/null -w '%{http_code}' http://127.0.0.1:$p/health)"; done; echo
supervisorctl status 2>/dev/null | grep -vw RUNNING | head -15
echo "== ИТОГ v134_rc=$V web_rc=$W reply_rc=$Q"
