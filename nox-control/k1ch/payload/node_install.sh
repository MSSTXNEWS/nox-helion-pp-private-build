#!/bin/bash
# user-space node для статических проверок дизайна (без apt, без правки системы)
set -u
D=/workspace/nox/tools/node
if [ -x $D/bin/node ]; then $D/bin/node -v; exit 0; fi
mkdir -p /workspace/nox/tools && cd /workspace/nox/tools || exit 1
V=v22.12.0
curl -fsSL --max-time 90 -o node.tar.xz https://nodejs.org/dist/$V/node-$V-linux-x64.tar.xz || { echo "curl rc=$?"; exit 2; }
curl -fsSL --max-time 30 -o SHASUMS256.txt https://nodejs.org/dist/$V/SHASUMS256.txt || { echo "sums rc=$?"; exit 3; }
want=$(grep " node-$V-linux-x64.tar.xz" SHASUMS256.txt | cut -d' ' -f1); got=$(sha256sum node.tar.xz | cut -d' ' -f1)
[ "$want" = "$got" ] || { echo "SHA MISMATCH $want $got"; rm -f node.tar.xz; exit 4; }
mkdir -p node && tar -xJf node.tar.xz -C node --strip-components=1 && rm -f node.tar.xz
ln -sf $D/bin/node /usr/local/bin/node 2>/dev/null
$D/bin/node -v; echo sha=$got
