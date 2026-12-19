cat /workspace/nox/state/voice_smoke/guard_smoke.json 2>&1|head -c 3000; echo; tail -c 800 /workspace/nox/state/k1v_gsmoke1.txt; echo ==; cat /workspace/nox/state/voice_smoke/tts_smoke.json 2>&1|head -c 1500
echo == guard_svc; grep -n "models/guard" /workspace/nox/svc/pipeline/guard_svc.py | head; grep -n "Qwen3Guard\|deberta" /workspace/nox/svc/pipeline/guard_svc.py | head
