#!/bin/bash
# LibreChat trial: install deps and build the client, inside staging only
set -uo pipefail
D=/workspace/nox/staging/librechat
[ "${CLEAN:-}" = 1 ] || exec env -i CLEAN=1 HOME=$D/home PATH=$D/node/bin:/usr/bin:/bin bash "$0"
export npm_config_cache=$D/home/npm-cache HUSKY=0 SCARF_ANALYTICS=false PUPPETEER_SKIP_DOWNLOAD=1 PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 CYPRESS_INSTALL_BINARY=0
step(){ echo "== $(date +%T) $1 avail_GiB=$(df -BG --output=avail /workspace | tail -1 | tr -dc 0-9)"; }
need(){ a=$(df -BM --output=avail /workspace | tail -1 | tr -dc 0-9); [ $a -ge $1 ] || { echo "ABORT low disk ${a}MiB < $1"; exit 3; }; }
cd $D/app || exit 1
need 27300; step ci
nice -n 19 ionice -c3 npm ci --no-audit --no-fund || { echo "ABORT ci"; exit 1; }
rm -rf $D/home/npm-cache; need 23900; step build
NODE_OPTIONS=--max-old-space-size=4096 nice -n 19 npm run frontend || { echo "ABORT build"; exit 1; }
step prune
nice -n 19 npm prune --omit=dev --no-audit --no-fund
rm -rf $D/home/npm-cache; du -sh $D $D/app; step DONE
