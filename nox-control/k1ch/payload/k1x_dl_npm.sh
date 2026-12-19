#!/bin/bash
N=/workspace/nox; D=$N/state/k1x_dl; W=$N/pkg_web; mkdir -p $D $W
export PATH=$N/tools/node/bin:$PATH
cat > $D/npm_list.txt <<'L'
sortablejs
tabulator-tables
notyf
plyr
@uppy/core
kbar
cmdk
@jsonforms/core
lightweight-charts
d3
konva
fabric
hls.js
howler
dashjs
vidstack
@formkit/auto-animate
embla-carousel
swiper
gsap
lottie-web
@pixiv/three-vrm
pixi.js
tone
meyda
@ffmpeg/ffmpeg
@ffmpeg/util
@ffmpeg/core
pdf-lib
@mozilla/readability
markdown-it
xterm
@xyflow/system
graphology
sigma
dagre
d3-sankey
uplot
tweakpane
canvas-confetti
chrono-node
@orama/orama
peerjs
yjs
y-webrtc
broadcast-channel
maplibre-gl
pmtiles
globe.gl
reveal.js
detect-gpu
stats-gl
workbox-build
@ricky0123/vad-web@0.0.31
onnxruntime-web
mermaid
echarts
katex
marked
dompurify
cytoscape
svg-pan-zoom
markmap-lib
@hpcc-js/wasm
highlight.js
L
nohup nice -n 19 ionice -c3 bash -c '
export PATH='$N'/tools/node/bin:$PATH; W='$W'; D='$D'
cd $W
one(){ p="$1"; cd '$W'; out=$(npm pack "$p" --silent 2>&1 | tail -1); f=$(ls -t *.tgz 2>/dev/null | head -1)
  meta=$(npm view "$p" version license --json 2>/dev/null | tr -d "\n " | cut -c1-100)
  printf "%s\t%s\t%s\n" "$p" "$out" "$meta" >> '$D'/npm_receipts.tsv; }
export -f one
cat $D/npm_list.txt | xargs -P 16 -I{} bash -c "one {}"
sha256sum $W/*.tgz > $D/npm_sha256.txt; ls $W/*.tgz | wc -l > $D/npm_count; echo done > $D/npm_done
' > $D/npm_run.log 2>&1 &
echo started
