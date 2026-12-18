#!/bin/bash
# Stage launch package on K1 (idempotent, no activation). Usage: go.sh stage
set -u; R=/workspace/nox; [ -e $R/channel/STOP ] && { echo STOP; exit 0; }
mkdir -p $R/launch $R/services; cp -f "$(dirname "$0")"/* $R/launch/ 2>/dev/null; chmod +x $R/launch/*.py $R/launch/*.sh
echo staged: $(ls $R/launch | tr '\n' ' ')
