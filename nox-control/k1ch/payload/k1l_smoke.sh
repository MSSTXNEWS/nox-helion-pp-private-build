#!/bin/bash
# load-check (не инференс): по одному, CPU, без GPU
N=/workspace/nox; S=$N/state/k1l; M=$N/models; PY=$N/venv_pkg/bin/python3
nohup nice -n 19 ionice -c3 bash -c '
N='$N'; S='$S'; M='$M'; PY='$PY'; export CUDA_VISIBLE_DEVICES=""
rec(){ printf "%s\t%s\t%s\n" "$1" "$2" "$3" >> $S/smoke.tsv; }
st(){ n=$1; shift; out=$(timeout 250 $PY -I -c "$@" 2>&1 | tail -1 | cut -c1-200); rc=$?; case "$out" in OK*) rec $n PASS "$out";; *) rec $n FAIL "$out";; esac; }
SF="from safetensors import safe_open;import glob,sys
def chk(pat):
    n=0
    for f in glob.glob(pat,recursive=True):
        with safe_open(f,\"pt\") as g: n+=len(list(g.keys()))
    assert n>0; return n"
st sam2.1 "$SF
print(\"OK tensors\",chk(\"$M/vision/sam2.1-hiera-tiny/model.safetensors\"))"
st paddleocr-vl "$SF
import json;json.load(open(\"$M/vision/paddleocr-vl-1.6/config.json\"))
print(\"OK tensors\",chk(\"$M/vision/paddleocr-vl-1.6/model.safetensors\"))"
st birefnet "$SF
print(\"OK tensors\",chk(\"$M/vision/birefnet/model.safetensors\"))"
st ace-step "$SF
print(\"OK tensors\",chk(\"$M/audio/ace-step-1.5/**/*.safetensors\"))"
st qwen3-asr "$SF
print(\"OK tensors\",chk(\"$M/voice/qwen3-asr-1.7b/*.safetensors\"))"
st real-esrgan "import torch;d=torch.load(\"$M/vision/real-esrgan/RealESRGAN_x4.pth\",map_location=\"cpu\",weights_only=True);print(\"OK keys\",len(d))"
st demucs "import demucs,torch;d=torch.load(\"$M/audio/demucs/htdemucs_955717e8-8726e21a.th\",map_location=\"cpu\",weights_only=False);print(\"OK demucs\",demucs.__version__,type(d).__name__)"
st minicheck "import torch;d=torch.load(\"$M/spec/minicheck/pytorch_model.bin\",map_location=\"cpu\",weights_only=True);print(\"OK keys\",len(d))"
# coderankembed через llama-swap
r=$(curl -s -m 120 http://127.0.0.1:8290/v1/embeddings -H "Content-Type: application/json" -d "{\"model\":\"coderankembed\",\"input\":[\"def add(a,b): return a+b\"]}" | $PY -c "import sys,json;print(\"OK dims\",len(json.load(sys.stdin)[\"data\"][0][\"embedding\"]))" 2>&1 | tail -1); case "$r" in OK*) rec coderankembed PASS "$r";; *) rec coderankembed FAIL "$r";; esac
# restic/gitleaks
cd $N/bin_l; bunzip2 -kf restic_*.bz2 2>/dev/null; mv -f restic_0.20.0_linux_amd64 restic 2>/dev/null; tar xzf gitleaks_*.tar.gz gitleaks 2>/dev/null; chmod +x restic gitleaks
for b in restic gitleaks; do v=$(./$b version 2>&1 | head -1 | cut -c1-80); [ -z "$v" ] && v=$(./$b --version 2>&1 | head -1); case "$v" in *[0-9].[0-9]*) rec $b PASS "$v";; *) rec $b FAIL "$v";; esac; done
echo done > $S/smoke_done
' > $S/smoke.log 2>&1 &
echo started
