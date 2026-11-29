echo "K1: kill_t"
export RUNNER_TRACKING_ID=""
pkill -f q32f_t.py; pkill -f q32g_t.py; pkill -f q32e_t.py; pkill -f q32f_dep; pkill -f q32g_dep; pkill -f /tmp/ab33/job.sh; pkill -f /tmp/ab/job.sh; sleep 1
echo "left: $(pgrep -fa 'q32._t.py|q32f_dep|ab3?3?/job.sh' | wc -l)"; md5sum < /workspace/nox/web/pkg/server/chat_core.py | cut -c1-32
echo END
