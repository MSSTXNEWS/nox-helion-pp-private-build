#!/bin/bash
cd /workspace/nox
now=$(date +%s)
f(){ for p in "$@"; do if [ -e "$p" ]; then echo -n "OK:$p($(stat -c %s "$p" 2>/dev/null)b,$(( (now-$(stat -c %Y "$p"))/60 ))m) "; else echo -n "NO:$p "; fi; done; echo; }
port(){ for p in "$@"; do (timeout 1 bash -c "echo >/dev/tcp/127.0.0.1/$p" 2>/dev/null && echo -n "$p:up ") || echo -n "$p:down "; done; echo; }
sv(){ supervisorctl status "$@" 2>&1 | awk '{printf "%s=%s ",$1,$2}'; echo; }
echo EL01; sv nox_drive_channel nox_control_poll; f NOX_CHANNEL_30S.txt channel/NOX_CHANNEL_30S.txt channel/hb.json
echo EL02; sv nox_svc_life nox_svc_advisor_scan nox_svc_selfheal nox_svc_selfimprove; echo "hb files: $(ls state/selfheal/hb_*.json 2>/dev/null|wc -l)"; ls services/nox_svc 2>/dev/null | tr '\n' ' '; echo
echo EL04; ls state/omni/backups 2>/dev/null | tail -3 | tr '\n' ' '; f /etc/cron.d/nox_seed_backup
echo EL05; f organs/*/code64_bus.py organs/*/omni_governor.py organs/*/omni_swarm_10k.py organs/*/proactive_mind.py organs/*/atelier_and_lexicon.py organs/*/canon_self_assembler.py state/mind/omni_v3_receipt.json
echo EL06; f state/omni/governor_live.json channel/chat_active.lock state/mind/honest_measure_sv.json
echo EL07; f state/omni/swarm_10k_status.json state/omni/omni_swarm_10k.sqlite
echo EL08; f state/task_admin/registry.json state/proposals/canon_gap/cards.jsonl state/proposals/contracts/drafts.jsonl
echo EL09; f proxy/config.olympus.candidate.yaml ops/olympus/olympus_gateway.py proxy/config.yaml; port 8200 8300
echo EL10; f models/judge models/svod; ls models/judge models/svod 2>/dev/null | head -8 | tr '\n' ' '; echo; f state/mind/consilium_flag.json
echo EL11; (curl -s -m 3 http://127.0.0.1:8290/v1/models | python3 -c "import sys,json;print([m['id'] for m in json.load(sys.stdin)['data']])" 2>&1|cut -c1-200); ls models/cascade17/EXTRA models/cascade17/SEARCH 2>/dev/null | head -6 | tr '\n' ' '; echo
echo EL12; f services/nox_svc/life.py organs/mind/proactive_mind.py organs/*/venom_core.py state/goals_seed.json state/mind/goals_seed.json; tail -c 300 state/life/life.log 2>/dev/null | tr '\n' ' '; echo
echo EL13; f soul_memfs/SOUL.md soul_memfs/PERSONALITY_GENOME.json soul_memfs/daily state/mind/prediction_ledger.jsonl state/mind/sleep_report_latest.md
echo EL14; f ops/darwin/openevolve_nox.yaml eval/blind_holdout; stat -c %a eval/blind_holdout 2>/dev/null
echo EL15; echo "quarantine files: $(ls tools/mcp_quarantine 2>/dev/null|wc -l)"
echo EL16; port 8500; f state/atelier/atelier_gallery.sqlite atelier_gallery.sqlite studios_registry.json bin/sd
echo EL17; port 8115 18220; f lexicon.sqlite state/lexicon.sqlite features/voice/voice.py; (curl -s -m 3 -o /dev/null -w "lexicon_http=%{http_code}\n" http://127.0.0.1:8115/v7/lexicon)
echo EL18; port 8081 8091 18091; f web_etalon_work state/ui_evolution_queue.jsonl features/web/nox-viz.js
echo EL19; f organs/vision/spatial_world_graph.py state/world_objects.sqlite
echo EL20; ls models | tr '\n' ' '; echo; find models -maxdepth 3 -iname '*qwen3.8*' -o -maxdepth 3 -iname '*gemma-3-27b*' 2>/dev/null | head -4
echo EL21; f organs/*/predator_radar.py state/trophies.jsonl state/unhold/OWNER_QUEUE.md; wc -l state/unhold/OWNER_QUEUE.md 2>/dev/null
