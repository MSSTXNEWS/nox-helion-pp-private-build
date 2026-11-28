echo "K1: ab_stop"
export RUNNER_TRACKING_ID=""
pkill -f /tmp/ab33/job.sh; pkill -f /tmp/ab/job.sh; sleep 1
echo "jobs: $(pgrep -f 'ab33?/job.sh' | wc -l)"
echo END
