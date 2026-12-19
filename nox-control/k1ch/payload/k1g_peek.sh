#!/bin/bash
cat /workspace/nox/state/k1g/flux_sha256.txt
ls -la /workspace/nox/bin_l/sd_k1l/ 2>&1 | head; /workspace/nox/bin_l/sd_k1l/sd-server --help 2>&1 | head -40 | cut -c1-160
ls /workspace/nox/models/vision /workspace/nox/models/audio 2>&1 | head -40
