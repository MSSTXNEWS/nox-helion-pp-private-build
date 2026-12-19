#!/bin/bash
N=/workspace/nox/state/k1x_build/node; mkdir -p $N; cd $N
[ -x $N/bin/node ] || { nice -n 19 curl -sfL -o n.txz https://nodejs.org/dist/v22.12.0/node-v22.12.0-linux-x64.tar.xz; echo dl_rc=$? $(sha256sum n.txz|cut -c1-16); tar xJf n.txz --strip-components=1 && rm n.txz; }
$N/bin/node -v; $N/bin/npm -v
