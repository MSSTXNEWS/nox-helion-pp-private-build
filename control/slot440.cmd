set -eu
umask 077
nice -n 10 python3 -I -B - <<'PY'
import datetime, fnmatch, hashlib, json, os, re, stat, tempfile, time
from pathlib import Path
root=Path('/workspace/nox')
tgt=root/'control_reports/NOX-PC-WEIGHTS-440.json'
cfg=root/'control_repo/deploy/model_map.json'
expires=1796431200
names={'glm-47':'cold','opus-35b':'cold','qwq-32b':'warm','qwen3-32b':'warm','gpt-oss-20b':'warm','gemma3-12b':'warm','mistral-small-24b':'warm'}
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''):
            if time.time()>expires: raise TimeoutError('request_expired')
            h.update(b)
    return h.hexdigest()
def rec(p,name,kind,storage,home):
    if p.resolve()!=p or not re.fullmatch(r'[A-Za-z0-9._/-]+',str(p)) or '--'==p.name or '..' in p.parts:
        return None
    s=p.lstat()
    if not stat.S_ISREG(s.st_mode) or not s.st_size: return None
    h=digest(p); after=p.lstat()
    if (s.st_ino,s.st_dev,s.st_size,s.st_mtime_ns)!=(after.st_ino,after.st_dev,after.st_size,after.st_mtime_ns):
        raise RuntimeError('source_changed')
    return dict(model=name,tier=kind,storage=storage,source=str(p),relative=p.relative_to(home).as_posix(),bytes=s.st_size,sha256=h)
def candidates(home,patterns):
    if not home.is_dir() or home.resolve()!=home: return []
    found=[]
    for base,dirs,files in os.walk(home,followlinks=False):
        for f in files:
            p=Path(base)/f
            if p.suffix.lower() not in ('.gguf','.safetensors','.onnx','.pt','.pth','.ckpt') or p.is_symlink(): continue
            if patterns and not any(fnmatch.fnmatchcase(f,x) for x in patterns): continue
            found.append(p)
    return sorted(found)
def main():
    if time.time()>expires: raise TimeoutError('request_expired')
    if not tgt.parent.is_dir() or tgt.parent.resolve()!=tgt.parent: raise RuntimeError('unsafe_reports_directory')
    rows={r['name']:r for r in json.loads(cfg.read_text()) if r.get('name') in names}
    items=[];missing=[]
    for name,kind in names.items():
        e=rows.get(name)
        if not e: missing.append(name);continue
        rel=Path(e['path'])
        if rel.is_absolute() or '..' in rel.parts or rel.parts[0]!='models': raise RuntimeError('unsafe_catalog_path')
        home=root/rel;patterns=(e.get('include') or '').split(',')
        patterns=[x.strip() for x in patterns if x.strip()]
        found=candidates(home,patterns);storage='disk'
        if not found and kind=='warm':
            home=Path('/dev/shm/nox')/name; found=candidates(home,patterns);storage='ram'
        batch=[item for p in found if (item:=rec(p,name,kind,storage,home))]
        if not batch: missing.append(name)
        items.extend(batch)
    d=dict(slot=440,checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),items=items,missing=missing,total_bytes=sum(i['bytes'] for i in items), originals_changed=False)
    with tempfile.NamedTemporaryFile(mode='w',dir=tgt.parent,delete=False) as f:
        tmp=Path(f.name); json.dump(d,f,sort_keys=True);f.flush();os.fsync(f.fileno())
    try: os.replace(tmp,tgt)
    finally: tmp.unlink(missing_ok=True)
    print(json.dumps({k:v for k,v in d.items() if k!='items'}|{'files':len(items)},sort_keys=True),flush=True)
main()
PY
