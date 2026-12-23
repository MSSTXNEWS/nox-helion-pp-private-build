#!/bin/bash
# LibreChat trial: download official releases into staging only
set -euo pipefail
D=/workspace/nox/staging/librechat
mkdir -p $D/{dl,app,node,mongo,home,logs,run,data/db}; chmod 700 $D $D/data $D/run; cd $D/dl
NV=v24.24.0; NF=node-$NV-linux-x64.tar.xz
[ -f $NF ] || curl -fsSL -o $NF https://nodejs.org/dist/$NV/$NF
curl -fsSL https://nodejs.org/dist/$NV/SHASUMS256.txt | grep " $NF\$" | sha256sum -c -
MF=mongodb-linux-x86_64-ubuntu2204-8.0.40.tgz
[ -f $MF ] || curl -fsSL -o $MF https://fastdl.mongodb.org/linux/$MF
echo "c2ae5e16cecb334833ba4bd476fbad3e1b12c5bf2015fe0ce1328aed3364910d  $MF" | sha256sum -c -
[ -f lc.tgz ] || curl -fsSL -o lc.tgz https://github.com/LibreChat-AI/LibreChat/archive/refs/tags/v0.8.9.tar.gz
sha256sum lc.tgz; du -h *
[ -x $D/node/bin/node ] || tar -xJf $NF -C $D/node --strip-components=1
[ -x $D/mongo/mongod ] || tar -xzf $MF -C $D/mongo --strip-components=2 --wildcards '*/bin/mongod'
[ -f $D/app/package.json ] || tar -xzf lc.tgz -C $D/app --strip-components=1
rm -f $NF $MF lc.tgz
$D/node/bin/node -v; $D/mongo/mongod --version | head -2
du -sh $D/*; df -h /workspace | tail -1
cd $D/app; grep -nE '^version|^interface|marketplace|allowedAddresses|allowedDomains|tokenConfig|contextCost|balance' librechat.example.yaml | head -50
grep -rnE 'REACT_APP_THEME' --include=*.ts* --include=*.js client/src client/vite.config.ts .env.example 2>/dev/null | head; grep -n 'surface-primary:\|--presentation:\|--header-primary:' client/src/style.css | head
