#!/usr/bin/env python3
"""Оставить только горячие и тёплые веса. Без --apply ничего не удаляет.
HOT  = файл открыт/отображён процессом или указан в его командной строке.
WARM = каскад, warm-папки или имя папки упомянуто в конфигах/коде служб."""
import os, re, sys, json, glob, shutil, time
R = os.environ.get("NOX_ROOT", "/workspace/nox")
M = os.path.join(R, "models")
PLAN = os.path.join(R, "ops", "models_delete_plan.json")
SKIP = {"models","state","corpus","data","staging","hf_home","web","secrets","memory","brain","node_modules",".git","__pycache__","site-packages"}
EXT = (".py",".json",".yaml",".yml",".conf",".sh",".toml",".env",".ini")

def size(p):
    if os.path.islink(p): return 0
    if os.path.isfile(p): return os.path.getsize(p)
    return sum(os.path.getsize(os.path.join(d,f)) for d,_,fs in os.walk(p) for f in fs if not os.path.islink(os.path.join(d,f)))

def units():
    for a in sorted(os.listdir(M)):
        pa = os.path.join(M,a)
        if a.startswith("cascade") or "warm" in a or not os.path.isdir(pa) or os.path.islink(pa):
            yield pa; continue
        subs = sorted(os.listdir(pa))
        if any(os.path.isfile(os.path.join(pa,s)) for s in subs):
            yield pa; continue
        for s in subs: yield os.path.join(pa,s)

def live_paths():
    out = []
    for d in glob.glob("/proc/[0-9]*"):
        try: out.append(open(d+"/cmdline","rb").read().replace(b"\0",b" ").decode("utf-8","ignore"))
        except OSError: pass
        try: out += [l.split(None,5)[5].strip() for l in open(d+"/maps") if M in l]
        except OSError: pass
        for fd in glob.glob(d+"/fd/*"):
            try: out.append(os.readlink(fd))
            except OSError: pass
    return "\n".join(out)

def config_text():
    out = []
    roots = [R] + [p for p in ("/etc/supervisor",) if os.path.isdir(p)]
    for root in roots:
        for d, ds, fs in os.walk(root):
            ds[:] = [x for x in ds if x not in SKIP and not x.startswith("venv") and not x.startswith("pylib")]
            for f in fs:
                p = os.path.join(d,f)
                if f == os.path.basename(PLAN) or not f.endswith(EXT): continue
                try:
                    if os.path.getsize(p) < 1_000_000: out.append(open(p,errors="ignore").read())
                except OSError: pass
    return "\n".join(out)

def classify():
    live, cfg = live_paths(), config_text()
    links = [os.path.realpath(os.path.join(d,n)) for d,ds,fs in os.walk(R) for n in ds+fs if os.path.islink(os.path.join(d,n))]
    res = []
    for u in units():
        rel, name, real = os.path.relpath(u,M), os.path.basename(u), os.path.realpath(u)
        inside = [f for d,_,fs in os.walk(u) for f in fs] if os.path.isdir(u) else []
        weights = [f for f in inside if f.endswith((".gguf",".safetensors",".nemo",".onnx",".bin",".pt",".pth")) and not re.match(r"(model|pytorch_model)([-.]|$)",f)]
        if u in live or real in live or u+"/" in live: k = "HOT"
        elif rel.startswith("cascade") or "warm" in rel: k = "WARM"
        elif any(x in cfg for x in [rel, name] + weights): k = "WARM"
        elif any(l == real or l.startswith(real+os.sep) for l in links): k = "WARM"
        else: k = "DELETE"
        res.append((k, rel, size(u)))
    return res

def main():
    res = classify()
    for k in ("HOT","WARM","DELETE"):
        rows = sorted([r for r in res if r[0]==k], key=lambda r:-r[2])
        print(f"== {k}: {len(rows)} шт, {sum(r[2] for r in rows)/2**30:.1f} ГиБ")
        for _,rel,s in rows: print(f"{s/2**30:6.1f}  {rel}")
    delete = [r[1] for r in res if r[0]=="DELETE"]
    if "--apply" not in sys.argv:
        os.makedirs(os.path.dirname(PLAN), exist_ok=True)
        json.dump({"ts":time.time(),"delete":delete}, open(PLAN,"w"), ensure_ascii=False)
        print("Пробный прогон: ничего не удалено. Удаление: --apply"); return
    if not os.path.isfile(PLAN): sys.exit("Сначала пробный прогон без --apply")
    plan = set(json.load(open(PLAN))["delete"])
    for rel in delete:
        if rel not in plan: print("пропуск (не было в плане):", rel); continue
        p = os.path.join(M,rel)
        if os.path.islink(p) or os.path.isfile(p): os.remove(p)
        else: shutil.rmtree(p)
        print("удалено", rel)

if __name__ == "__main__": main()
