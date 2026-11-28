echo "K1: q32_full_get"
export RUNNER_TRACKING_ID=""
grep -E "^persona_exam" /tmp/q32_full.log | cut -c1-300 | tail -20; pgrep -f "persona_exam.py" >/dev/null && echo RUNNING || echo FINISHED
echo END
