cd /workspace/nox && python3 control_repo/deploy/razum/brain_boot.py && cat state/nox_topology.json; echo; curl -s -m 5 localhost:8790/absorb; echo
