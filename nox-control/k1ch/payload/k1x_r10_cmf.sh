for p in 8188 8189 8500 8501; do echo "$p $(curl -s -m3 -o /dev/null -w '%{http_code}' http://127.0.0.1:$p/system_stats) $(curl -s -m3 -o /dev/null -w '%{http_code}' http://127.0.0.1:$p/)"; done
supervisorctl status | awk '{print $1,$2}' | grep -i -E 'comfy|sd|graphic|atelier|image|flux'
ls /workspace/nox | head -50 | tr '\n' ' '; ls /workspace/nox/state/k1x_build | head -20 | tr '\n' ' '
grep -n -E "8500|GRAPHICS|graphics" /workspace/nox/web/pkg/server/service_routes_v7.py | head -15
