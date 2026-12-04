# -*- coding: utf-8 -*-
"""ingest_local_models: side-load фолбэк. Файлы моделей, которые владелец положил в папку (Google-Drive-синк, uploads), регистрируются в дерево ролей БЕЗ докачки.
Источник НЕ изменяется/не удаляется (канон). Файлы недоверенные: sha256 -> state/model_shas/<имя>.json; *.py не берём.
Сопоставление: подпапка == name из model_map, basename repo или owner--repo; ИЛИ имя файла подходит под include модели и содержит имя репо.
Цель по умолчанию = RAM (/dev/shm/nox/<имя>), диск не трогаем. Режимы: <папка> (план) | --apply | --to-disk (только если свободно > NOX_DL_FLOOR_GB + размер)."""
import os, sys, json, shutil, hashlib, fnmatch, time, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.environ.get("NOX_ROOT", "/workspace/nox"); RAM = os.environ.get("NOX_RAMDIR", "/dev/shm/nox")
FLOOR = float(os.environ.get("NOX_DL_FLOOR_GB", "10")); LOGF = R + "/logs/ingest_local_models.txt"
os.makedirs(R + "/logs", exist_ok=True); os.makedirs(R + "/state/model_shas", exist_ok=True)
def log(*a):
    s = time.strftime("%F %T ") + " ".join(map(str, a)); print(s, flush=True)
    try: open(LOGF, "a", encoding="utf-8").write(s + "\n")
    except Exception: pass
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(8 << 20), b""): h.update(c)
    return h.hexdigest()
EXT = (".gguf", ".safetensors", ".bin", ".onnx", ".pt", ".pth", ".json", ".txt", ".model", ".yaml", ".yml", ".tiktoken", ".ckpt", ".jinja")
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("--apply", action="store_true"); ap.add_argument("--to-disk", action="store_true"); a = ap.parse_args()
    mp = json.load(open(HERE + "/model_map.json", encoding="utf-8")); src = os.path.abspath(a.src)
    if not os.path.isdir(src): log("нет папки", src); return 0
    files = [os.path.join(dp, f) for dp, _, fn in os.walk(src) for f in fn if f.lower().endswith(EXT)]
    log("=== ingest %s: %d файлов, режим %s ===" % (src, len(files), "APPLY" if a.apply else "PLAN"))
    groups = {}; used = set()
    for e in mp:
        keys = {e["name"].lower(), e["repo"].split("/")[-1].lower(), e["repo"].replace("/", "--").lower(), e["repo"].replace("/", "__").lower()}
        inc = e["include"].split("|") if e.get("include") else None; short = e["repo"].split("/")[-1].lower().replace("-gguf", "")
        for f in files:
            rel = os.path.relpath(f, src); parts = [p.lower() for p in rel.split(os.sep)[:-1]]
            if any(p in keys for p in parts) or (inc and any(fnmatch.fnmatch(os.path.basename(f), p) for p in inc) and short in os.path.basename(f).lower()):
                groups.setdefault(e["name"], (e, []))[1].append((f, rel)); used.add(f)
    done = 0
    for n, (e, fl) in groups.items():
        tb = sum(os.path.getsize(f) for f, _ in fl)
        dst = (e["path"] if e["path"].startswith("/") else R + "/" + e["path"]) if a.to_disk else RAM.rstrip("/") + "/" + n
        if a.to_disk and shutil.disk_usage(R).free / 1e9 - FLOOR < tb / 1e9: log("SKIP", n, "диск: нет места выше пола %.0f ГБ" % FLOOR); continue
        if not a.to_disk and os.path.isdir(RAM) and shutil.disk_usage(RAM).free / 1e9 < tb / 1e9 + 1: log("SKIP", n, "too big for RAM budget (%.1f ГБ)" % (tb / 1e9)); continue
        log("INGEST" if a.apply else "MATCH", n, "%d файл., %.2f ГБ ->" % (len(fl), tb / 1e9), dst)
        if not a.apply: continue
        shas = {}
        for f, rel in fl:
            parts = rel.split(os.sep)
            t = os.path.join(dst, os.path.basename(f) if len(parts) <= 2 else os.path.join(*parts[1:])); os.makedirs(os.path.dirname(t), exist_ok=True)
            if not (os.path.exists(t) and os.path.getsize(t) == os.path.getsize(f)): shutil.copyfile(f, t + ".part"); os.replace(t + ".part", t)
            shas[os.path.relpath(t, dst)] = {"bytes": os.path.getsize(t), "sha256": sha(t)}
        json.dump({"name": n, "repo": e["repo"], "source": "side-load:" + src, "dir": dst, "ts": time.strftime("%F %T"), "untrusted": True, "files": shas},
                  open(R + "/state/model_shas/%s.json" % n, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        with open(R + "/state/downloaded_manifest.tsv", "a") as m: m.write("%s\t%s\t%s\tsideload\t%d\t%d\tok\n" % (time.strftime("%F %T"), n, dst, tb, len(fl)))
        done += 1
    for f in [x for x in files if x not in used][:30]: log("НЕ СОПОСТАВЛЕНО:", os.path.relpath(f, src))
    log("итог: сопоставлено моделей %d, зарегистрировано %d. Далее: bash deploy/load_all_models.sh --warm-only (службы CPU + роли)" % (len(groups), done))
    return 0
sys.exit(main())
