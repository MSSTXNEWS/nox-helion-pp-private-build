#!/bin/bash
D=/workspace/nox/models/_k1x_incoming2/TEN-framework__ten-vad
ls $D | head -20; for f in $D/LICENSE* $D/README.md; do [ -f $f ] && { echo "== $f"; grep -n -i -B1 -A6 "licen" $f | head -30 | cut -c1-200; }; done
find $D -name "*.onnx" -o -name "*.so" | head -5 | xargs -r ls -la | awk '{print $5,$9}'
