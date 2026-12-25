cd /workspace/nox/web/pkg/server
echo == FILES; ls -la --time-style=+%m-%d_%H:%M chat_core.py* chat_hold_8104.py | tail -5
grep -n -E "810[0-9]|8122|8190|602[0-9]|610[0-9]|\"model\"|'model'|_k1_fast|def run_turn|def _stream|def stream|оборвался|fast_ok|environ.get|max_tokens|temperature" chat_core.py | head -60
echo == MODELS; for p in 8104 8122 8190; do echo "$p: $(curl -s -m 8 127.0.0.1:$p/v1/models | grep -o '"id":"[^"]*"' | tr '\n' ' ')"; curl -s -m 8 127.0.0.1:$p/running | head -c 300; echo; done
echo == CFG; ps -eo args | grep -E "llama-swap|web_server" | grep -v grep | cut -c1-220; tr '\0' '\n' </proc/$(pgrep -f web_server.py | head -1)/environ | grep -E "^NOX_(GW|CORE|RTE|K1|FAST|CHAT|MODEL|DRAFT|CASC)" 
