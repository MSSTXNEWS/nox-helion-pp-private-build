N=/workspace/nox; P=$N/web/pkg/server/chat_core.py
sed -n 3060,3095p $P | cut -c1-190
echo ---Q3; F=$N/services/nox_guard_q3.py; wc -l $F; grep -n -E "def |path ==|self.path|/classify|/check|/guard|port|PORT|Content-Type|json" $F | head -30 | cut -c1-170
curl -s -m5 http://127.0.0.1:8121/health | head -c 300; echo
