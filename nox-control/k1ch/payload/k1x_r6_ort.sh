#!/bin/bash
N=/workspace/nox; V=$N/webserve/vendor/vad-web/dist; T=$(date +%s)
S=$N/state/k1x_dl/ort_$T; mkdir -p $S; cd $S || exit 1
tar czf $N/state/vad_web_backup_$T.tgz -C $N/webserve/vendor vad-web && echo backup $(sha256sum $N/state/vad_web_backup_$T.tgz | cut -c1-16)
nice -n 19 npm pack onnxruntime-web@1.22.0 2>&1 | tail -1
mkdir x && tar xzf onnxruntime-web-1.22.0.tgz -C x && ls x/package/dist | grep -E '^ort-wasm' 
cp -n x/package/dist/ort-wasm*.wasm x/package/dist/ort-wasm*.mjs $V/ 2>&1
cd $V && ls ort-wasm* ; (ls | grep -v SHA256SUMS | xargs sha256sum) > ../SHA256SUMS 2>/dev/null; ls ..
for f in $(ls $V | grep -E '^ort-wasm.*\.(wasm|mjs)$'); do curl -s -o /dev/null -w "$f %{http_code} %{content_type}\n" http://127.0.0.1:8081/vendor/vad-web/dist/$f; done
sha256sum $V/ort-wasm* | cut -c1-16,65-
