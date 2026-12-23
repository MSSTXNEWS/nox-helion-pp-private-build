#!/usr/bin/env bash
# Удаление ВСЕХ моделей NOX (/workspace/nox/models). Без аргумента только показывает. С --apply — БЕЗВОЗВРАТНО.
# Память NOX (state/) не трогается. После удаления NOX не отвечает, пока не загружены новые модели.
set -u
R=/workspace/nox; M=$R/models; L=$R/backups; mkdir -p "$L"
SVC="nox_247_watchdog nox_autopilot nox_cascade_draft_recovery nox_runtime_optimizer nox_gpu_yield_arbiter nox_immune_guardian nox_llama_swap nox_bge_m3_embed nox_rerank nox_comfy nox_guard_q3 nox_live_body nox_model_proxy"
du -sh "$M"; du -h -d1 "$M" | sort -rh | head -30
if [ "${1:-}" != "--apply" ]; then echo "Это просмотр. Удалить всё: bash $0 --apply"; exit 0; fi
MAN="$L/models-manifest-$(date +%Y%m%d-%H%M%S).txt"
find "$M" -type f -printf '%s\t%P\n' > "$MAN" && echo "список файлов сохранён: $MAN"
touch $R/staging/selfwrite/parallel.stop
for s in $SVC; do supervisorctl stop "$s" >/dev/null 2>&1 && echo "остановлено: $s"; done
find "$M" -mindepth 1 -delete
echo "осталось в models:"; du -sh "$M"
for p in /proc/[0-9]*; do grep -q "$M/" $p/maps 2>/dev/null && echo "ещё держит память: $(basename $p) $(tr '\0' ' ' < $p/cmdline | cut -c1-90)"; done
df -BG /workspace | tail -1
