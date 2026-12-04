# slot439: (1) refetch-манифест для cold-совета glm-47 + opus-35b (НИЧЕГО не удаляет); (2) диагностика CPU-ролей :8301-8309 (read-only)
cd /workspace/nox || exit 0
T=control_repo/tools/nox_refetch.py
[ -f "$T" ] || { echo "HOLD: нет $T (git pull control_repo)"; exit 0; }
python3 -m py_compile "$T" || exit 0
echo "== MANIFEST"; timeout 800 python3 -I "$T" build glm-47 opus-35b 2>&1 | cut -c1-300 | tail -20
echo "== CPU-роли: слушатели"; ss -ltnp 2>/dev/null | grep -E ':830[1-9]\b' | cut -c1-160
echo "== CPU-роли: процессы"; ps -eo pid,etimes,rss,args | grep -E '[l]lama-server.*--port 830|[o]nnx.*830|830[1-9]' | cut -c1-230 | head -12
echo "== health-варианты"; for p in 8301 8302 8303 8304 8305 8306 8307 8308 8309; do printf "%s:" $p; for pa in /health /v1/models /; do printf " %s=%s" $pa "$(curl -s -m 3 -o /dev/null -w '%{http_code}' http://127.0.0.1:$p$pa)"; done; echo; done
echo "== supervisor CPU-сервисы"; supervisorctl status 2>/dev/null | grep -i -E 'role|cpu|serve|830|embed|rerank|llama' | head -15
echo "== логи ролей"; ls -t logs 2>/dev/null | grep -i -E 'serve|role|830|load_all' | head -5; tail -n 12 logs/load_all_models.txt 2>/dev/null | cut -c1-220
echo "== lsof council"; lsof +D models/big/council 2>/dev/null | head -5; echo "lsof_done"
