cd /workspace/nox/web/pkg/server
s(){ cut -c1-190; }
echo "== JUDGE"; grep -n -E "live_refuse|идентичность не NOX|p<0\.55|0\.55" *.py | head -10 | s
F=$(grep -l "идентичность не NOX" *.py | head -1); echo "file=$F"; grep -n -E "timeout *=|:81[0-9]{2}|:59[0-9]{2}|:80[0-9]{2}" $F | head -10 | s
echo "== TIME"; grep -n -E "Ощущение времени|def _msk|монотонные часы" *.py | head -6 | s; L=$(grep -n "def _msk" chat_core.py | cut -d: -f1); [ -n "$L" ] && sed -n "${L},$((L+8))p" chat_core.py | s
echo "== WCP"; grep -n -E "ll_wcp|import.*wcp" *.py | head -5 | s; ls /workspace/nox/state/*wcp* /workspace/nox/state/web/*wcp* /workspace/nox/state/cascade* 2>/dev/null
echo "== CASCCFG"; grep -n -E "def config|enabled" /workspace/nox/cascade/config.py | head -12 | s; grep -n -E "_FGC *=|import.*_FGC|as _FGC" chat_core.py | head -3 | s; grep -rn "\"enabled\"" /workspace/nox/config/*cascade*.json 2>/dev/null | head -5 | s
echo "== BUDGET"; (cd /workspace/nox && grep -n -E "budget|Traceback|unavailable" logs/web*.log logs/chat*.log 2>/dev/null | tail -5 | s)
echo "== PROXY"; curl -s -m 8 -o /dev/null -w 'liveliness=%{http_code} %{time_total}s\n' http://127.0.0.1:8200/health/liveliness; grep -c 8200 chat_core.py
echo "== STEP0"; grep -rn "РАСКРЫТИЕ И УГЛУБЛЕНИЕ" /workspace/nox --include=*.py --include=*.md --include=*.txt --include=*.json --include=*.yaml -l 2>/dev/null | grep -v -E "web_conv|/models/|venv|\.bak" | head -6
