#!/usr/bin/env python3
"""nox_lymph_guard — служба 24/7 (supervisor). Цикл ~45 с: диск /workspace/nox >= start_pct (85) -> выносит перекачиваемые веса по одному (самые холодные первыми)
пока <= target_pct (75). Вес удаляется ТОЛЬКО если: не занят (/proc fd+maps), не в защите (тело, CPU-службы ролей), и есть
 (а) verified-источник докачки (HF-ревизия + LFS sha256 + локальный sha256 + HEAD 200) ИЛИ (б) sha-подтверждённая копия на ПК (PUT через туннель 127.0.0.1:18765, проверка sha256 на ПК; нужен nox_pc_share_v2).
Иначе вес ОСТАЁТСЯ и пишется в state/lymph_guard_need_owner.json. Никакого массового rm. Обучение/деньги/ключи не затрагивает.
Конфиг state/lymph_guard.json: enabled, start_pct, target_pct, alarm_pct, interval_s, mirror_pc (копировать на ПК и verified-веса), dry."""
import os, sys, json, time, re, shutil, hashlib, http.client, importlib.util, traceback
R = os.environ.get("NOX_ROOT", "/workspace/nox"); ST = R + "/state"; HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("nox_refetch", HERE + "/nox_refetch.py"); RF = importlib.util.module_from_spec(spec); spec.loader.exec_module(RF)
LOG = R + "/control_reports/lymph_guard.txt"; PC = ("127.0.0.1", 18765)
PROTECT = {"body", "body-mtp", "qwen3-embed-4b", "qwen3-reranker-4b", "qwen3-4b-thinking-2507", "arch-router-1.5b", "query-expander-1.7b", "sweep-next-edit-1.5b",
           "coderankembed-gguf", "qwen3-vl-8b", "qwen3-vl-8b-mmproj", "silero-vad"}
def log(*a):
    s = time.strftime("%F %T ") + " ".join(str(x) for x in a)
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True); L = open(LOG).read().split("\n")[-400:] if os.path.exists(LOG) else []
        open(LOG, "w").write("\n".join(L + [s]).lstrip("\n") + "\n")
    except Exception: pass
    print(s, flush=True)
def cfg():
    c = {"enabled": False, "start_pct": 85, "target_pct": 75, "alarm_pct": 95, "interval_s": 45, "mirror_pc": False, "dry": True}
    try: c.update(json.load(open(ST + "/lymph_guard.json")))
    except Exception: pass
    # The canonical cleanup owner is nox_lymph_daemon.py. Legacy guard is advisory-only:
    # never let a second worker delete weights, even if an old config has enabled=true.
    c["enabled"] = False
    c["dry"] = True
    try: c["protect"] = set(c.get("protect", [])) | PROTECT
    except Exception: c["protect"] = PROTECT
    return c
def pct():
    u = shutil.disk_usage(R); return 100.0 * u.used / u.total, u.free / 1e9
def pc_json(method, path, t=8):
    try:
        c = http.client.HTTPConnection(*PC, timeout=t); c.request(method, path); r = c.getresponse(); b = r.read()
        return r.status, (json.loads(b) if b[:1] in b"[{" else None)
    except Exception: return None, None
def pc_up(): return pc_json("GET", "/backups/")[0] == 200
def pc_name(model, file):
    n = re.sub(r"[^A-Za-z0-9._-]", "_", "%s__%s" % (model, os.path.basename(file)))
    return n if len(n) <= 120 else n[:100] + "_" + hashlib.sha256(n.encode()).hexdigest()[:19]
def pc_put(name, entry):
    """копирует файлы модели на ПК (/backups/<имя>), проверяет sha256 на ПК. Возвращает True, если ВСЕ файлы подтверждены по sha."""
    base = os.path.join(R, entry["path"]); allok = True; entry.setdefault("pc_files", {})
    for f in entry["files"]:
        fn = pc_name(name, f["file"]); p = os.path.join(base, f["file"])
        st, lst = pc_json("GET", "/backups/"); have = next((x for x in (lst or []) if x["name"] == fn), None)
        if not have or have["size"] != f["size"]:
            if have: log("PC: имя занято другим размером, пропуск", fn); allok = False; continue
            try:
                c = http.client.HTTPConnection(*PC, timeout=7200); c.putrequest("PUT", "/backups/" + fn); c.putheader("Content-Length", str(f["size"])); c.endheaders()
                with open(p, "rb") as fh:
                    for b in iter(lambda: fh.read(4 << 20), b""): c.send(b)
                r = c.getresponse(); r.read()
                if r.status not in (201, 409): log("PC PUT", fn, "status", r.status); allok = False; continue
            except Exception as ex: log("PC PUT ошибка", fn, type(ex).__name__); allok = False; continue
        st, j = pc_json("GET", "/backups/%s?sha256=1" % fn, t=1800)
        sv = bool(st == 200 and j and j.get("sha256") == f["local_sha256"] and j.get("size") == f["size"])
        entry["pc_files"][f["file"]] = {"name": fn, "size": f["size"], "sha_verified": sv, "time": time.strftime("%FT%TZ", time.gmtime())}
        if not sv: log("PC: sha не подтверждён (нужен nox_pc_share_v2?)", fn); allok = False
    return allok
