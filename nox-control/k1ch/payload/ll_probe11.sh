#!/bin/bash
# live_loop: разведка 11, только чтение
C=/workspace/nox/config/llama-swap-canon-v7.yaml
grep -nE "^ {2}[A-Za-z0-9._-]+:|^[a-zA-Z]|-m |ngl|--model|ttl|aliases|name:|description|CUDA" $C | cut -c1-210 | head -60
grep -niE "flint" $C | head -5 | cut -c1-200
ls /workspace/nox/models 2>/dev/null | head; ls -d /workspace/nox/models/*/* 2>/dev/null | grep -i flint | head
echo "== running 8290: $(curl -s -m 5 http://127.0.0.1:8290/running | head -c 400)"
echo "slots 8104: $(curl -s -m 5 http://127.0.0.1:8104/slots | head -c 200)"; echo; echo "slots 8111: $(curl -s -m 5 http://127.0.0.1:8111/slots | head -c 200)"
nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
python3 - <<'PY'
import ctypes,platform; l=ctypes.CDLL(None,use_errno=True); print(platform.machine(),"nnp",l.prctl(38,1,0,0,0),"seccomp_get",l.prctl(21,0,0,0,0))
PY
