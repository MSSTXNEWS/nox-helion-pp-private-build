cd /workspace/nox
grep -rn "FastBackendHold\|def fast_backend\|def _fast_backend\|_fast_need(" --include=*.py ops/nox_manager web/pkg services 2>/dev/null | grep -v "_fast_need(.*==" | head -25 | cut -c1-200
echo ---F; grep -n "fast\|Hold\|k1_fast\|def _backend\|preflight" web/pkg/server/foreground_cascade_v1.py 2>/dev/null | head -30 | cut -c1-200
find . -maxdepth 5 -name foreground_cascade_v1.py | head -3
echo ---S; supervisorctl status 2>&1 | head -30
echo ---P; ps -eo pid,etime,args | grep -E "nox_manager|nox_heal|nox_advisor|rz_metrics|llama-server|sglang|vllm" | grep -v grep | cut -c1-170 | head -15
