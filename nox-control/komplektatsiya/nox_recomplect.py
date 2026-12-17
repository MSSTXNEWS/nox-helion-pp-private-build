#!/usr/bin/env python3
# NOX HELION K1 — пересборка комплектации 17.12.2026 (BODY Inkling + каскад). Python 3.10-совместимо.
# Фазы: plan | stop | purge | download | link | start | optimize | rollback | all
# По умолчанию ничего не меняет. Разрушающие фазы требуют флаг И файл-подтверждение владельца
#   /workspace/nox/channel/OWNER_OK_RECOMPLECT  (создаёт владелец командой touch).
# Нет новых тестов/бенчмарков. Приоритет чата и STOP сохраняются. Удаление = карантин (mv), окончательно — только purge --final.
import argparse, json, os, re, shutil, subprocess, sys, time, hashlib, glob

NOX = "/workspace/nox"; MODELS = NOX + "/models"; CH = NOX + "/channel"
OWNER_OK = CH + "/OWNER_OK_RECOMPLECT"
RESERVE_SSD_GIB = 22; RESERVE_VRAM_GIB = 3; RESERVE_RAM_GIB = 10
TS = time.strftime("%Y%m%dT%H%M%S")
QUAR = NOX + "/_quarantine_" + TS
LOG = CH + "/recomplect_%s.log" % TS
MANIFEST_URL_DEFAULT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "komplektatsiya.manifest.json")

# Что НЕЛЬЗЯ трогать никогда (уникальные обученные веса, действующее тело, служебное).
KEEP = [
    "trained_synergy/body_inkling2_prime_v11", "trained_synergy/decision4_text",
    "trained_synergy/translation_quality7", "ROLES.json",
    # уникальные обученные веса и данные — никогда (MASTER BODY §17: не удалять уникальные данные)
    "synergy37", "synergy39", "selected_synergy", "nox-warm-050", "nox-warm-ru", "nano_lora", "living", "mind_nano",
    # роли вне основного каскада (память, зрение, аудио, критики, генерация) — остаются до своей сверки
    "memory", "vision", "voice", "audio", "tts", "vad", "guard", "judge", "emotion", "flux", "legal", "svod", "cascade17",
]
PROTECT_PROGRAMS = ["nox_drive_channel", "caddy", "cron", "instance_portal", "tunnel_manager",
                    "nox_web_chat_auth", "nox_web_chat_tunnel", "nox_web_chat_url"]  # только связь; остальное nox_* отключается

def log(*a):
    s = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a)
    print(s, flush=True)
    try:
        os.makedirs(CH, exist_ok=True)
        open(LOG, "a").write(s + "\n")
    except Exception:
        pass

def sh(cmd, check=False, timeout=600):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    if check and r.returncode:
        raise RuntimeError("%s -> rc=%s %s" % (cmd, r.returncode, r.stderr[-300:]))
    return r

def free_gib():
    st = os.statvfs(NOX); return st.f_bavail * st.f_frsize / 2**30

def need_owner(phase):
    if not os.path.exists(OWNER_OK):
        log("ОТКАЗ: фаза '%s' меняет сервер; нет %s (владелец: touch этого файла)" % (phase, OWNER_OK)); sys.exit(3)
    for stop in ("/run/nox/STOP", NOX + "/STOP"):
        if os.path.exists(stop):
            log("STOP активен (%s) — выхожу" % stop); sys.exit(4)

def load_manifest(path):
    m = json.load(open(path))
    return m

def dir_size(p):
    r = sh("du -sb %s 2>/dev/null | cut -f1" % shq(p)); 
    try: return int(r.stdout.strip() or 0)
    except Exception: return 0

def shq(s):
    return "'" + str(s).replace("'", "'\\''") + "'"

def in_use_paths():
    """Файлы весов, открытые/смапленные живыми процессами (не удаляем)."""
    used = set()
    for p in glob.glob("/proc/[0-9]*"):
        try:
            for ln in open(p + "/maps"):
                m = re.search(r"(/workspace/nox/models/\S+)", ln)
                if m: used.add(m.group(1))
            for fd in os.listdir(p + "/fd"):
                try:
                    t = os.readlink("%s/fd/%s" % (p, fd))
                    if t.startswith(MODELS): used.add(t)
                except Exception: pass
            cmd = open(p + "/cmdline").read().replace("\0", " ")
            for m in re.finditer(r"(/workspace/nox/models/\S+)", cmd): used.add(m.group(1))
        except Exception:
            continue
    return used

