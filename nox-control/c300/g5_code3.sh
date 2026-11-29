echo "K1: g5_code3"
F=/workspace/nox/web/pkg/server/chat_core.py
grep -n "guard_user_message" $F | cut -c1-80
n=$(grep -n "guard_user_message" $F | head -1 | cut -d: -f1)
sed -n "$((n-6)),$((n+12))p" $F | cut -c1-420
echo END
