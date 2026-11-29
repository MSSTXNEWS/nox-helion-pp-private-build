echo "K1: flag_slotauto_off"
export RUNNER_TRACKING_ID=""
touch /workspace/nox/state/chat_slotauto.off; ls -la /workspace/nox/state/chat_slotauto.off | awk '{print $9}'
echo END
