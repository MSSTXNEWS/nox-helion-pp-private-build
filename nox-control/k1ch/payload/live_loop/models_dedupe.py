#!/usr/bin/env python3
"""Дубли весов. Без --apply только отчёт.
1) Побайтно одинаковые файлы -> жёсткая ссылка (все пути остаются рабочими).
2) Второй формат той же модели -> удаление, только если файл не открыт и не назван в коде."""
import os, sys, glob, hashlib, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import models_keep_hot as k
R, M = k.R, k.M
ROOTS = [M, os.path.join(R, "voice_models")]
MIN = 50 * 2**20

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 23), b""): h.update(b)
    return h.hexdigest()

def identical():
    by = collections.defaultdict(list)
    for root in ROOTS:
        for d,_,fs in os.walk(root):
            for f in fs:
                p = os.path.join(d,f)
                if not os.path.islink(p) and os.path.getsize(p) >= MIN:
                    st = os.stat(p); by[(st.st_size, st.st_dev)].append((p, st.st_ino))
    for (size,_), v in by.items():
        if len({i for _,i in v}) < 2: continue
        h = collections.defaultdict(list)
        for p,i in v: h[sha(p)].append((p,i))
        for same in h.values():
            if len({i for _,i in same}) > 1: yield size, sorted(same)

def variants():
    out = []
    for d,_,fs in os.walk(M):
        for f in fs:
            stem, ext = os.path.splitext(f)
            if ext == ".pt" and stem + ".safetensors" in fs: out.append(os.path.join(d,f))
            if ext == ".nemo" and "model.safetensors" in fs: out.append(os.path.join(d,f))
            if f in ("model.onnx","model.onnx_data") and os.path.isfile(os.path.join(os.path.dirname(d),"model.safetensors")): out.append(os.path.join(d,f))
    return out

def main():
    apply = "--apply" in sys.argv
    live, cfg = k.live_paths(), k.config_text()
    freed = 0
    print("== одинаковые файлы (станут жёсткой ссылкой)")
    for size, same in identical():
        keep, ino = same[0]
        for p, i in same[1:]:
            if i == ino: continue
            freed += size
            print(f"{size/2**30:5.1f}  {os.path.relpath(p,R)} = {os.path.relpath(keep,R)}")
            if apply:
                tmp = p + ".lnk"; os.link(keep, tmp); os.replace(tmp, p)
    print("== второй формат")
    for p in variants():
        if not os.path.isfile(p): continue
        rel, name, s = os.path.relpath(p,M), os.path.basename(p), os.path.getsize(p)
        parent = os.path.basename(os.path.dirname(p))
        named = rel in cfg or (parent + "/" + name) in cfg or (name not in ("model.onnx","model.onnx_data") and name in cfg)
        if p in live or named: print(f"{s/2**30:5.1f}  ОСТАВЛЕН, используется/назван в коде: {rel}"); continue
        freed += s
        print(f"{s/2**30:5.1f}  удалить: {rel}")
        if apply: os.remove(p)
    print(f"ИТОГО освободится {freed/2**30:.1f} ГиБ" if not apply else f"ИТОГО освобождено {freed/2**30:.1f} ГиБ")
    if not apply: print("Ничего не изменено. Выполнить: --apply")

if __name__ == "__main__": main()
