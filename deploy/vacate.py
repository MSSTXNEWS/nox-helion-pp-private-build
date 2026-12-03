# -*- coding: utf-8 -*-
"""vacate: вытеснение устаревших fallback-моделей, чтобы докачались апгрейды. Только stdlib.
Правило: ничего не удаляем без sha + манифеста (state/vacated/<name>.manifest.json, записан, перечитан, fsync).
СУХОЙ РЕЖИМ по умолчанию: печатает план. `--apply` вытесняет (удаление; `--to-shm` = переместить в /dev/shm/nox_vacate).
Пары: у апгрейда в model_map note "fallback: a, b" -> имена записей карты. Освобождаем ровно столько, сколько нужно на
апгрейды (мелкие нано первыми) + MARGIN. Не трогаем: ядро/живые советники (CORE), safety-guard, переводчики, вещи в процессе (/proc),
апгрейды, чей апгрейд уже скачан (тогда fallback не мешает — решает disk_registry). KEEP из disk_registry: подстрока-совпадение
НЕ защищает явно названный fallback (иначе вытеснять нечего: bge/math/draft/qwen-vl/reranker все в KEEP), но CORE защищён всегда.
Реестр: state/model_registry.json -> tier=vacated (re-downloadable); `restore <name>` докачивает и сверяет sha.
CLI: vacate.py [--apply] [--to-shm] [--margin GB] | status | restore <name>"""
import ast, glob, hashlib, json, os, re, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox"); STATE = ROOT + "/state"; VAC = STATE + "/vacated"; SHM = "/dev/shm/nox_vacate"
REG = STATE + "/model_registry.json"; EXT = ("*.gguf", "*.safetensors", "*.bin", "*.onnx")
# ядро и живые советники каскада + safety + переводчики: НИКОГДА (даже если названы fallback)
CORE_NAMES = {"body", "opus-35b", "glm-47", "coder-30b", "qwen3-30b-a3b", "qwq-32b", "qwen3-32b", "gpt-oss-20b", "gemma3-12b", "mistral-small-24b",
              "stewards-9b", "nemotron-nano-4b", "tlite-2.1", "nemotron-cascade-8b", "silero-vad"}
CORE_PAT = re.compile(r"student|/core|guard|shieldgemma|helsinki|opus-mt|(^|/)mt-|flux|comfy|draw", re.I)
def load_map(p=None):
    for q in ([p] if p else [os.path.join(HERE, "model_map.json"), ROOT + "/state/model_map.json"]):
        if q and os.path.exists(q): return json.load(open(q))
    return []
def keep_list():
    try:
        for n in ast.parse(open(os.path.join(HERE, "disk_registry.py")).read()).body:
            if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "KEEP": return list(ast.literal_eval(n.value))
    except Exception: pass
    return []
def edir(e): return e["path"] if e["path"].startswith("/") else ROOT + "/" + e["path"]
def files(e):
    d = edir(e); pat = e.get("include"); out = set()
    for x in EXT:
        for f in glob.glob(d + "/**/" + x, recursive=True):
            if os.path.isfile(f): out.add(f)
    if pat:   # include сужает набор (если ничего не подошло — берём всё найденное по расширениям)
        import fnmatch
        sel = {f for f in out if fnmatch.fnmatch(os.path.basename(f), pat)}
        out = sel or out
    return sorted(out)
def present(e): return bool(files(e))
def size_hint(e):   # синхронно с models53/dl_daemon (млрд параметров)
    m = re.search(r"(\d+(?:\.\d+)?)\s*([BbMm])(?![a-z])", e["name"]) or re.search(r"(\d+(?:\.\d+)?)\s*([BbMm])(?![a-z])", e.get("repo", "").split("/")[-1])
    if m: return float(m.group(1)) * (1 if m.group(2) in "Bb" else 0.001)
    return 1.0 if any(x in e["name"].lower() for x in ("tiny", "nano")) else 999.0
def est_gb(e, sizes):
    """Размер апгрейда, ГБ: NOX_VACATE_SIZES (json имя->ГБ) -> HF API -> оценка Q4 ~0.6 ГБ/млрд (честно помечено est)."""
    if e["name"] in sizes: return sizes[e["name"]], "override"
    try:
        from huggingface_hub import HfApi; import fnmatch
        pat = e.get("include"); inf = HfApi().model_info(e["repo"], files_metadata=True)
        s = sum((x.size or 0) for x in inf.siblings if not pat or fnmatch.fnmatch(x.rfilename.split("/")[-1], pat)) / 1e9
        if s > 0: return s, "hf"
    except Exception: pass
    b = size_hint(e); return (0.6 * b if b < 999 else 4.0), "est"
def tokens(note):
    m = re.search(r"fallback:\s*([^;]+)", note or "", re.I)
    return [t.strip().lower() for t in re.split(r"[,/]", m.group(1))] if m else []