def is_keep(rel):
    return any(rel == k or rel.startswith(k + "/") or k.startswith(rel + "/") for k in KEEP)

def top_entries():
    out = []
    for name in sorted(os.listdir(MODELS)):
        full = os.path.join(MODELS, name)
        out.append(name)
    return out

def phase_plan(a, m):
    used = in_use_paths()
    rows = []; remove = []; keep = []
    for name in top_entries():
        full = os.path.join(MODELS, name)
        sz = dir_size(full)
        # вложенный trained_synergy смотрим по подпапкам
        subs = [name] if name != "trained_synergy" else ["trained_synergy/" + s for s in sorted(os.listdir(full))]
        for rel in subs:
            f = os.path.join(MODELS, rel); s = dir_size(f)
            busy = any(u.startswith(f) for u in used)
            if is_keep(rel) or busy:
                keep.append({"path": rel, "gib": round(s / 2**30, 2), "why": "KEEP" if is_keep(rel) else "IN_USE"})
            else:
                remove.append({"path": rel, "gib": round(s / 2**30, 2)})
    need = sum(e.get("size_gib", 0) for e in m["cascade"] if e.get("repo") and not e.get("present"))
    free_after = free_gib() + sum(r["gib"] for r in remove)
    plan = {"ts": TS, "free_now_gib": round(free_gib(), 1), "keep": keep, "remove_candidates": remove,
            "download_need_gib": round(need, 1), "free_after_purge_gib": round(free_after, 1),
            "reserve_ssd_gib": RESERVE_SSD_GIB,
            "fits": free_after - need >= RESERVE_SSD_GIB,
            "unresolved": [e["role"] for e in m["cascade"] if not e.get("repo") and not e.get("present")]}
    open(CH + "/recomplect_plan.json", "w").write(json.dumps(plan, ensure_ascii=False, indent=1))
    log("PLAN:", json.dumps({k: plan[k] for k in ("free_now_gib", "download_need_gib", "free_after_purge_gib", "fits", "unresolved")}, ensure_ascii=False))
    for r_ in sorted(remove, key=lambda x: -x["gib"]): log("  удалить?", r_["path"], r_["gib"], "ГиБ")
    log("remove_candidates=%d keep=%d (см. %s/recomplect_plan.json)" % (len(remove), len(keep), CH))
    return plan


def ensure_hf(extra=""):
    """pip на K1 старый: флаг --break-system-packages может не поддерживаться -> пробуем без него."""
    try:
        import huggingface_hub  # noqa
        if not extra: return
        import hf_transfer  # noqa
        return
    except ImportError:
        pass
    pk = "huggingface_hub" + (" hf_transfer" if extra else "")
    for cmd in ("python3 -m pip install -q " + pk,
                "python3 -m pip install -q --break-system-packages " + pk,
                "pip install -q " + pk):
        try:
            sh(cmd, check=True); return
        except Exception as ex:
            log("pip fail:", str(ex)[:120])
    raise RuntimeError("не удалось поставить huggingface_hub")


def phase_resolve(a, m):
    """Read-only: ищет на HF репозитории для ролей без repo. Берёт только однозначное совпадение, иначе HOLD + список кандидатов."""
    ensure_hf()
    from huggingface_hub import HfApi
    api = HfApi(); out = {}
    for e in m["cascade"]:
        if e.get("present") or e.get("repo"): continue
        toks = [t.lower() for t in e.get("must_tokens", [])]
        cands = {}
        for q in e.get("search", []):
            try:
                for mi in api.list_models(search=q, limit=40):
                    mid = mi.id.lower()
                    if all(t in mid for t in toks): cands[mi.id] = 1
            except Exception as ex:
                log("search error", q, str(ex)[:120])
        good = []
        for rid in cands:
            try:
                fs = api.list_repo_files(rid)
            except Exception:
                continue
            pat = e.get("file_pattern", "")
            hit = [f for f in fs if f.lower().endswith(".gguf") and re.search(pat, f)]
            if hit: good.append((rid, hit))
        out[e["role"]] = [{"repo": r, "files": h[:6]} for r, h in good]
        if len(good) == 1:
            e["repo"] = good[0][0]; log("RESOLVED", e["role"], "->", e["repo"], good[0][1][:2])
        else:
            log("HOLD", e["role"], "кандидатов:", len(good), [g[0] for g in good][:6])
    json.dump(out, open(CH + "/recomplect_resolve.json", "w"), ensure_ascii=False, indent=1)
    json.dump(m, open(CH + "/recomplect_manifest_resolved.json", "w"), ensure_ascii=False, indent=1)  # только для справки

