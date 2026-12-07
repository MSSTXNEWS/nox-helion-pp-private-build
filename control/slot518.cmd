#!/usr/bin/env bash
# NOX K1 MEGAPATCH-518: always-on SelfState, typed chat, three coders + 4th
# architect source, 15 AUTO owner-link candidate. No second queue or model copy.
# NO fake STEP0/COMBANK, no STOP/S03/CAS bypass, no blind live overwrite.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
R=/workspace/nox
REPO="$R/control_repo"
OPS="$R/ops"
ST="$R/state"
CR="$R/control_reports"
META=deploy/nox_metacognition_v12.py
META_PIN=9e3dac90faced175843796863d0bbc0834680410
ADAPTER=deploy/razum/nox_awareness_adapter_v12.py
ADAPTER_PIN=85a3b13f40b098880d968648bc0bead968e10b9f
CHAT=deploy/razum/smart_chat.py
CHAT_PIN=d362fc0019932e930a38488d9cb0626949913321
CHAT_OLD=a987c66f44897cea7e27ca5480d7d7fe4c228f30
GITLAB_BRANCH=nox-v12-supercontext24-15-20261207
GITLAB_PIN=ee0325aaef2b53a96531d096b397004feb9ac976
GITLAB_URL=https://gitlab.com/s-grouptwet/nox-helion-pp-private-build.git
REPORT="$CR/nox_metacognition_megapatch_518.json"
META_STAGE=HOLD
CHAT_STAGE=HOLD
ARCH_STAGE=HOLD
SV_STATE=UNKNOWN
REASON=PRECHECK
write_receipt(){
 python3 - "$REPORT" "$META_STAGE" "$CHAT_STAGE" "$ARCH_STAGE" "$SV_STATE" "$REASON" <<'PY' || true
import datetime,json,os,sys,tempfile
p,meta,chat,arch,sv,reason=sys.argv[1:]
x={"schema":"nox.k1.metacognition.megapatch.518",
"observed_at_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
"global_metacognition_source":meta,"chat_source_binding":chat,
"architect_three_coders_private_source":arch,"supervisor":sv,"reason":reason,
"owner_native_CAS":"NOT_ATTESTED","S03_authoritative_port":"NOT_ATTESTED",
"Step0_native_receipt":"NOT_ATTESTED","COMBANK_native_acceptance":"NOT_ATTESTED",
"AUTO15_physical":"NOT_ATTESTED","incumbent_task_queue_changed":False,
"incumbent_selfwork_overwritten":False,"model_weights_copied":0,
"model_calls":0,"synthetic_tests_run":0,
"expected_output":"control_reports/nox_metacognition_v12.json"}
os.makedirs(os.path.dirname(p),exist_ok=True)
fd,tmp=tempfile.mkstemp(prefix=".nox518-",dir=os.path.dirname(p))
try:
 with os.fdopen(fd,"w") as f:
  json.dump(x,f,sort_keys=True,ensure_ascii=False)
  f.write("\n");f.flush();os.fsync(f.fileno())
 os.chmod(tmp,0o600);os.replace(tmp,p)
finally:
 if os.path.exists(tmp):os.unlink(tmp)
print("NOX518_RECEIPT="+json.dumps(x,ensure_ascii=False,sort_keys=True))
PY
}
trap write_receipt EXIT
hold(){ REASON="$1";exit 75; }
for bin in git python3 timeout flock install supervisorctl;do
 command -v "$bin" >/dev/null 2>&1 || hold "MISSING_$bin"
done
test -d "$CR" && test -d "$ST" && test -d "$OPS" &&
test -d "$REPO/.git" || hold K1_DIRECTORIES_NOT_VERIFIED
exec 8>"$ST/nox_megapatch_518.lock"
flock -n 8 || hold CONCURRENT_MEGAPATCH_518
check_pin(){
 rel="$1";pin="$2"
 test -f "$REPO/$rel" && test ! -L "$REPO/$rel" || hold TRACKED_SOURCE_NOT_REGULAR
 live="$(git -C "$REPO" hash-object --no-filters "$REPO/$rel" 2>/dev/null || true)"
 committed="$(git -C "$REPO" rev-parse --verify "HEAD:$rel" 2>/dev/null || true)"
 test "$live" = "$pin" && test "$committed" = "$pin" || hold TRACKED_SOURCE_PIN_CONFLICT
}
check_pin "$META" "$META_PIN"
check_pin "$ADAPTER" "$ADAPTER_PIN"
check_pin "$CHAT" "$CHAT_PIN"
install_exact(){
 src="$1";dest="$2";expected="$3"
 test ! -L "$dest" || return 1
 mkdir -p "$(dirname "$dest")"
 if test -f "$dest";then
  test "$(git hash-object --no-filters "$dest" 2>/dev/null || true)" = "$expected"
  return $?
 fi
 tmp="$(mktemp "$(dirname "$dest")/.nox518.XXXXXXXX")" || return 1
 if install -m 0600 "$src" "$tmp";then
  mv -f "$tmp" "$dest"
 else
  rm -f "$tmp";return 1
 fi
 test "$(git hash-object --no-filters "$dest" 2>/dev/null || true)" = "$expected"
}
META_TARGET="$OPS/nox_metacognition_v12.py"
install_exact "$REPO/$META" "$META_TARGET" "$META_PIN" || hold METACOGNITION_TARGET_CONFLICT
META_STAGE=EXACT_SOURCE_STAGED
# Parse only: no synthetic tests, model requests or task mutations.
python3 - "$META_TARGET" <<'PY' || hold METACOGNITION_PARSE_FAILED
import pathlib,sys
compile(pathlib.Path(sys.argv[1]).read_bytes(),sys.argv[1],"exec")
PY
timeout -k 2s 25s python3 -B "$META_TARGET" --once --root "$R" \
 >"$CR/nox_metacognition_518_first_real_observation.txt" 2>&1 ||
 hold METACOGNITION_REAL_OBSERVATION_FAILED
