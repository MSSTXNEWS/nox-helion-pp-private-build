echo "K1: q32_iv"
export RUNNER_TRACKING_ID=""
M=/workspace/nox/mods/persona_exam.py; [ -f $M ] || M=$(ls /workspace/nox/*/persona_exam.py 2>/dev/null | head -1)
cd $(dirname $M) && timeout 900 python3 -I $M --chat http://127.0.0.1:18091 --part I --limit 10 --keep /tmp/q32_iv.keep 2>&1 | grep -E "[0-9]+/[0-9]+|%|пуст|EMPTY|FAIL" | grep -v "^ *[Яя] " | cut -c1-160 | tail -20
echo "facts_tail total $(grep -c facts_tail=1 /workspace/nox/state/chat_fallback.log) short_seen $(grep -c short_seen /workspace/nox/state/chat_fallback.log)"
echo END
