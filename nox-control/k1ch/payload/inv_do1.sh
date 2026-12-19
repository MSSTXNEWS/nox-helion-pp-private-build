#!/bin/bash
cd /workspace/nox; P=/workspace/nox/venv_pkg/bin; B=/workspace/nox/swap/conf_backup; mkdir -p $B state/omni
L=/workspace/nox/state/lanes_repo/nox-control/k1ch/payload
echo "### pkgs (по одному)"
for s in msgspec==0.23.0 uvloop==0.24.0 nvidia-ml-py==13.620.70 gepa==0.1.4 json-repair==0.64.10 hypothesis zstandard; do
  nice -n 19 ionice -c3 timeout 120 $P/pip install -q --no-input $s >/tmp/pip_one.log 2>&1; echo "$s rc=$? $(tail -1 /tmp/pip_one.log|cut -c1-120)"; done
$P/pip list 2>/dev/null | grep -iE '^(msgspec|uvloop|hypothesis|nvidia-ml-py|py-spy|gepa|json.repair|zstandard) '
$P/python -c "import msgspec,uvloop,pynvml,zstandard,json_repair,hypothesis,gepa;pynvml.nvmlInit();print('import_ok nvml_dev',pynvml.nvmlDeviceGetCount())" 2>&1|tail -2
echo "### nats sha"; sha256sum pkg/002_nats-server/*.tar.gz | cut -c1-70
echo "### governor"
mkdir -p ops/governor; cp $L/gov_live.py ops/governor/gov_live.py; sha256sum ops/governor/gov_live.py | cut -c1-20
[ -f config/governor_live.json ] || echo '{"target_pct":90.0,"ceiling_pct":95.0,"cycle_s":5,"chat_window_s":12,"temp_ladder_c":[78,82,85],"min_vram_gib":3.0,"min_ram_gib":10.0,"min_ssd_gib":22.0,"window_s":600}' > config/governor_live.json
cat > /etc/supervisor/conf.d/nox_governor_live.conf <<'C'
[program:nox_governor_live]
command=/usr/bin/nice -n 19 /usr/bin/ionice -c3 /usr/bin/python3 -u /workspace/nox/ops/governor/gov_live.py
directory=/workspace/nox
autostart=true
autorestart=true
startsecs=3
stopasgroup=true
killasgroup=true
stdout_logfile=/workspace/nox/logs/nox_governor_live.log
stdout_logfile_maxbytes=5MB
stdout_logfile_backups=2
redirect_stderr=true
; откат: supervisorctl stop nox_governor_live && rm /etc/supervisor/conf.d/nox_governor_live.conf && supervisorctl reread && supervisorctl update nox_governor_live
C
supervisorctl reread 2>&1 | tail -2; supervisorctl update nox_governor_live 2>&1 | tail -2; sleep 8
supervisorctl status nox_governor_live; cat state/omni/governor_live.json | cut -c1-900
echo "### llama-swap ttl 120->30"
cp config/llama-swap-canon-v6.yaml $B/llama-swap-canon-v6.yaml.bak_$(date +%s); sed -i 's/^\(\s*\)ttl: 120$/\1ttl: 30/' config/llama-swap-canon-v6.yaml; grep -c 'ttl: 30' config/llama-swap-canon-v6.yaml
supervisorctl restart nox_llama_swap 2>&1|tail -1; sleep 4; curl -s -m 5 localhost:8290/v1/models | head -c 150; echo
