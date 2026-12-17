#!/bin/bash
# K1 Jupyter terminal: curl -fsSL <raw url of this file> | bash -s <commit-sha>
set -e
SHA=${1:?need commit sha}
R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/$SHA/nox-control/k1ch
D=/workspace/nox/channel_src; mkdir -p $D; cd $D
for f in nox_drive_channel.py install_k1_channel.sh NOX_DRIVE_CHANNEL_SKILL.md; do curl -fsSL "$R/$f" -o $f; done
bash install_k1_channel.sh
