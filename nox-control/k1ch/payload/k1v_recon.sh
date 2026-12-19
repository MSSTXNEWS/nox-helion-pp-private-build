#!/bin/bash
# k1v recon: read-only
M=/workspace/nox/models
echo "== incoming2"; ls -la $M/_k1x_incoming2 2>&1 | head -30
for d in $M/_k1x_incoming2/*; do echo "-- $d"; du -sh "$d" 2>/dev/null; ls "$d" | head -15; done
echo "== voice-tract"; ls -la /workspace/nox/voice-tract 2>&1 | head; ls /workspace/nox/voice-tract/adapters 2>&1|head -20
echo "== models/voice"; ls $M/voice 2>&1 | head
echo "== guard"; du -sh $M/guard 2>&1; ls $M/guard | head -40
echo "== mx"; ls $M/mx | head -30
echo "== whisper.cpp"; ls /workspace/nox/state/k1x_build | head -20
df -h /workspace | tail -1; free -g | head -2; nvidia-smi --query-gpu=memory.used,memory.total --format=csv