def phase_stop(a, m):
    need_owner("stop")
    r = sh("supervisorctl status"); stopped = []
    for ln in r.stdout.splitlines():
        p = ln.split()
        if len(p) > 1 and p[1] == "RUNNING" and p[0].startswith("nox_") and p[0] not in PROTECT_PROGRAMS:
            sh("supervisorctl stop " + p[0]); stopped.append(p[0]); log("stop", p[0])
    log("BODY :8104 не останавливаю (цель — тот же Inkling Prime); чат остаётся доступным")
    json.dump({"stopped": stopped, "ts": TS}, open(CH + "/recomplect_stopped.json", "w"))

def phase_purge(a, m):
    need_owner("purge")
    plan = json.load(open(CH + "/recomplect_plan.json"))
    used = in_use_paths(); moved = []
    os.makedirs(QUAR, exist_ok=True)
    for e in plan["remove_candidates"]:
        src = os.path.join(MODELS, e["path"])
        if not os.path.exists(src): continue
        if any(u.startswith(src) for u in used): log("SKIP in-use", e["path"]); continue
        dst = os.path.join(QUAR, e["path"].replace("/", "__"))
        shutil.move(src, dst); moved.append({"from": src, "to": dst}); log("quarantine", e["path"])
    json.dump(moved, open(QUAR + "/MOVED.json", "w"), indent=1)
    log("карантин:", QUAR, "свободно ГиБ:", round(free_gib(), 1))
    if a.final:
        for d in sorted(glob.glob(NOX + "/_quarantine_*")):
            shutil.rmtree(d); log("УДАЛЕНО окончательно", d)

def phase_rollback(a, m):
    need_owner("rollback")
    d = sorted(glob.glob(NOX + "/_quarantine_*"))[-1]
    for e in json.load(open(d + "/MOVED.json")):
        if os.path.exists(e["to"]): shutil.move(e["to"], e["from"]); log("restore", e["from"])

def phase_download(a, m):
    need_owner("download")
    try:
        ensure_hf("x")
    except Exception as ex:
        log("hf_transfer недоступен, ставлю только hub:", str(ex)[:100]); ensure_hf()
    from huggingface_hub import snapshot_download, HfApi
    try:
        import hf_transfer  # noqa
        os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "1"
    except ImportError:
        pass
    api = HfApi(); receipts = []
    from concurrent.futures import ThreadPoolExecutor
    jobs = []; budget = free_gib()
    for e in m["cascade"]:
        only = os.environ.get("RECOMPLECT_ONLY", "")
        if only and e["role"] not in only.split(","): continue
        if e.get("present") or not e.get("repo"):
            log("пропуск", e["role"], "(есть или repo не подтверждён)"); continue
        info = api.model_info(e["repo"], revision=e.get("revision") or None, files_metadata=True)
        pat = e.get("file_pattern")
        files = [s2 for s2 in info.siblings if not pat or re.search(pat, s2.rfilename)]
        size = sum((s2.size or 0) for s2 in files) / 2**30
        if budget - size < RESERVE_SSD_GIB:
            log("СТОП: не хватает места для", e["role"], round(size, 1), "ГиБ при резерве", RESERVE_SSD_GIB); continue
        budget -= size
        jobs.append((e, info, files, size))
    per = max(1, int(a.workers) // max(1, len(jobs)))
    def one(j):
        e, info, files, size = j
        dst = os.path.join(MODELS, "cascade17", e["role"].replace("/", "_"))
        log("download", e["role"], e["repo"], round(size, 1), "ГиБ потоков:", per, "->", dst)
        snapshot_download(e["repo"], revision=info.sha, local_dir=dst, allow_patterns=[f.rfilename for f in files], max_workers=per)
        out = []
        for f in files:
            h = hashlib.sha256(); fp = os.path.join(dst, f.rfilename)
            with open(fp, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 24), b""): h.update(chunk)
            out.append({"role": e["role"], "file": fp, "sha256": h.hexdigest(), "repo": e["repo"], "rev": info.sha})
        return out
    os.environ["HF_XET_HIGH_PERFORMANCE"] = "1"
    with ThreadPoolExecutor(max_workers=max(1, len(jobs))) as ex:
        for res in ex.map(one, jobs): receipts += res
    rp = CH + "/recomplect_download_receipts.json"
    try: old = json.load(open(rp))
    except Exception: old = []
    keep_old = [r for r in old if r["role"] not in {x["role"] for x in receipts}]
    json.dump(keep_old + receipts, open(rp, "w"), indent=1)
    log("загрузка завершена, квитанции:", len(receipts))

