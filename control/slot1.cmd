cd /workspace/nox && bash control_repo/deploy/nox_bringup.sh 2>&1 | tail -n 25; echo '=== bringup_report.json ==='; cat state/bringup_report.json
