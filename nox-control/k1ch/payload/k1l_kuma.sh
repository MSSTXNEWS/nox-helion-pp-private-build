#!/bin/bash
N=/workspace/nox; S=$N/state/k1l; export PATH=$N/state/k1x_build/node/bin:$PATH; mkdir -p $N/svc_l
nohup nice -n 19 bash -c '
N='$N'; S='$S'; cd $N/svc_l
tag=$(curl -s https://api.github.com/repos/louislam/uptime-kuma/releases/latest | python3 -c "import sys,json;print(json.load(sys.stdin)[\"tag_name\"])")
echo "tag $tag" > $S/kuma.log
[ -d uptime-kuma ] || git clone --depth 1 --branch $tag https://github.com/louislam/uptime-kuma.git >> $S/kuma.log 2>&1
cd uptime-kuma; head -3 LICENSE >> $S/kuma.log; node -v >> $S/kuma.log
npm ci --omit=dev >> $S/kuma.log 2>&1; echo "npm_ci rc=$?" >> $S/kuma.log
[ -d dist ] || npm run download-dist >> $S/kuma.log 2>&1; echo "dist rc=$? $(ls dist 2>/dev/null | wc -l)" >> $S/kuma.log
UPTIME_KUMA_HOST=127.0.0.1 UPTIME_KUMA_PORT=3011 DATA_DIR=$N/svc_l/kuma_data/ nohup node server/server.js > $S/kuma_run.log 2>&1 &
sleep 25; echo "http $(curl -s -m 8 -o /dev/null -w %{http_code} http://127.0.0.1:3011/)" >> $S/kuma.log; echo done >> $S/kuma.log
' > /dev/null 2>&1 &
echo started
