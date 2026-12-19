#!/bin/bash
sed -n 1,125p /workspace/nox/organs/swarm/swarm_100ch_fabric.py | cut -c1-230
echo ===SH; sed -n 1,40p /workspace/nox/organs/swarm/safe_handlers.py | cut -c1-200
