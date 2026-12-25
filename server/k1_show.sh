#!/bin/bash
# Только чтение: присылает код каскада и причину ошибки 8127. Ничего не меняет и не перезапускает.
cd "${NOX_ROOT:-/workspace/nox}" || exit 1
F=services/nox_core/nox_v132_true_cascade_brain_synthesizer.py
O=/tmp/nox_cascade_src.txt
{ echo "== $F"; sed -E "s/(AIza|hf_|ghp_|sk-)[A-Za-z0-9_-]{8,}/[REDACTED]/g; s/((token|key|secret|password)[\"']?[[:space:]]*[=:][[:space:]]*)[\"'][^\"']{6,}[\"']/\1'[REDACTED]'/Ig" "$F"
  echo; echo "== кто ещё ставит лимит 2.7"; grep -rnE "DEADLINE_|\b2\.7\b" services --include=*.py | grep -v bak | cut -c1-200 | head -20
  echo "== 8127"; curl -s -m 8 -w ' | HTTP %{http_code}' http://127.0.0.1:8127/v1/chat/completions -H 'Content-Type: application/json' -d '{"messages":[{"role":"user","content":"ok"}],"max_tokens":8}' | head -c 600; echo
  curl -s -m 5 http://127.0.0.1:8127/v1/models | head -c 300; echo
} > $O 2>&1
grep -nE "_chat_call|submit\(|DEADLINE|timeout=" $O | cut -c1-170 | head -20
tail -4 $O | cut -c1-200
CFG=secrets/drive_media_gdrive.conf; REM=$(rclone --config $CFG listremotes 2>/dev/null | head -1)
rclone --config $CFG --drive-root-folder-id 1qIc7A6T-dcU2Gvo_dGPQEkg6_3CQLRnH copyto $O "${REM}TO_OM-AI-004 — OM-AI-001 — код каскада $(date +%H%M).txt" 2>/dev/null && echo "отправлено на Диск" || echo "на Диск НЕ отправлено"
echo "== КОНЕЦ"
