#!/bin/bash
N=/workspace/nox; V=$N/webserve/vendor/vad-web/dist; S=$N/state/k1x_dl/ort_$(date +%s); mkdir -p $S; cd $S
nice -n 19 curl -sfL -o o.tgz https://registry.npmjs.org/onnxruntime-web/-/onnxruntime-web-1.22.0.tgz; echo dl_rc=$? $(sha256sum o.tgz|cut -c1-16) $(stat -c%s o.tgz)
mkdir x; tar xzf o.tgz -C x; ls x/package/dist | grep -E '^ort-wasm'
cp x/package/dist/ort-wasm-simd-threaded.wasm x/package/dist/ort-wasm-simd-threaded.mjs $V/ 2>&1
cd $V; ls -la ort-wasm*; cmp $V/ort-wasm-simd-threaded.wasm $N/webserve/vendor/vad-web/ort/ort-wasm-simd-threaded.wasm && echo same_as_ort_dir
(sha256sum $(ls | grep -v SHA256SUMS)) > ../SHA256SUMS.new && cp ../SHA256SUMS ../SHA256SUMS.bak && mv ../SHA256SUMS.new ../SHA256SUMS; wc -l ../SHA256SUMS
for f in ort-wasm-simd-threaded.wasm ort-wasm-simd-threaded.mjs; do curl -s -o /dev/null -w "$f %{http_code} %{content_type}\n" http://127.0.0.1:8081/vendor/vad-web/dist/$f; done
sha256sum ort-wasm* | cut -c1-16,65-
