#!/bin/bash
N=/workspace/nox; D=$N/models/vision/paddleocr-vl-1.6
cp -n $D/config.json $D/config.json.bak_k1l
curl -sfL -o /tmp/k1l_pcfg.json https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.6/resolve/main/config.json && python3 -c "import json;json.load(open('/tmp/k1l_pcfg.json'));print('fresh json ok')" && cp /tmp/k1l_pcfg.json $D/config.json; rm -f /tmp/k1l_pcfg.json
sha256sum $D/config.json | cut -c1-16
# остальные мелкие файлы пакетов моих каталогов: проверка json
for f in $D/*.json $N/models/vision/birefnet/*.json $N/models/spec/minicheck/*.json $N/models/voice/qwen3-asr-1.7b/*.json; do python3 -c "import json,sys;json.load(open('$f'))" 2>/dev/null || echo "BAD_JSON $f"; done
head -3 $N/svc_l/uptime-kuma/LICENSE | cut -c1-60
S=$N/state/k1l; PY=$N/venv_pkg/bin/python3
$PY -I -c "
from safetensors import safe_open
with safe_open('$D/model.safetensors','pt') as g: print('OK paddle tensors',len(list(g.keys())))
import json;json.load(open('$D/config.json'));print('OK config')" 2>&1 | tail -2 | tee /tmp/k1l_pd.txt
grep -q "OK config" /tmp/k1l_pd.txt && { grep -v '^paddleocr-vl' $S/smoke.tsv > $S/smoke.tsv.new; printf 'paddleocr-vl\tPASS\tOK tensors+config (config.json перекачан, бэкап .bak_k1l)\n' >> $S/smoke.tsv.new; mv $S/smoke.tsv.new $S/smoke.tsv; }
python3 $N/state/lanes_repo/nox-control/k1ch/payload/k1l_reg.py
python3 -c "import json;d=json.load(open('$N/features/REGISTRY.json'));print(len(d['entries']),[e['name'] for e in d['entries'] if e.get('by')=='k1l'])"
