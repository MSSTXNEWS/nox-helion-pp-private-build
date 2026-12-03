#!/bin/bash
# stream_loader <name> — качает stream-модель в /dev/shm (RAM), печатает путь к gguf; после — удалить вручную/по TTL
N="$1"; R=/workspace/nox; MAP="$R/deploy/model_map.json"; [ -f "$MAP" ]||MAP="$R/state/model_map.json"
SHM=/dev/shm/nox/$N; mkdir -p "$SHM"
read REPO INC < <(python3 -c "import json,sys;d=[e for e in json.load(open('$MAP')) if e['name']=='$N'];print((d[0]['repo'], d[0].get('include','')) if d else ('',''))" | tr -d "(),'")
[ -z "$REPO" ] && { echo "нет в карте: $N" >&2; exit 1; }
if ! ls "$SHM"/*.gguf >/dev/null 2>&1; then
  echo "поток в RAM: $REPO -> $SHM" >&2
  HF_HUB_ENABLE_HF_TRANSFER=1 $R/venv/bin/python -c "from huggingface_hub import snapshot_download;snapshot_download(repo_id='$REPO',allow_patterns=['$INC'] if '$INC' else None,local_dir='$SHM')" >&2
fi
ls "$SHM"/*.gguf 2>/dev/null | head -1
