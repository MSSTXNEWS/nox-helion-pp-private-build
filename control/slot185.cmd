#!/bin/bash
# slot185 — READ-ONLY. Dry-run план чистки немапнутых весов + держатели файлов. НИЧЕГО не удаляет.
cd /workspace/nox/control_repo 2>/dev/null || cd /workspace/nox 2>/dev/null || true
echo "=== NOX CLEANUP DRY $(date -u +%FT%TZ) ==="
echo "--- диск ---"; df -h /workspace 2>&1 | tail -1
echo "--- id ---"; id 2>&1
echo "--- dry-run nox_cleanup_detail.py (немапнутые, sha, 'не открыт') ---"
if [ -f deploy/nox_cleanup_detail.py ]; then
  NOX_CLEAN_MAX_GB=140 python3 -I deploy/nox_cleanup_detail.py --dry 2>&1 | tail -n 200
else
  echo "нет deploy/nox_cleanup_detail.py — ищу"; find . -maxdepth 3 -name 'nox_cleanup_detail.py' 2>/dev/null | head
fi
echo "--- держатели весов (кто открыл models/*) ---"
( command -v lsof >/dev/null && lsof +D /workspace/nox/models 2>/dev/null | awk '{print $1,$2,$9}' | sort -u | head -40 ) || echo "lsof нет/пусто"
echo "--- /dev/shm/nox сироты ---"; ls -la /dev/shm/nox* 2>/dev/null | head -20
echo "=== END DRY ==="
