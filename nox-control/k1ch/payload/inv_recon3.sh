#!/bin/bash
cd /workspace/nox
echo "== swarm engines"; wc -l organs/swarm/swarm_247_engine.py organs/swarm/swarm_100ch_fabric.py; ls organs/swarm | head -20 | tr '\n' ' '; echo
for f in organs/swarm/swarm_247_engine.py organs/swarm/swarm_100ch_fabric.py; do echo "-- $f"; grep -nE 'WORKERS|workers|environ|getenv|NPROC|cpu_count|load|STOP|chat_active|yield|\.json|thread' $f | head -28 | cut -c1-170; done
echo "== chat_active"; cat state/chat_active.json; echo; ls -la --time-style=+%F_%T state/chat_active.json state/swarm 2>&1 | head -20 | cut -c1-140
echo "== proxy"; ls proxy | head -15 | tr '\n' ' '; echo; ls -la --time-style=+%T proxy/*.log logs/litellm* 2>/dev/null | head -5; grep -rl chat_active proxy/*.py proxy/*.yaml 2>/dev/null | head
echo "== selfheal"; head -30 ops/selfheal/nox_selfheal.py | cut -c1-160; grep -n 'selfheal.off\|sys.exit\|SIGTERM' ops/selfheal/nox_selfheal.py | head; grep -iE 'stop|exit|off|manual' logs/nox_selfheal.log | tail -5 | cut -c1-200; ls -la --time-style=+%F_%T logs/nox_selfheal.log state/selfheal.off
echo "== mm"; tail -5 agent/out/nox_model_manager.log | cut -c1-250; tail -3 agent/out/nox_model_manager.err | cut -c1-250
echo "== swapcfg"; grep -nE 'ttl|^  [a-z0-9_-]+:|groups|swap:|exclusive|persistent' config/llama-swap-canon-v6.yaml | head -40 | cut -c1-140
echo "== registry patch"; find /workspace/nox/state /workspace/nox/swap /workspace/nox/features /workspace/nox/ops -maxdepth 3 -name '*registry*patch*' 2>/dev/null | head; python3 -c "
import json;d=json.load(open('features/REGISTRY.json'));print(type(d).__name__,list(d)[:6] if isinstance(d,dict) else len(d))" 
echo "== pip dry"; /workspace/nox/venv_pkg/bin/pip download --no-deps -d /tmp/pd msgspec==0.23.0 zstandard==0.26.0 uvloop==0.24.0 hypothesis==6.177.1 nvidia-ml-py==13.620.70 py-spy==0.4.4 gepa==0.1.4 json-repair==0.64.10 2>&1 | tail -8 | cut -c1-200; df -h /tmp | tail -1
