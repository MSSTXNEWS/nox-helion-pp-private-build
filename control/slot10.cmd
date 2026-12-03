# slot10: обратный канал — сервер выкладывает отчёты на гитхаб (ветка server-reports) каждые 60с
RR=/workspace/nox/reports_repo
REPO=https://github.com/MSSTXNEWS/nox-helion-pp-private-build
if [ ! -d "$RR/.git" ]; then rm -rf "$RR"; git clone --depth 1 -b ops-activate "$REPO" "$RR" 2>&1 | tail -1; fi
cat > /workspace/nox/ops/push_reports.sh <<'SH'
#!/bin/bash
RR=/workspace/nox/reports_repo; R=/workspace/nox
cd "$RR" || exit 0
while true; do
  mkdir -p reports
  cp -r "$R"/control_reports/* reports/ 2>/dev/null
  cp "$R"/state/nox_work.json "$R"/state/disk_registry.json "$R"/state/soznanie.json reports/ 2>/dev/null
  tail -60 "$R"/agent/out/dl_daemon.log > reports/dl_daemon.log 2>/dev/null
  df -h /workspace | tail -1 > reports/_disk.txt 2>/dev/null
  nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader > reports/_gpu.txt 2>/dev/null
  curl -s -m 8 http://127.0.0.1:8200/v1/models > reports/_swap.json 2>/dev/null
  supervisorctl status > reports/_services.txt 2>/dev/null
  git add -A reports 2>/dev/null
  git -c user.email=nox@local -c user.name=nox commit -m "server reports $(date +%s)" >/dev/null 2>&1
  git push "$REPO" HEAD:server-reports -f >/dev/null 2>&1 || git push origin HEAD:server-reports -f >/dev/null 2>&1
  sleep 60
done
SH
chmod +x /workspace/nox/ops/push_reports.sh
pkill -f push_reports.sh 2>/dev/null; sleep 1
# синхронная первая публикация — чтобы в отчёте было видно, проходит ли push с сервера
cd /workspace/nox/reports_repo 2>/dev/null && { mkdir -p reports; cp -r /workspace/nox/control_reports/* reports/ 2>/dev/null; echo "probe $(date -u +%FT%TZ)" > reports/_probe.txt; git add -A reports 2>/dev/null; git -c user.email=nox@local -c user.name=nox commit -m "probe" >/dev/null 2>&1; PR=$(git push "$REPO" HEAD:server-reports -f 2>&1 | tail -3); echo "PUSH-RESULT >>> $PR <<<"; }
nohup bash /workspace/nox/ops/push_reports.sh > /workspace/nox/agent/out/push_reports.log 2>&1 &
echo "report-pusher PID $! -> ветка server-reports"
