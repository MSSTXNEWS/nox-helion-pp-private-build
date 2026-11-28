echo "K1: o2_rec8"; export RUNNER_TRACKING_ID=""
sed -n '2680,2708p' /workspace/nox/web/pkg/server/chat_core.py | cut -c1-330
grep -n "_sbc = _sandbox_code\|_sandbox_code(" /workspace/nox/web/pkg/server/chat_core.py | head -4
echo END
