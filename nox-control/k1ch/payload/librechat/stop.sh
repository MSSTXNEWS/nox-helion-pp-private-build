#!/bin/bash
# Run by the owner in a server terminal. Stops only this trial's two processes.
D=/workspace/nox/staging/librechat
P=$(cat $D/run/app.pid 2>/dev/null)
if [ -n "$P" ] && [ "$(readlink /proc/$P/cwd)" = "$D/app" ]; then kill "$P" && echo "app stopped"; else echo "app not running"; fi
$D/mongo/mongod --shutdown --dbpath $D/data/db
