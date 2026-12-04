set -eu
umask 077
r=/workspace/nox
dest=$r/state/exec3_protected_live
svc=nox_exec3_owner_lane
conf=/etc/supervisor/conf.d/$svc.conf
src=$r/control_repo/publish/01-backend/web-auth-canary
p=$(command -v python3)
test -d /etc/supervisor/conf.d
test ! -L "$r/state"
test ! -e "$dest" && test ! -L "$dest" || exit 75
test ! -e "$conf" && test ! -L "$conf" || exit 75
case "$p" in /*) ;; *) exit 76 ;; esac
t=$(mktemp -d "$r/state/.exec3-lane-XXXXXXXX")
installed=no
changed=no
passed=no
cleanup() {
  if [ "$passed" != yes ] && [ "$changed" = yes ]; then
    supervisorctl stop "$svc" >/dev/null 2>&1 || true
    rm -f -- "$conf"
    supervisorctl reread >/dev/null 2>&1 || true
    supervisorctl update "$svc" >/dev/null 2>&1 || true
    printf '%s\n' 'ROLLBACK dedicated_lane_only'
  fi
  if [ "$passed" != yes ] && [ "$installed" = yes ]; then
    rm -rf -- "$dest"
  fi
  if [ -n "$t" ]; then rm -rf -- "$t"; fi
}
trap cleanup EXIT
for n in protected_live_sidecar.py web_bridge_guarded.py; do
  test -f "$src/$n" && test ! -L "$src/$n" || exit 78
  cp -- "$src/$n" "$t/$n"
done
(cd "$t"; sha256sum --strict --check --quiet <<'NOX_LANE_HASHES'
54bd38e268927ef0009151ba23d01cfca6d929051253732ff70bc3332077f76f  protected_live_sidecar.py
24e03008945b395cea47eaa414a3c10ce5040e3373eae52eae48618ed8c5b626  web_bridge_guarded.py
NOX_LANE_HASHES
)
"$p" -I - "$t" <<'PY'
import os,pathlib,secrets,socket,sys
with socket.socket() as test:
    test.bind(("127.0.0.1",18780))
p=pathlib.Path(sys.argv[1])/"owner.token"
fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,"w") as f: f.write(secrets.token_urlsafe(34)+"\n")
PY
mv -T --no-clobber "$t" "$dest"
test ! -e "$t" || exit 75
installed=yes
t=
(
  set -C
  cat > "$conf" <<NOX_LANE_SUPERVISOR
[program:$svc]
command=$p -B $dest/protected_live_sidecar.py --serve
directory=$dest
autostart=true
autorestart=true
startsecs=1
umask=077
redirect_stderr=true
stdout_logfile=$dest/service.log
stdout_logfile_maxbytes=1MB
NOX_LANE_SUPERVISOR
)
changed=yes
supervisorctl reread
supervisorctl update "$svc"
sleep 2
supervisorctl status "$svc" | grep -Eq '^nox_exec3_owner_lane[[:space:]]+RUNNING[[:space:]]'
timeout 70s "$p" -B "$dest/protected_live_sidecar.py" --verify
passed=yes
printf '%s\n' 'NOX_EXEC3_OWNER_LANE_ACTIVE; legacy web entry unchanged'
