#!/bin/sh
# Removes everything this package installed. Never touches weights/services.
ACCEL=${ACCEL:-/workspace/nox/accel}
[ -f $ACCEL/run/llama-swap.pid ] && kill "$(cat $ACCEL/run/llama-swap.pid)" 2>/dev/null
rm -rf $ACCEL/venv $ACCEL/bin/llama-swap $ACCEL/run $ACCEL/nox_codec $ACCEL/nox_swap_policy $ACCEL/nox_prefix_cache $ACCEL/ingest $ACCEL/configs $ACCEL/tests
echo rolled back
