#!/bin/bash
N=/workspace/nox; F=$N/state/audit_live/disc2.txt; exec >$F 2>&1
C=$N/config/llama-swap-canon-v6.yaml; echo "## canon-v6 ttl"; grep -n "^  [a-zA-Z0-9_.:-]*:\s*$\|ttl\|^models\|^healthCheck\|^logLevel\|metrics" $C | head -60 | cut -c1-120
grep -h "program:nox_llama_swap" -A12 /etc/supervisor/conf.d/*.conf | grep -i "logfile" ; 
echo "## governor"; grep -h "program:nox_governor_live" -A4 /etc/supervisor/conf.d/*.conf | cut -c1-220
echo "## sender of SIGTERM mm"; grep -rIn "nox_model_manager" /etc/cron* /var/spool/cron $N/ops $N/agent/nox_ops $N/organs/channels $N/bin --include=* -s 2>/dev/null | grep -v "\.pyc\|\.log:" | grep -i "stop\|kill\|restart" | head -10 | cut -c1-220
echo "## task_admin"; ls $N/state/task_admin | head -20; python3 - <<'P'
import json
for f in ("/workspace/nox/state/task_admin/registry.json","/workspace/nox/state/proposals/contracts/canon_gap_auto_remaining.jsonl"):
    try:
        t=open(f).read(); print(f,len(t))
        if f.endswith("json"):
            d=json.loads(t); print(type(d).__name__, list(d)[:8] if isinstance(d,dict) else len(d))
            if isinstance(d,dict):
                for k,v in list(d.items())[:6]: print(k,type(v).__name__,(len(v) if hasattr(v,'__len__') else v))
        else: print(t.splitlines()[0][:300], len(t.splitlines()))
    except Exception as e: print(f,"ERR",e)
P
echo "## function_registry"; find $N -maxdepth 4 -name 'function_registry*.json' -not -path '*/venv*' 2>/dev/null | head -3
echo "## promoter"; head -c 400 $N/state/swarm/promoter_status.json; tail -n 2 $N/state/swarm/promoter_ledger.jsonl | cut -c1-300; ls $N/state/autopilot $N/state/autopilot/reports 2>&1 | head
echo "## scaler"; python3 -c "
import json;d=json.load(open('$N/state/nox_subagents/scaler.status.json'));print(d.get('why'),d.get('desired'),d['utilization_control'].get('ready_work'),d['utilization_control'].get('cpu_usage_pct'),d['utilization_control'].get('gpu_usage_pct'))"
echo "## web events"; grep -rIl "selfimprove\|self_improve" $N/webserve $N/ops/nox_web8080.py -s 2>/dev/null | head -3