def need_owner(name, why, gb):
    f = ST + "/lymph_guard_need_owner.json"
    try: d = json.load(open(f))
    except Exception: d = {}
    d[name] = {"why": why, "gb": round(gb, 2), "ts": time.strftime("%FT%TZ", time.gmtime())}; json.dump(d, open(f, "w"), ensure_ascii=False, indent=1)
def age(fs):
    return time.time() - max(max(os.stat(x).st_atime, os.stat(x).st_mtime) for x in fs)
def one_pass(c):
    cands = []
    for e in json.load(open(RF.MAP)):
        if e["name"] in c["protect"]: continue
        fs = RF.local_files(e)
        if fs: cands.append((age(fs), sum(os.path.getsize(x) for x in fs), e, fs))
    cands.sort(key=lambda x: -x[0]); freed = 0.0
    for ag, sz, e, fs in cands:
        p, _ = pct()
        if p <= c["target_pct"]: break
        n = e["name"]
        if RF.busy(fs): continue
        try:
            _no = json.load(open(ST + "/lymph_guard_need_owner.json")).get(n)
            if _no and time.time() - time.mktime(time.strptime(_no["ts"], "%Y-%m-%dT%H:%M:%SZ")) + time.timezone < 6 * 3600: continue   # недавно признан «нужен владелец» — не пересчитывать
        except Exception: pass
        try:
            RF.build(n); m = RF.load(); en = m["entries"][n]
            if c["dry"]: log("DRY: вынес бы", n, "%.1f ГБ verified=%s" % (sz / 1e9, en["verified"])); continue
            if en["verified"]:
                if c.get("mirror_pc") and pc_up(): pc_put(n, en); m["entries"][n] = en; RF.save(m)
                RF.evict(n); freed += sz; log("ВЫНЕС", n, "%.1f ГБ источник=HF rev=%s" % (sz / 1e9, en["revision"])); continue
            if pc_up() and pc_put(n, en):
                m["entries"][n] = en; RF.save(m); RF.evict(n, allow_pc=True); freed += sz; log("ВЫНЕС", n, "%.1f ГБ копия=ПК sha подтверждён" % (sz / 1e9)); continue
            m["entries"][n] = en; RF.save(m); need_owner(n, "нет verified-источника HF и нет sha-подтверждённой копии на ПК (туннель %s)" % ("есть" if pc_up() else "НЕТ"), sz / 1e9)
        except SystemExit as ex: log("ОТКАЗ", n, str(ex)[:120])
        except Exception as ex: log("ОШИБКА", n, type(ex).__name__, str(ex)[:100])
    return freed
def main():
    log("nox_lymph_guard старт pid=%d" % os.getpid())
    while True:
        try:
            c = cfg(); p, fr = pct()
            open(ST + "/lymph_guard.hb", "w").write("%d %.1f%% free=%.1fG\n" % (time.time(), p, fr))
            import subprocess
            if subprocess.run(["pgrep", "-f", "nox_refetch.py.*(sweep|evict|build)"], capture_output=True).returncode == 0: time.sleep(30); continue   # не мешать разовому sweep/слоту
            if c["enabled"] and p >= c["start_pct"]:
                log("диск %.1f%% (своб %.1f ГБ) >= %d%% — вынос до %d%%" % (p, fr, c["start_pct"], c["target_pct"]))
                f = one_pass(c); p2, fr2 = pct(); log("проход: вынесено %.1f ГБ, диск %.1f%% (своб %.1f ГБ), ПК-туннель=%s" % (f / 1e9, p2, fr2, pc_up()))
                if p2 >= c["alarm_pct"]: json.dump({"ts": time.strftime("%FT%TZ", time.gmtime()), "pct": p2, "free_gb": fr2}, open(ST + "/lymph_guard_alarm.json", "w")); log("ТРЕВОГА: %.1f%% >= %d%% — нужен владелец (state/lymph_guard_need_owner.json)" % (p2, c["alarm_pct"]))
        except Exception: log("цикл:", traceback.format_exc()[-300:])
        time.sleep(max(30, min(60, int(cfg()["interval_s"]))))
if __name__ == "__main__": main()