test -s "$CR/nox_metacognition_v12.json" &&
test -s "$ST/nox_global_derived_self_view_v12.json" ||
 hold SELFSTATE_REAL_OBSERVATION_MISSING
META_STAGE=REAL_STATE_OBSERVED

# Install read-only adapter and merge chat ONLY from exact historical source.
# The running chat service is NOT forcefully restarted.
RAZUM="$R/razum"
if test -d "$RAZUM" && test ! -L "$RAZUM";then
 if install_exact "$REPO/$ADAPTER" "$RAZUM/nox_awareness_adapter_v12.py" "$ADAPTER_PIN";then
  LIVE_CHAT="$RAZUM/smart_chat.py"
  if test ! -L "$LIVE_CHAT" && test -f "$LIVE_CHAT";then
   current="$(git hash-object --no-filters "$LIVE_CHAT" 2>/dev/null || true)"
   if test "$current" = "$CHAT_PIN";then
    CHAT_STAGE=SOURCE_ALREADY_INTEGRATED
   elif test "$current" = "$CHAT_OLD";then
    mkdir -p "$ST/nox_megapatch518_backup"
    backup="$ST/nox_megapatch518_backup/smart_chat.pre518.$CHAT_OLD.py"
    if test -f "$backup" && ! cmp -s "$LIVE_CHAT" "$backup";then
     CHAT_STAGE=HOLD_BACKUP_CONFLICT
    elif cp -pn -- "$LIVE_CHAT" "$backup";then
     chmod 600 "$backup"
     temp="$(mktemp "$RAZUM/.nox-chat518.XXXXXXXX")" || hold CHAT_TEMP_FAILED
     if install -m 0600 "$REPO/$CHAT" "$temp";then
      mv -f "$temp" "$LIVE_CHAT"
      CHAT_STAGE=NEW_CHAT_SOURCE_STAGED_RELOAD_NOT_ATTESTED
     else
      rm -f "$temp";CHAT_STAGE=HOLD_CHAT_INSTALL
     fi
    else
     CHAT_STAGE=HOLD_CHAT_BACKUP_FAILED
    fi
   else
    CHAT_STAGE=HOLD_UNRECOGNIZED_LIVE_CHAT_PRESERVED
   fi
  else
   CHAT_STAGE=HOLD_LIVE_CHAT_NOT_PRESENT
  fi
 else
  CHAT_STAGE=HOLD_ADAPTER_TARGET_CONFLICT
 fi
fi

# Optional PRIVATE source staging of 3 coders + fourth architect + S03 +
# owner bridge. A staged module is NOT a live model or a trusted native port.
CHECKOUT="$ST/nox_megamind518_gitlab"
ARCH_DEST="$OPS/nox_architecture_v12"
REMOTE="$(timeout 20 git -c credential.interactive=never ls-remote \
 "$GITLAB_URL" "refs/heads/$GITLAB_BRANCH" 2>/dev/null | awk '{print $1}')" || REMOTE=""
