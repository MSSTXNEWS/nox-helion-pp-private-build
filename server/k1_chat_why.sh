# read-only: what serves each llama port and how it was launched
for p in $(pgrep -f llama-server); do tr '\0' ' ' </proc/$p/cmdline | grep -oE '(-m|--model|--port|-c|--ctx-size|--parallel|--chat-template[^ ]*|--jinja|--cache-type-[kv]|-fa|--flash-attn|--model-draft|--spec-type|-ngl) *[^ -][^ ]*|--jinja' | tr '\n' ' '; echo; done
curl -s -m4 127.0.0.1:8104/v1/models | head -c 300; echo
curl -s -m4 127.0.0.1:8104/props | head -c 600; echo
tail -n 15 /var/log/supervisor/*8104* /var/log/portal/*8104* /workspace/nox/logs/*8104* 2>/dev/null | cut -c1-220 | tail -30
