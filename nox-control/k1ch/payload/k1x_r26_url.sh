F=$(ls /etc/caddy/Caddyfile /workspace/nox/config/Caddyfile 2>/dev/null | head -1); echo "caddyfile=$F"
[ -n "$F" ] && grep -v -i -E 'password|hash|secret|token|basicauth|bcrypt|\$2[aby]\$' $F | grep -E '^[^ #].*\{|:[0-9]{4,5}|reverse_proxy|redir|forward_auth|handle|root' | head -40 | cut -c1-120
for p in /etc/cloudflared/config.yml /root/.cloudflared/config.yml; do [ -f $p ] && grep -E 'hostname|service' $p | head -8; done
supervisorctl status | grep -E 'tunnel|portal|chat_url|chat_auth'
for f in /workspace/nox/state/*tunnel*url* /workspace/nox/state/web_chat_url* /workspace/nox/state/*public_url*; do [ -f $f ] && { echo "== $f"; head -c 200 $f | sed -E 's/(token|key)=[^& ]+/\1=***/g'; echo; }; done 2>/dev/null
grep -h -o -E 'https://[a-z0-9.-]+\.(trycloudflare\.com|[a-z]{2,}/?)[a-zA-Z0-9/._-]{0,40}' /workspace/nox/logs/pods/nox_web_chat_tunnel.log /workspace/nox/logs/pods/nox_web_chat_url.log 2>/dev/null | sort -u | head -5
for p in 1111 6006 8384 18091 18092; do echo "$p $(curl -s -m4 -o /dev/null -w '%{http_code} %{redirect_url}' http://127.0.0.1:$p/ | cut -c1-120)"; done
