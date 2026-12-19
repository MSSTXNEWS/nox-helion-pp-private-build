#!/bin/bash
N=/workspace/nox; M=$N/models
echo "== find voice-tract"; find $N -maxdepth 4 -iname '*voice-tract*' -o -maxdepth 4 -iname 'voice_tract*' 2>/dev/null | head
echo "== models/voice"; for d in $M/voice/*; do echo "-- $d $(du -sh $d|cut -f1)"; ls $d | head -8; done
echo "== guard"; for d in $M/guard/*; do echo "-- $d $(du -sh $d|cut -f1)"; ls $d | head -10; grep -m3 -E '"(architectures|model_type|_name_or_path)"' $d/config.json 2>/dev/null; done
echo "== venvs"; ls $N/state | grep -i venv; ls -d $N/venv* $N/*/venv* 2>/dev/null
echo "== web_server"; find $N -name web_server.py -not -path '*/node_modules/*' 2>/dev/null | head; 
echo "== v7 voice"; grep -rn "v7/voice\|v7/subtitles" --include=*.py $N/web 2>/dev/null | head
echo "== registry"; find $N -name REGISTRY.json 2>/dev/null | head
echo "== ps web"; ps aux | grep -i nox_web | grep -v grep | head -3; supervisorctl status 2>&1 | grep -i -E 'web_server|voice|rag' | head
echo "== wav samples"; find $N -iname '*.wav' -size -2M 2>/dev/null | grep -i -E 'ru|test|sample' | head -8
echo "== py pkgs"; for v in $N/state/venv_pkg $N/state/venv_k1x_st; do echo $v; $v/bin/python -c "import importlib;[print(m, bool(importlib.util.find_spec(m))) for m in ['onnxruntime','onnx_asr','soundfile','numpy','torch','fastembed','model2vec','flashrank','transformers','faster_whisper','kokoro_onnx']]" 2>&1|tr '\n' ' '; echo; done
which espeak-ng ffmpeg sox 2>&1|head
