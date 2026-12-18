#!/bin/sh
# Wrapper: start/stop llama-swap on its OWN port (default 8290) with generated config. Does not touch supervisor or :8104-:8200.
# usage: run_swap.sh start|stop|status   (env: ACCEL=/workspace/nox/accel PORT=8290)
ACCEL=${ACCEL:-/workspace/nox/accel}; PORT=${PORT:-8290}; PID=$ACCEL/run/llama-swap.pid
[ -e /workspace/nox/channel/STOP ] && { echo STOP; exit 0; }
case "$1" in
 start) [ -x $ACCEL/bin/llama-swap ] || { echo "no binary"; exit 1; }
   [ -f $ACCEL/configs/llama-swap.yaml ] || { echo "no config (generate with: python -m nox_swap_policy.cli)"; exit 1; }
   mkdir -p $ACCEL/run; nohup $ACCEL/bin/llama-swap -config $ACCEL/configs/llama-swap.yaml -listen 127.0.0.1:$PORT >$ACCEL/run/swap.log 2>&1 & echo $! >$PID; echo started $!;;
 stop) [ -f $PID ] && kill "$(cat $PID)" && rm -f $PID && echo stopped;;
 status) [ -f $PID ] && kill -0 "$(cat $PID)" 2>/dev/null && echo running || echo down;;
 *) echo usage; exit 2;;
esac
