#!/bin/bash
N=/workspace/nox; D=$N/state/k1x_build
df -BG $N | tail -1 | awk '{print "free",$4}'
echo "== top consumers"; timeout 150 nice -n 19 ionice -c3 du -xm --max-depth=2 $N 2>/dev/null | sort -rn | sed -n 2,17p
echo "== L dirs MB"; for d in $N/build_k1x/ik_llama.cpp $N/build_k1x/ik_llama.cpp/build_l $N/build_k1x/sd.cpp $N/build_k1x/sd.cpp/build_l $N/state/k1l/venv_cmake $N/bin_l $N/svc_l $N/pkg_l $N/venv_openhands $N/models/audio/ace-step-1.5 $N/models/audio/demucs $N/models/vision/sam2.1-hiera-tiny $N/models/vision/paddleocr-vl-1.6 $N/models/vision/birefnet $N/models/vision/real-esrgan $N/models/spec/minicheck $N/models/voice/qwen3-asr-1.7b $N/models/flux/qwen-image-edit; do [ -e $d ] && echo "$(du -sm $d 2>/dev/null | cut -f1) $d"; done
echo "== build status"; cat $D/ik_l.status $D/sd_l.status 2>/dev/null; tail -1 $D/ik_l.log | cut -c1-100; tail -1 $D/sd_l.log 2>/dev/null | cut -c1-100
pgrep -af "k1l_hfdl|ninja|cmake|pip install|npm" | cut -c1-110 | head
