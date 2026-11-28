echo "K1: q32st"
export RUNNER_TRACKING_ID=""
echo "exam: $(pgrep -f persona_exam.py >/dev/null && echo RUNNING || echo no)  ab_job: $(pgrep -f /tmp/ab/job.sh >/dev/null && echo RUNNING || echo no)"
grep -E "^persona_exam" /tmp/q32_full.log | cut -c1-300 | tail -8; wc -l < /tmp/q32_full.keep 2>/dev/null
date -u +%T; echo END
