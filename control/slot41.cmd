# slot41: итог по каналам — channels.txt + all_up.txt (читать через PC-мост).
cd /workspace/nox || exit 0
supervisorctl status 2>&1 | grep -E 'nox_channels|nox_control_poll|nox_bringup_watch'
cat control_reports/channels.txt 2>/dev/null | head -30 || echo "channels.txt ещё нет"
echo ---; head -12 control_reports/all_up.txt 2>/dev/null || echo "all_up.txt ещё собирается"
