#!/bin/bash
# Запускает ТОЛЬКО лидер K1:  NOX_ROLE=leader NOX_NODE=K1 bash leader_activate.sh [--dry-run|--rollback] [шаги...]
# Шаги по умолчанию: core wcp body cron. Отдельно, только по имени: skills selfwrite.
set -u
[ "${NOX_ROLE:-}" = "leader" ] && [ "${NOX_NODE:-}" = "K1" ] || { echo "ОТКАЗ: нужен NOX_ROLE=leader и NOX_NODE=K1"; exit 3; }
MODE=apply; case "${1:-}" in --dry-run) MODE=dry; shift;; --rollback) MODE=rollback; shift;; esac
STEPS="${*:-core wcp body cron}"; [ "$MODE" = rollback ] && [ $# = 0 ] && STEPS="selfwrite skills cron body wcp core"
R=/workspace/nox; H=$R/staging/live_loop; SRV=$R/web/pkg/server; OPS=$R/ops/live_loop; ST=$H/leader_state; F=$R/state
WEB=http://127.0.0.1:8091; TS=$(date +%Y%m%dT%H%M%S); export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$ST" || exit 1
stopf(){ for p in /run/nox/STOP $R/STOP $R/channel/STOP $R/state/STOP; do [ -e "$p" ] && return 0; done; return 1; }
[ "$MODE" = apply ] && stopf && { echo "STOP выставлен, выхожу"; exit 4; }
if [ "$MODE" != rollback ]; then
  ( cd "$H" && sha256sum -c --quiet <<'PINS'
8ea48f03f9e2dc7a345907a4d66ee4540053ee4dfeb1c6861b283f7859e5de84  candidates.py
b499b9d6eb45aa372da005508ee781995aad5f59d9909918dbc96c54650dbd4f  ll_hook.py
ee2ee1a2b0432e41cd076e2f73575ef4c27f5e5708ecc30cd55b5276bdd1c6c8  ll_wcp.py
1d081c6d1f1f0f8d545bc0b0d1df933a1f3c1a2de76f03f3ee1d3f7e1f98b0a6  ll_skills.py
cf850c15024149b42a3fe525a1ab2cf3468a3501f7c5b250efe0b56e69e89449  body_state.py
953807de7bbed9fdc4fecd7ceaeb1eee055cfc7095f744b3b4d139a78eb03ccf  body_writer.py
270a916ef69e47d1ef171dadcdcd7ef1d7b1726b5be55af2c7f85662ddd755d3  e2e_live.py
bde83e3435fc736d1c2aeb01d1e255efe99e20999b4e33efaaa90fe94715febf  skills_catalog.py
ba159b7595382c2b55709bd9f8f61ea6f5cf98fc99fe4fcac8206c62bf2e1825  swarm_selfwrite.py
a65b4733a8dfb6f52b7070539fc2518ea87c11660ee3443a5734d4efc58722b5  canon_config.jsonl
PINS
  ) || { echo "ОТКАЗ: файлы в staging не совпадают с проверенными"; exit 5; }
fi
py(){ python3 -I -B "$@"; }
wait_web(){ for i in $(seq 1 40); do [ "$(curl -s -o /dev/null -w '%{http_code}' -m 3 $WEB/api/health)" = 200 ] && return 0; sleep 2; done; return 1; }
restart(){ supervisorctl restart nox_web_server >/dev/null && wait_web; }
turn_ok(){ curl -s -m 120 -H 'Content-Type: application/json' -d "{\"conversation_id\":\"qa-act-$TS-$RANDOM\",\"message\":\"Ответь одним словом: столица Франции?\"}" $WEB/api/turn | python3 -I -c '
import sys,json
s="";d=None
for l in sys.stdin:
    try: j=json.loads(l)
    except ValueError: continue
    if j.get("t")=="delta": s+=j.get("text","")
    if j.get("t")=="done": d=j.get("status")
sys.exit(0 if d=="done" and "париж" in s.lower() else 1)'; }
core_ok(){ curl -s -m 8 $WEB/api/nox/status | python3 -I -c 'import sys,json;sys.exit(0 if (json.load(sys.stdin).get("core") or {}).get("ok") is True else 1)'; }
keep(){ if [ -e "$1" ]; then cp -p "$1" "$1.prev-$TS"; echo "$1.prev-$TS" > "$ST/$2"; else echo NONE > "$ST/$2"; fi; }
back(){ local p; p=$(cat "$ST/$2" 2>/dev/null) || return 0; if [ "$p" = NONE ]; then rm -f "$1"; elif [ -e "$p" ]; then cp -p "$p" "$1"; fi; }
put(){ cp "$1" "$2.new-$TS" && mv -f "$2.new-$TS" "$2"; }
own(){ mkdir -p $OPS; put "$H/$1" "$OPS/$1"; }

do_core(){
  py $H/candidates.py web_server.py || return 1
  [ $MODE = dry ] && return 0
  cmp -s $H/candidate/web_server.py $SRV/web_server.py && { core_ok && echo "core: уже применено"; return; }
  keep $SRV/web_server.py core.web; put $H/candidate/web_server.py $SRV/web_server.py
  if restart && core_ok && turn_ok; then echo "core: OK"; else echo "core: ПРОВАЛ, откат"; back $SRV/web_server.py core.web; restart; return 1; fi
}
undo_core(){ [ -e $ST/core.web ] || return 0; back $SRV/web_server.py core.web; restart && rm -f $ST/core.web; }

do_wcp(){
  py $H/candidates.py chat_core.py || return 1
  [ $MODE = dry ] && return 0
  cmp -s $H/candidate/chat_core.py $SRV/chat_core.py && [ -e $F/chat_wcp.on ] && { echo "wcp: уже применено"; return 0; }
  mkdir -p $SRV/ll_data
  for m in ll_hook.py ll_wcp.py ll_skills.py; do keep $SRV/$m wcp.$m; put $H/$m $SRV/$m; done
  keep $SRV/ll_data/core.md wcp.core; put $R/staging/canon/NOX_CANON_CORE_v10_1.md $SRV/ll_data/core.md
  keep $SRV/chat_core.py wcp.chat; put $H/candidate/chat_core.py $SRV/chat_core.py
  keep $F/chat_wcp.on wcp.flag; : > $F/chat_wcp.on
  if restart && turn_ok; then echo "wcp: OK"; else echo "wcp: ПРОВАЛ, откат"; undo_wcp; return 1; fi
}
undo_wcp(){ [ -e $ST/wcp.chat ] || return 0; back $F/chat_wcp.on wcp.flag; back $SRV/chat_core.py wcp.chat
  for m in ll_hook.py ll_wcp.py ll_skills.py; do back $SRV/$m wcp.$m; done; back $SRV/ll_data/core.md wcp.core; restart && rm -f $ST/wcp.*; }

do_body(){
  [ $MODE = dry ] && { echo "body: поставит nox_live_body (supervisor), файл $H/body_state.json"; return 0; }
  own body_state.py; own body_writer.py
  local C=/etc/supervisor/conf.d/nox_live_body.conf; keep $C body.conf
  printf '[program:nox_live_body]\ncommand=/usr/bin/python3 -B %s/body_writer.py\nautostart=true\nautorestart=true\nstdout_logfile=%s/body_writer.log\nredirect_stderr=true\n' $OPS $H > $C
  supervisorctl reread >/dev/null && supervisorctl update nox_live_body >/dev/null
  sleep 9
  if [ -n "$(find $H/body_state.json -newermt '-8 seconds' 2>/dev/null)" ]; then echo "body: OK"; else echo "body: ПРОВАЛ, откат"; undo_body; return 1; fi
}
undo_body(){ [ -e $ST/body.conf ] || return 0; supervisorctl stop nox_live_body >/dev/null; back /etc/supervisor/conf.d/nox_live_body.conf body.conf
  supervisorctl reread >/dev/null; supervisorctl update nox_live_body >/dev/null; rm -f $ST/body.conf; }

do_cron(){
  [ $MODE = dry ] && { echo "cron: /etc/cron.d/nox_live_e2e, раз в сутки 05:23"; return 0; }
  own body_state.py; own e2e_live.py
  keep /etc/cron.d/nox_live_e2e cron.e2e
  printf '23 5 * * * root /usr/bin/python3 -I -B %s/e2e_live.py >/dev/null 2>&1\n' $OPS > /etc/cron.d/nox_live_e2e; chmod 644 /etc/cron.d/nox_live_e2e
  if py $OPS/e2e_live.py | grep -q '"answer": true'; then echo "cron: OK"; else echo "cron: ПРОВАЛ, откат"; undo_cron; return 1; fi
}
undo_cron(){ [ -e $ST/cron.e2e ] || return 0; back /etc/cron.d/nox_live_e2e cron.e2e; rm -f $ST/cron.e2e; }

do_skills(){
  [ -e $SRV/ll_skills.py ] || [ $MODE = dry ] || { echo "skills: сначала шаг wcp"; return 1; }
  py $H/skills_catalog.py || return 1
  [ $MODE = dry ] && return 0
  mkdir -p $SRV/ll_data; keep $SRV/ll_data/skills_catalog.json skills.cat; put $H/skills_catalog.json $SRV/ll_data/skills_catalog.json
  keep $F/chat_skills.on skills.flag; : > $F/chat_skills.on
  if turn_ok; then echo "skills: OK"; else echo "skills: ПРОВАЛ, откат"; undo_skills; return 1; fi
}
undo_skills(){ [ -e $ST/skills.flag ] || return 0; back $F/chat_skills.on skills.flag; back $SRV/ll_data/skills_catalog.json skills.cat; rm -f $ST/skills.*; }

do_selfwrite(){
  [ $MODE = dry ] && { echo "selfwrite: cron раз в 5 мин под флагом state/selfwrite.on; кандидаты только в staging/selfwrite"; return 0; }
  own swarm_selfwrite.py
  keep /etc/cron.d/nox_live_selfwrite sw.cron; keep $F/selfwrite.on sw.flag
  printf '*/5 * * * * root /usr/bin/flock -n /run/nox_selfwrite.lock /usr/bin/python3 -I -B %s/swarm_selfwrite.py >>%s/selfwrite.log 2>&1\n' $OPS $H > /etc/cron.d/nox_live_selfwrite
  chmod 644 /etc/cron.d/nox_live_selfwrite; : > $F/selfwrite.on; echo "selfwrite: включено"
}
undo_selfwrite(){ [ -e $ST/sw.cron ] || return 0; back $F/selfwrite.on sw.flag; back /etc/cron.d/nox_live_selfwrite sw.cron; rm -f $ST/sw.*; }

rc=0
for s in $STEPS; do
  case "$s" in core|wcp|body|cron|skills|selfwrite) ;; *) echo "неизвестный шаг $s"; rc=2; continue;; esac
  echo "== $MODE $s"
  if [ $MODE = rollback ]; then undo_$s || rc=1; else do_$s || { rc=1; break; }; fi
done
echo "rc=$rc"; exit $rc
