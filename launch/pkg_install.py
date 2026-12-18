#!/usr/bin/env python3
"""Закрытие пакетной волны: pip (cp310 с PyPI), npm-tgz -> pkg_installed/npm (staged), gh-бинари -> bin (nats). Ничего не пишет в боевой web/site, не трогает llama-swap."""
import json,glob,os,re,subprocess,sys,tarfile,hashlib,time,shutil
R='/workspace/nox'; V=R+'/venv_pkg'; PY=V+'/bin/python'; OUT=R+'/state/pkg_install_report.json'
GPL=re.compile(r'(?<![L])(A?GPL)|GNU (Affero )?General Public',re.I)
def run(c,t=900):
    try: r=subprocess.run(c,capture_output=True,text=True,timeout=t); return r.returncode,(r.stdout+r.stderr)[-400:]
    except Exception as e: return 99,str(e)[:200]
def sha(p):
    h=hashlib.sha256(); f=open(p,'rb')
    for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()
def pipver(n):
    rc,o=run([PY,'-c','import importlib.metadata as m,sys;print(m.version(sys.argv[1]))',n],30); return o.strip() if rc==0 else None
def piplic(n):
    rc,o=run([PY,'-c','import importlib.metadata as m,sys;d=m.metadata(sys.argv[1]);print(d.get("License-Expression") or d.get("License") or "; ".join(c for c in d.get_all("Classifier",[]) if "License" in c))',n],30); return o.strip()[:160] if rc==0 else ''
only=set(sys.argv[1:])  # необязательный фильтр по номерам
rep=[]; os.makedirs(R+'/pkg_installed/npm',exist_ok=True)
free=int(subprocess.check_output(['df','-BG','--output=avail',R]).split()[1][:-1])
for m in sorted(glob.glob(R+'/pkg/[0-9][0-9][0-9]_*/META.json')):
    d=json.load(open(m)); n=d.get('no'); nm=d.get('name'); ver=d.get('ver'); eco=d.get('eco') or d.get('ecosystem') or ''
    if only and str(n) not in only: continue
    f=d.get('file') or ''; dr=os.path.dirname(m); p=dr+'/'+f; it={'no':n,'name':nm,'ver':ver,'file':f,'license':d.get('license') or ''}
    try:
        eco='gh' if n<=2 else ('pip' if n<=31 else 'npm')
        if not f and eco!='pip': it.update(status='HOLD',reason='нет файла в META (%s)'%d.get('status')); rep.append(it); continue
        if eco=='npm':
            it['eco']='npm'
            with tarfile.open(p) as t:
                pj=json.load(t.extractfile('package/package.json')); lic=pj.get('license') or str(pj.get('licenses'))
                it['license']=str(lic)
                if GPL.search(str(lic)): it.update(status='HOLD',reason='лицензия %s (GPL/AGPL)'%lic); rep.append(it); continue
                dest='%s/pkg_installed/npm/%s@%s'%(R,nm.replace('/','__'),pj['version'])
                if not os.path.isdir(dest):
                    os.makedirs(dest); t.extractall(dest,members=[x for x in t.getmembers() if x.name.startswith('package/') and '..' not in x.name and not x.issym() and not x.islnk()])
                    # убрать уровень package/
                    for e in os.listdir(dest+'/package'): shutil.move(dest+'/package/'+e,dest+'/'+e)
                    os.rmdir(dest+'/package')
                it.update(status='staged',reason='staged, подключит веб-ветка',path=dest,version_ok=pj['version']==ver)
        elif eco=='gh':
            it['eco']='gh'
            if 'llama-swap' in f: it.update(status='skipped',reason='бинарь ведёт агент ускорения (sv-acc)'); rep.append(it); continue
            it['sha256']=sha(p)
            with tarfile.open(p) as t:
                mem=[x for x in t.getmembers() if x.isfile() and os.path.basename(x.name)==nm and '..' not in x.name]
                if not mem: it.update(status='HOLD',reason='бинарь %s не найден в архиве'%nm); rep.append(it); continue
                src=t.extractfile(mem[0]).read()
            dst=R+'/bin/'+nm
            if not os.path.exists(dst):
                open(dst+'.new','wb').write(src); os.chmod(dst+'.new',0o755); os.replace(dst+'.new',dst)
            rc,o=run([dst,'--version'],20); it['bin_sha256']=sha(dst); it['version_out']=o.strip()
            # dry-run: проверка конфига/старта на нестандартном порту, без supervisor
            pr=subprocess.Popen([dst,'-p','14222','-m','18222','-sd','/tmp/nats_dry'],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE); time.sleep(3)
            alive=pr.poll() is None; pr.terminate(); 
            try: pr.wait(5)
            except Exception: pr.kill()
            it.update(status='staged' if rc==0 and alive else 'HOLD',reason='bin/%s, dry-run port 14222 alive=%s; в supervisor НЕ включён'%(nm,alive),path=dst)
        elif eco=='pip':
            it['eco']='pip'; key=nm; v=pipver(key)
            if not v:
                spec='%s==%s'%(nm,ver) if ver else nm
                if free<30: it.update(status='HOLD',reason='диск: free %d GiB < 30'%free); rep.append(it); continue
                rc,o=run([V+'/bin/pip','install','--disable-pip-version-check','-q','--only-binary=:all:',spec],1500)
                v=pipver(key)
                if not v:
                    run([V+'/bin/pip','install','--disable-pip-version-check','-q','-U','pip'],300)  # resolvelib AssertionError лечится новым pip
                    rc,o=run([V+'/bin/pip','install','--disable-pip-version-check','-q','--only-binary=:all:',spec],1500); v=pipver(key)
                if not v:
                    it.update(status='HOLD',reason='pip --only-binary cp310: rc=%s %s'%(rc,o.replace('\n',' ')[-250:])); rep.append(it); continue
            it['license']=piplic(key) or it['license']
            if GPL.search(it['license']): it.update(status='HOLD',reason='лицензия %s (GPL/AGPL); venv_pkg: pip uninstall — решение владельца'%it['license'])
            else: it.update(status='installed',reason='venv_pkg %s'%v,path=V)
        else: it.update(status='HOLD',reason='неизвестный тип файла %r'%f)
    except Exception as e: it.update(status='HOLD',reason='ошибка: %s'%str(e)[:200])
    rep.append(it)
from collections import Counter
c=Counter(x['status'] for x in rep)
json.dump({'ts':time.strftime('%FT%TZ'),'counts':c,'items':rep,'note':'staged npm: /workspace/nox/pkg_installed/npm/<name>@<ver>; в боевой web/site/vendor НЕ копировалось; llama-swap не трогался'},open(OUT,'w'),ensure_ascii=False,indent=1)
print(dict(c))
for x in rep:
    if x['status'] not in('installed','staged'): print(x['no'],x['name'],x['status'],x['reason'][:140])