def pairs(m):
    """[(upgrade_entry, fallback_entry)] по note upgrade -> имя записи карты (точное имя, либо имя начинается с токена)."""
    by = {e["name"].lower(): e for e in m}; out = []
    for up in m:
        for t in tokens(up.get("note")):
            t = t.split()[0] if t else t
            fb = by.get(t)
            if fb and fb is not up: out.append((up, fb))
    return out
def in_use(e):
    d = edir(e)
    try:
        for p in glob.glob("/proc/[0-9]*/cmdline"):
            try:
                with open(p, "rb") as f: c = f.read()
                if d.encode() in c and int(p.split("/")[2]) != os.getpid(): return True
            except Exception: pass
    except Exception: pass
    return False
def protect_reason(fb, upgrades_names):
    n = fb["name"]
    if n in CORE_NAMES or CORE_PAT.search(fb["path"]) or CORE_PAT.search(n): return "CORE/safety/живой"
    if n in upgrades_names: return "сам апгрейд"
    if in_use(fb): return "используется процессом"
    return None
def free_gb(): return shutil.disk_usage(ROOT if os.path.isdir(ROOT) else "/").free / 1e9
def disk_gb(e): return sum(os.path.getsize(f) for f in files(e)) / 1e9
def plan(m, margin=8.0, sizes=None, free=None):
    sizes = sizes or {}; free = free_gb() if free is None else free; ps = pairs(m)
    ups = {u["name"]: u for u, _ in ps}; upn = set(ups)
    missing = sorted([u for u in ups.values() if not present(u)], key=lambda u: (size_hint(u), u["name"]))   # нано первыми
    cand = {}   # fb name -> (fb, [upgrade names])
    for u, fb in ps:
        if present(u) or u["name"] not in {x["name"] for x in missing}: continue
        if not present(fb): continue
        if (r := protect_reason(fb, upn)): cand.setdefault("_skip", []).append((fb["name"], u["name"], r)); continue
        cand.setdefault(fb["name"], (fb, []))[1].append(u["name"])
    skips = cand.pop("_skip", []); evict_total = sum(disk_gb(fb) for fb, _ in cand.values())
    funded, need, rows = [], 0.0, []
    for u in missing:   # наибольший префикс (мелкие первыми), который реально покрывается свободным + вытесняемым
        g, src = est_gb(u, sizes)
        if need + g + margin <= free + evict_total: funded.append(u["name"]); need += g
        rows.append((u["name"], g, src, u["name"] in funded))
    deficit = max(0.0, need + margin - free); chosen, freed = [], 0.0
    order = sorted(cand.values(), key=lambda t: (min(funded.index(n) if n in funded else 999 for n in t[1]), -disk_gb(t[0])))
    for fb, ups_ in order:
        if freed >= deficit: break
        if not any(n in funded for n in ups_): continue
        g = disk_gb(fb); chosen.append((fb, ups_, g)); freed += g
    hold = None
    if missing and not chosen and deficit > 0: hold = "HOLD: нужно %.1f ГБ, вытеснять нечего (всё CORE/в использовании/нет на диске)" % deficit
    elif freed < deficit: hold = "HOLD: вытеснение даёт %.1f ГБ из %.1f нужных; остаток апгрейдов не влезет" % (freed, deficit)
    if not hold and any(not r[3] for r in rows): hold = "HOLD: не влезают даже после вытеснения: " + ",".join(r[0] for r in rows if not r[3])
    return dict(free=free, margin=margin, upgrades=rows, funded=funded, need=need, deficit=deficit, chosen=chosen, freed=freed, skips=skips, hold=hold)
def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""): h.update(b)
    return h.hexdigest()
def write_manifest(e, ups_, reason):
    fs = files(e); d = edir(e)
    man = dict(name=e["name"], repo=e.get("repo"), path=e["path"], include=e.get("include"), role=e.get("role", ""), upgrades=ups_, reason=reason,
               date=time.strftime("%F %T"), redownload=dict(cmd="vacate.py restore %s" % e["name"]),
               files=[dict(rel=os.path.relpath(f, d), size=os.path.getsize(f), sha256=sha256(f)) for f in fs])
    man["size"] = sum(x["size"] for x in man["files"]); os.makedirs(VAC, exist_ok=True); p = "%s/%s.manifest.json" % (VAC, e["name"])
    with open(p + ".tmp", "w") as f: json.dump(man, f, ensure_ascii=False, indent=1); f.flush(); os.fsync(f.fileno())
    os.replace(p + ".tmp", p)
    chk = json.load(open(p))   # перечитали: файлы и sha на месте
    if not chk["files"] or any(len(x.get("sha256", "")) != 64 for x in chk["files"]) or chk["size"] != man["size"]: raise RuntimeError("манифест не прошёл проверку: " + p)
    return p, man
