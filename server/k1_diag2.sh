#!/bin/bash
# Только чтение: почему рой не исполняет задачи и кто меняет его файл.
cd /workspace/nox || exit 1; S=staging/selfloop
echo "== пользователь и права"; id -u; grep CapEff /proc/self/status
for c in bwrap unshare setpriv nsjail docker podman; do echo "$c: $(command -v $c || echo нет)"; done
echo "unshare -n: $(unshare -n true 2>&1 && echo ok)"; echo "unshare -rn: $(unshare -rn true 2>&1 && echo ok)"
command -v bwrap >/dev/null && echo "bwrap: $(bwrap --unshare-all --ro-bind / / true 2>&1 && echo ok)"
echo "== самопроверка песочницы"
(cd patches/selfloop2_src && env -u NOX_ROLE -u NOX_NODE NOX_ROOT=/workspace/nox PYTHONDONTWRITEBYTECODE=1 timeout 90 python3 - <<'PY'
import selfloop as s,tempfile,os,socket,sys,shutil
cfg=s.Config() if hasattr(s,'Config') else s.Cfg()
for b in ('bwrap','unshare-nobody','unshare'):
    with tempfile.TemporaryDirectory() as td:
        c=os.path.join(td,'canary'); open(c,'w').close(); src=os.path.join(td,'src'); os.makedirs(src)
        s.atomic_write(os.path.join(src,'probe.py'),s.PROBE)
        k=socket.socket(); k.bind(('127.0.0.1',0)); k.listen(1)
        try: rc,out=s._sandbox_exec(cfg,b,src,[sys.executable,'-I','probe.py'],'%s %d'%(c,k.getsockname()[1]),30); print(b,'rc',rc,out.strip()[-400:])
        except Exception as e: print(b,'ошибка',repr(e)[:200])
        k.close()
PY
)
echo "== кто меняет selfloop.py"
sha256sum $S/selfloop.py patches/selfloop2/selfloop.py patches/selfloop2_src/selfloop.py | cut -c1-16,65-
stat -c '%y %n' $S/selfloop.py
ps -eo pid,etime,args | grep -E "selfloop|install_self|selfwrite|selfheal" | grep -v grep | cut -c1-200
crontab -l 2>/dev/null | grep -v '^#'
grep -rlE "staging/selfloop" patches/*/*.sh channel/*.py channel/*.sh 2>/dev/null | head
supervisorctl status 2>/dev/null | cut -c1-70
