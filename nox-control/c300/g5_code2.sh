echo "K1: g5_code2"
F=/workspace/nox/web/pkg/server/chat_core.py
sed -n 1972,2030p $F | cut -c1-700
echo ....
sed -n 2060,2100p $F | cut -c1-600
echo END
