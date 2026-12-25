cd /workspace/nox
for f in state/manager_loop.log state/chat_fast.log; do echo "== $f $(stat -c %y $f | cut -c1-19)"; tail -n 6 $f | cut -c1-600; done
date '+now %F %T'
ps -eo etime,args | grep -E "nox_manager_loop.py|port 60[0-9]0 " | grep -v grep | cut -c1-120
for p in 6010 6020 6030 6040 8104 8191; do echo "$p $(curl -s -m 2 -o /dev/null -w %{http_code} http://127.0.0.1:$p/health)"; done
nvidia-smi --query-gpu=memory.used,memory.free --format=csv,noheader; free -g | sed -n 2p
