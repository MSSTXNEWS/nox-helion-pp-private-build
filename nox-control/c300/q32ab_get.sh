echo "K1: q32ab_get"
export RUNNER_TRACKING_ID=""
cat /tmp/ab/res.txt 2>/dev/null | tail -20; pgrep -f /tmp/ab/job.sh >/dev/null && echo JOB_RUNNING || echo JOB_NOT_RUNNING; tail -3 /tmp/ab/job.out 2>/dev/null
echo END