def phase_link(a, m):
    need_owner("link")
    mm = NOX + "/control_repo/deploy/model_map.json"
    if os.path.exists(mm):
        shutil.copy2(mm, mm + ".bak_" + TS); log("backup", mm)
    rolesf = MODELS + "/ROLES.json"
    if os.path.exists(rolesf): shutil.copy2(rolesf, rolesf + ".bak_" + TS)
    roles = {"updated": TS, "BODY": m["cascade"][0]["model"], "cascade": {e["role"]: e["model"] for e in m["cascade"]}}
    json.dump(roles, open(rolesf, "w"), ensure_ascii=False, indent=1)
    json.dump(m, open(NOX + "/control_repo/deploy/model_map_cascade_v17.json", "w"), ensure_ascii=False, indent=1)
    log("ROLES.json и model_map_cascade_v17.json записаны; старый model_map сохранён как .bak_" + TS)

def phase_start(a, m):
    need_owner("start")
    # Резидентом поднимаем только BODY (VRAM). Остальные — через существующий nox_model_manager (WARM по lease).
    sh("supervisorctl start all", timeout=300)
    log("supervisor start all; BODY должен подняться штатным скриптом (launch_all/fix_body). Проверка :8104 ->",
        sh("curl -s -m 5 -o /dev/null -w '%{http_code}' http://127.0.0.1:8104/health").stdout)

def phase_optimize(a, m):
    need_owner("optimize")
    # Только конфигурация, без бенчмарков: KV q8_0, flash-attn, mmap, потоки по числу ядер, hf_transfer.
    cores = os.cpu_count() or 4
    cfg = {"llama_flags": "-ngl 99 -fa on -ctk q8_0 -ctv q8_0 --load-mode mmap -t %d --parallel 6" % max(4, cores // 2),
           "download_workers": 8, "ssd_reserve_gib": RESERVE_SSD_GIB, "vram_reserve_gib": RESERVE_VRAM_GIB,
           "ram_reserve_gib": RESERVE_RAM_GIB, "profiles": {"normal": 35, "idle": 50}}
    json.dump(cfg, open(NOX + "/state/recomplect_optimize.json", "w"), indent=1)
    log("optimize-конфиг записан:", cfg["llama_flags"])

PHASES = {"plan": phase_plan, "resolve": phase_resolve, "stop": phase_stop, "purge": phase_purge, "download": phase_download,
          "link": phase_link, "start": phase_start, "optimize": phase_optimize, "rollback": phase_rollback}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=list(PHASES) + ["all"])
    ap.add_argument("--manifest", default=MANIFEST_URL_DEFAULT)
    ap.add_argument("--final", action="store_true", help="purge: окончательно удалить карантин")
    ap.add_argument("--workers", default="100")
    a = ap.parse_args()
    m = load_manifest(a.manifest)
    order = ["plan", "resolve", "stop", "purge", "download", "link", "start", "optimize"] if a.phase == "all" else [a.phase]
    for ph in order:
        if ph == "resolve" and a.phase == "all" and all(e.get("present") or e.get("repo") for e in m["cascade"]):
            log("=== resolve пропущен: все репозитории закреплены в манифесте"); continue
        log("=== фаза", ph)
        if ph == "purge" and a.phase == "all": a.final = True
        PHASES[ph](a, m)
        if ph == "plan" and a.phase == "all":
            p = json.load(open(CH + "/recomplect_plan.json"))
            if p["unresolved"]:
                log("ОСТАНОВ: нерешённые роли %s" % p["unresolved"]); break
            if not p["fits"]:
                log("ВНИМАНИЕ: все роли не поместятся при резерве; download возьмёт по очереди, пока хватает места")

if __name__ == "__main__":
    main()
