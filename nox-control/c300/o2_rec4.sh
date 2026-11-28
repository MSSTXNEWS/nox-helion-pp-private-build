echo "K1: o2_rec4"; export RUNNER_TRACKING_ID=""
N=/workspace/nox
ls $N/mods | grep -iE "draw|sandbox|remind|timer|search" | tr '\n' ' '; echo
echo "== draw_skill"; [ -f $N/mods/draw_skill.py ] && (wc -l $N/mods/draw_skill.py; sed -n 1,6p $N/mods/draw_skill.py | cut -c1-300; grep -nE "^def |^class |argparse|add_argument|8500|imgsvc" $N/mods/draw_skill.py | head -25 | cut -c1-170) || echo absent
echo "== chat_core sandbox"; grep -nE "def _sandbox|unshare|seccomp|def _py_|sandbox_run|chat_sandbox" $N/web/pkg/server/chat_core.py | head -14 | cut -c1-200
echo "== searxng"; curl -s -m 8 -o /tmp/sx.json -w "http=%{http_code} size=%{size_download}\n" "http://127.0.0.1:8888/search?q=llama.cpp&format=json"; python3 -c "
import json;d=json.load(open('/tmp/sx.json'));print('keys',list(d.keys())[:8],'n',len(d.get('results',[])),'r0keys',list((d.get('results') or [{}])[0].keys())[:8])" 2>&1 | head -3
echo "== models"; for p in 8142 8141 8104 8500 18091 8793; do echo "port $p health=$(curl -s -m 3 -o /dev/null -w '%{http_code}' http://127.0.0.1:$p/health)"; done
curl -s -m 3 http://127.0.0.1:8142/v1/models | python3 -c "import sys,json;print([m.get('id') for m in json.load(sys.stdin).get('data',[])][:3])" 2>&1 | head -2
echo "== imgsvc routes"; grep -nE "route|@app|def do_|\"/(api|v1|gen|draw)[a-z/_]*\"" $N/agent/*/image_service.py $N/*/image_service.py 2>/dev/null | head -12 | cut -c1-160; find $N -name image_service.py -not -path '*/archive/*' | head -2
echo "== remind"; ls $N/state | grep -iE "remind|timer|alarm" | tr '\n' ' '; echo
echo "== gpu vram"; nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
echo END
