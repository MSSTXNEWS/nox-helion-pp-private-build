#!/bin/bash
q(){ echo "== $1"; curl -s -m 15 "https://huggingface.co/api/models?search=$1&limit=6&sort=downloads&direction=-1" | python3 -c "
import sys,json
for m in json.load(sys.stdin): print(m['id'],m.get('gated'),m.get('downloads'),m.get('likes'))"; }
q Qwen3.8-27B; q Qwen3.8; q gemma-3-27b-it-qat; q chroma-gguf; q FLUX.1-schnell-gguf; q smart-turn; q gigaam
echo == license; curl -s -m 15 https://huggingface.co/api/models/pipecat-ai/smart-turn-v3 | python3 -c "import sys,json;d=json.load(sys.stdin);print(d.get('cardData',{}).get('license'),[s['rfilename'] for s in d.get('siblings',[])][:12])"