if test "$REMOTE" = "$GITLAB_PIN" && test ! -L "$CHECKOUT";then
 if test ! -d "$CHECKOUT/.git";then
  mkdir -p "$CHECKOUT"
  git -C "$CHECKOUT" init -q
  git -C "$CHECKOUT" remote add origin "$GITLAB_URL"
 fi
 origin="$(git -C "$CHECKOUT" remote get-url origin 2>/dev/null || true)"
 if test "$origin" != "$GITLAB_URL" ||
    test -n "$(git -C "$CHECKOUT" status --porcelain 2>/dev/null)";then
  ARCH_STAGE=HOLD_PRIVATE_CHECKOUT_CHANGED
 else
  git -C "$CHECKOUT" config core.sparseCheckout true
  printf '/proprietary/\n' >"$CHECKOUT/.git/info/sparse-checkout"
  if timeout 55 git -C "$CHECKOUT" -c credential.interactive=never \
     fetch -q --depth 1 --filter=blob:none origin "refs/heads/$GITLAB_BRANCH" 2>/dev/null &&
     git -C "$CHECKOUT" checkout -q -B "$GITLAB_BRANCH" FETCH_HEAD &&
     test "$(git -C "$CHECKOUT" rev-parse HEAD)" = "$GITLAB_PIN";then
   ARCH_STAGE=SOURCE_REVISION_ATTESTED
   mkdir -p "$ARCH_DEST"
   for file in nox_supercontext_memory_v12.py \
               nox_supercontext_step0_mesh_v12.py \
               nox_architect_depth_v12.py nox_three_coders_v12.py \
               nox_independent_code_auditor_v12.py \
               nox_resource_broker_v12.py nox_v12_15_owner_bridge.py;do
    src="$CHECKOUT/proprietary/$file"
    dest="$ARCH_DEST/$file"
    if test ! -f "$src" || test -L "$src" || test -L "$dest";then
     ARCH_STAGE=HOLD_PRIVATE_SOURCE_INCOMPLETE;break
    fi
    if test -f "$dest" && ! cmp -s "$src" "$dest";then
     ARCH_STAGE=HOLD_PRIVATE_STAGED_FILE_DIFFERENT;break
    fi
    if test ! -f "$dest";then
     tmp="$(mktemp "$ARCH_DEST/.nox518arch.XXXXXXXX")" || {
       ARCH_STAGE=HOLD_STAGE_TEMP;break; }
     install -m 0600 "$src" "$tmp" && mv -f "$tmp" "$dest" || {
       ARCH_STAGE=HOLD_STAGE_WRITE;break; }
    fi
   done
   if test "$ARCH_STAGE" = SOURCE_REVISION_ATTESTED;then
    ARCH_STAGE=SEVEN_COMPONENTS_STAGED_NO_MODEL_OR_OWNER_CLAIM
   fi
  else
   ARCH_STAGE=HOLD_PRIVATE_GITLAB_FETCH
  fi
 fi
else
 ARCH_STAGE=HOLD_PRIVATE_GITLAB_NOT_ACCESSIBLE
fi

# A separate low-cost supervisor program always refreshes real SelfState.
# Never touch nox_selfwork, nox_dispatch_brain or existing model services.
CONF=/etc/supervisor/conf.d/nox_metacognition_v12.conf
test -d /etc/supervisor/conf.d && test ! -L "$CONF" || hold SUPERVISOR_CONFIG_PATH_UNAVAILABLE
mkdir -p "$R/logs"
PYTHON="$(command -v python3)"
cat >"$ST/nox_metacognition_518_desired.conf" <<END
[program:nox_metacognition_v12]
command=$PYTHON -B $META_TARGET --root $R --serve --interval 60
directory=$R
environment=NOX_ROOT="$R"
autostart=true
autorestart=true
startretries=5
stdout_logfile=$R/logs/nox_metacognition_v12.log
stdout_logfile_maxbytes=1MB
stdout_logfile_backups=2
redirect_stderr=true
stopsignal=TERM
stopwaitsecs=10
END
if test -f "$CONF";then
 cmp -s "$CONF" "$ST/nox_metacognition_518_desired.conf" ||
 hold EXISTING_SUPERVISOR_CONFIG_CHANGED
else
 install -m 0600 "$ST/nox_metacognition_518_desired.conf" "$CONF" ||
 hold SUPERVISOR_INSTALL_FAILED
fi
timeout 15 supervisorctl reread >/dev/null 2>&1 || hold SUPERVISOR_REREAD_FAILED
timeout 25 supervisorctl update nox_metacognition_v12 >/dev/null 2>&1 ||
 hold SUPERVISOR_TARGETED_UPDATE_FAILED
SV_STATE="$(timeout 8 supervisorctl status nox_metacognition_v12 2>&1 || true)"
case "$SV_STATE" in
 *RUNNING*) REASON=GLOBAL_SELFSTATE_SERVICE_STARTED_NATIVE_OWNER_STILL_UNBOUND ;;
 *) REASON=SUPERVISOR_METACOGNITION_NOT_RUNNING;exit 75 ;;
esac
echo "NOX518_GLOBAL_SELFSTATE=REAL_OBSERVATION"
echo "NOX518_CHAT=$CHAT_STAGE"
echo "NOX518_ARCHITECT=$ARCH_STAGE"
echo "NOX518_AUTO15=NOT_ATTESTED"
echo "NOX518_K1_ROOT=$R"
