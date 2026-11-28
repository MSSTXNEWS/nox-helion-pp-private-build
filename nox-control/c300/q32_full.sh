echo "K1: q32_full"
export RUNNER_TRACKING_ID=""
M=/workspace/nox/mods/persona_exam.py; [ -f $M ] || M=$(ls /workspace/nox/*/persona_exam.py 2>/dev/null | head -1)
cd $(dirname $M) && (setsid nohup sh -c "timeout 3000 python3 -I $M --chat http://127.0.0.1:18091 --part all --keep /tmp/q32_full.keep --out /tmp/q32_full.json > /tmp/q32_full.log 2>&1" >/dev/null 2>&1 &)
echo started; echo END
