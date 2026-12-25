# owner-run. Удаляет только ДУБЛИ репозиториев (оригинал остаётся) и бэкап-хвосты sw.js.
N=/workspace/nox; df -h /workspace|tail -1
for p in $N/webserve/new $N/webserve_redesign $N/webserve_web-live-redesign $N/svc_l/uptime-kuma $N/pkg_git/ComfyUI /workspace/llama.cpp \
         $N/state/nox_core_private_print $N/state/nox_fullboot_exec_20261208 $N/state/nox_core_v2_print $N/state/nox_auto15_readonly_proof_20261208 \
         $N/music/ACE-Step-1.5.candidate.* ; do [ -e "$p" ] && { echo rm $p; rm -rf -- "$p"; }; done
rm -f -- $N/webserve/sw.js.bak_*
df -h /workspace|tail -1
