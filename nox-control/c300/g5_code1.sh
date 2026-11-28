echo "K1: g5_code1"
F=/workspace/nox/web/pkg/server/chat_core.py
sed -n 1500,1536p $F | cut -c1-900
echo END
