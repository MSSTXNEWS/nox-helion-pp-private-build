# slot184 READ-ONLY проверка после частичной остановки: держатели весов (lsof), /proc-видимость контрактом, DRY чистки немапнутых (манифест+sha, --dry), dry консолидации, spawn-ошибки. Ничего не меняет и не удаляет.
cd /workspace/nox || exit 0
echo "euid=$(id -u)"; df -h /workspace/nox /dev/shm | cat
which lsof fuser 2>&1 | head -2
echo "--- держатели весов (fd/maps) ---"
python3 -I -c "
import os
R='/workspace/nox/models'; h={}
for pd in os.listdir('/proc'):
    if not pd.isdigit(): continue
    try:
        c=open('/proc/%s/cmdline'%pd,'rb').read().replace(b'\0',b' ').decode('utf-8','replace')[:90]
        hit=any(os.readlink('/proc/%s/fd/%s'%(pd,f)).startswith((R,'/dev/shm/')) for f in os.listdir('/proc/%s/fd'%pd))
        if not hit: hit=any(R in l for l in open('/proc/%s/maps'%pd,errors='replace'))
    except OSError: continue
    if hit: h[pd]=c
print('держателей:',len(h)); [print(' ',p,c) for p,c in h.items()]"
echo "--- контракт: видимость /proc ---"
python3 -I -c "
import sys; sys.path.insert(0,'/workspace/nox/control_repo/deploy/nox_v4'); import removal_contract as RC
o,v=RC.open_files_vis(); print(v,'открытых путей:',len(o),'в models/:',sum(1 for p in o if p.startswith('/workspace/nox/models')))"
echo "--- DRY чистка немапнутых ---"
NOX_ROOT=/workspace/nox timeout 800 python3 -I control_repo/deploy/nox_cleanup_detail.py --dry 2>&1 | cut -c1-230 | grep -E "манифест|ПОД ВОПРОСОМ|открыто|ИТОГ|СТОП" | head -25
echo "--- DRY консолидация ---"
timeout 300 python3 -I control_repo/deploy/nox_consolidate_remove.py 2>&1 | grep -E "plan_sha|доступность|ИТОГ" | cut -c1-230
echo "--- spawn-ошибки ---"
for n in nox_llama_swap nox_brain_gnn nox_brain_keeper nox_fallback_brain nox_bringup_watch; do echo "## $n"; grep -E "^command=" /etc/supervisor/conf.d/$n.conf 2>/dev/null | cut -c1-200; for f in /var/log/supervisor/$n*err*.log /var/log/supervisor/$n*.log /workspace/nox/logs/$n*.log; do [ -f "$f" ] && { echo "# $f"; tail -n 5 "$f" | cut -c1-200; break; }; done; done
echo "D4_DONE $(date -u +%FT%TZ)"