def mark_registry(e, tier="vacated", extra=None):
    try: reg = json.load(open(REG))
    except Exception: reg = dict(models=[])
    row = next((r for r in reg.setdefault("models", []) if r.get("name") == e["name"]), None)
    if row is None: row = dict(name=e["name"], repo=e.get("repo"), role=e.get("role", "")); reg["models"].append(row)
    row.update(dict(tier=tier, on_disk=False, redownloadable=True, manifest="state/vacated/%s.manifest.json" % e["name"]), **(extra or {}))
    os.makedirs(STATE, exist_ok=True); json.dump(reg, open(REG, "w"), ensure_ascii=False, indent=1)
def vacate_one(e, ups_, to_shm=False):
    reason = "освободить место под апгрейд(ы) %s; fallback устарел" % ",".join(ups_)
    p, man = write_manifest(e, ups_, reason)   # без манифеста дальше не идём (исключение)
    d = edir(e); freed = 0
    for x in man["files"]:
        f = os.path.join(d, x["rel"])
        if not os.path.exists(f): continue
        freed += x["size"]
        if to_shm:
            t = os.path.join(SHM, e["name"], x["rel"]); os.makedirs(os.path.dirname(t), exist_ok=True); shutil.move(f, t)
        else: os.remove(f)
    mark_registry(e, extra=dict(vacated_to=SHM + "/" + e["name"] if to_shm else None))
    return freed / 1e9
def show(pl):
    print("свободно %.1f ГБ, MARGIN %.0f ГБ" % (pl["free"], pl["margin"]))
    print("апгрейды к докачке (нано первыми):")
    for n, g, src, ok in pl["upgrades"]: print("  %-26s ~%5.1f ГБ (%s) %s" % (n, g, src, "профинансирован" if ok else "НЕ влезает"))
    print("нужно на апгрейды+MARGIN: дефицит %.1f ГБ" % pl["deficit"])
    for fb, ups_, g in pl["chosen"]: print("  ВЫТЕСНИТЬ %-22s %6.2f ГБ  (под %s)  %s" % (fb["name"], g, ",".join(ups_), fb["path"]))
    for n, u, r in pl["skips"]: print("  пропуск   %-22s (fallback для %s): %s" % (n, u, r))
    print("ИТОГО освободит: %.2f ГБ" % pl["freed"]); print(pl["hold"] or "план покрывает дефицит")
def restore(name, m):
    e = next((x for x in m if x["name"] == name), None); p = "%s/%s.manifest.json" % (VAC, name)
    if not e or not os.path.exists(p): print("HOLD: нет записи/манифеста для", name); return 1
    man = json.load(open(p)); sh = os.path.join(SHM, name)
    if os.path.isdir(sh):   # вернуть из RAM
        for x in man["files"]:
            s = os.path.join(sh, x["rel"]); t = os.path.join(edir(e), x["rel"])
            if os.path.exists(s): os.makedirs(os.path.dirname(t), exist_ok=True); shutil.move(s, t)
    elif not present(e):
        from huggingface_hub import snapshot_download
        snapshot_download(repo_id=man["repo"], allow_patterns=[man["include"]] if man.get("include") else None, local_dir=edir(e))
    bad = [x["rel"] for x in man["files"] if not os.path.exists(os.path.join(edir(e), x["rel"])) or sha256(os.path.join(edir(e), x["rel"])) != x["sha256"]]
    if bad: print("HOLD: sha не совпал/нет файлов:", bad); return 2
    mark_registry(e, tier="disk", extra=dict(redownloadable=False, on_disk=True)); print("восстановлено:", name); return 0
def main(a):
    m = load_map(); margin = float(os.environ.get("NOX_DL_MARGIN", "8"))
    if "--margin" in a: margin = float(a[a.index("--margin") + 1])
    sizes = json.loads(os.environ.get("NOX_VACATE_SIZES", "{}"))
    if a[:1] == ["restore"]: return restore(a[1], m)
    if a[:1] == ["status"]:
        for p in sorted(glob.glob(VAC + "/*.manifest.json")):
            j = json.load(open(p)); print("%-24s %6.2f ГБ  %s  -> %s" % (j["name"], j["size"] / 1e9, j["date"], ",".join(j["upgrades"])))
        print("свободно %.1f ГБ" % free_gb()); return 0
    pl = plan(m, margin, sizes); show(pl)
    if "--apply" not in a: print("СУХОЙ РЕЖИМ: ничего не удалено (--apply для вытеснения)"); return 0
    tot = 0.0
    for fb, ups_, g in pl["chosen"]:
        try: tot += vacate_one(fb, ups_, "--to-shm" in a); print("вытеснено", fb["name"], "%.2f ГБ, манифест state/vacated/%s.manifest.json" % (g, fb["name"]))
        except Exception as ex: print("HOLD(%s): %s — не удалено" % (fb["name"], ex))
    print("освобождено %.2f ГБ; свободно теперь %.1f ГБ" % (tot, free_gb())); return 0
if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
