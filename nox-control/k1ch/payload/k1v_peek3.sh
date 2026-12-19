N=/workspace/nox; W=$N/web/pkg/server/web_server.py
cat $N/state/voice_smoke/guard_smoke.json 2>&1|head -c 2500; tail -c 400 $N/state/k1v_gsmoke2.txt
echo "== ws"; sha256sum $W; ls -la $W; cd $N/web 2>/dev/null && git status --short 2>&1|head -3
grep -n "def do_GET\|def do_POST\|startswith('/v7\|== '/v7\|\"/v7\|'/v7\|/api/" $W | head -40
find $N/state/k1x_build -maxdepth 3 -iname 'whisper*' | head -5; find $N/state -maxdepth 4 -name 'whisper-cli' 2>/dev/null | head -3
