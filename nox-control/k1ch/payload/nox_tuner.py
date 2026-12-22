#!/usr/bin/env python3
"""NOX tuner v1 (канон v9.1, XXXIV.10 ECO): экономия и разгон рой-цикла по измерениям, без угадывания.
Читает квитанции selfloop (receipts/*-propose-*.json) и потребности (needs/*.json), считает по (вид задачи, модель):
доля PASS, медиана задержки, медиана длины кода. Пишет в state/route.json (сохраняя прежние ключи, прошлый файл -> route.prev.json):
  model            — глобально лучшая модель (читает и старый selfloop)
  by_kind[kind]    — {model, max_tokens, n, pass_rate, p50_s}  (читает selfloop v3.1+)
  eco              — сводка: экономия токенов за счёт max_tokens, число дублей задач, доля кэш-попаданий
Правила: рекомендация только при n >= TUNER_MIN_N (10) и pass_rate >= 0.6; иначе поле не трогается (честно: мало данных).
Лучшая = максимум PASS в секунду при pass_rate >= 0.6 (дешевле/быстрее при равном качестве). max_tokens = p90 длины успешных ответов x1.3, но не меньше 600.
Ничего не запускает, моделей не вызывает, живое дерево не трогает. Уступка: nice 19.
Запуск: python3 nox_tuner.py [--once|--loop]   (--loop раз в 15 мин, самопереэкзек при смене файла)
"""
import json, os, re, sys, time, glob, statistics, hashlib

ROOT = os.environ.get("NOX_ROOT", "/workspace/nox"); ST = os.path.join(ROOT, "staging")
MIN_N = int(os.environ.get("TUNER_MIN_N", "10")); MIN_PASS = float(os.environ.get("TUNER_MIN_PASS", "0.6"))


def jl(p):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return None


def analyze():
    needs = {}
    dup = {}
    for fp in glob.glob(os.path.join(ST, "needs", "*.json")):
        n = jl(fp)
        if not n:
            continue
        needs["P-" + re.sub(r"[^\w.-]", "_", str(n.get("id", "")))] = n.get("kind", "plan")
        key = hashlib.sha256((str(n.get("title", "")) + str(n.get("acceptance", ""))).encode()).hexdigest()[:16]
        dup.setdefault(key, []).append(n.get("id"))
    rows = {}
    for fp in glob.glob(os.path.join(ST, "receipts", "*-propose-*.json")):
        r = jl(fp)
        if not r or r.get("decision") not in ("PASS", "FAIL"):
            continue
        meta = r.get("model_meta") or {}
        m = meta.get("model")
        if not m:
            continue
        kind = needs.get(r.get("id"), "plan")
        prop = jl(os.path.join(ST, "proposals", str(r.get("id")) + ".json")) if r["decision"] == "PASS" else None
        rows.setdefault((kind, m), []).append((r["decision"] == "PASS", float(meta.get("latency_s") or 0), len((prop or {}).get("code", ""))))
    return rows, sum(len(v) - 1 for v in dup.values() if len(v) > 1)


def build(rows):
    stats = {}
    for (kind, m), v in rows.items():
        ok = [x for x in v if x[0]]
        lat = [x[1] for x in v if x[1] > 0]
        chars = sorted(x[2] for x in ok if x[2] > 0)
        p90 = chars[int(0.9 * (len(chars) - 1))] if chars else 0
        stats[(kind, m)] = {"n": len(v), "pass_rate": round(len(ok) / len(v), 3), "p50_s": round(statistics.median(lat), 2) if lat else None,
                            "max_tokens": max(600, int(p90 / 3 * 1.3)) if p90 else None}
    by_kind, allm = {}, {}
    for (kind, m), s in stats.items():
        a = allm.setdefault(m, [0, 0.0, 0.0]); a[0] += s["n"]; a[1] += s["n"] * s["pass_rate"]; a[2] += (s["p50_s"] or 0) * s["n"]
        if s["n"] < MIN_N or s["pass_rate"] < MIN_PASS or not s["p50_s"]:
            continue
        score = s["pass_rate"] / s["p50_s"]
        cur = by_kind.get(kind)
        if not cur or score > cur["score"]:
            by_kind[kind] = {"model": m, "max_tokens": s["max_tokens"], "n": s["n"], "pass_rate": s["pass_rate"], "p50_s": s["p50_s"], "score": round(score, 4)}
    best = None
    for m, (n, ok, lat) in allm.items():
        if n >= MIN_N and ok / n >= MIN_PASS and lat > 0:
            sc = (ok / n) / (lat / n)
            if not best or sc > best[1]:
                best = (m, sc, n)
    return stats, by_kind, best


def run():
    try:
        os.nice(19)
    except OSError:
        pass
    rows, dups = analyze()
    stats, by_kind, best = build(rows)
    p = os.path.join(ST, "state", "route.json"); os.makedirs(os.path.dirname(p), exist_ok=True)
    cur = jl(p) or {}
    if cur:
        try:
            open(os.path.join(ST, "state", "route.prev.json"), "w", encoding="utf-8").write(json.dumps(cur, ensure_ascii=False))
        except OSError:
            pass
    new = dict(cur)
    if best:
        new["model"] = best[0]
    if by_kind:
        new["by_kind"] = {k: {x: y for x, y in v.items() if x != "score"} for k, v in by_kind.items()}
    cache_dir = os.path.join(ST, "cache"); hits = jl(os.path.join(ST, "state", "cache_stats.json")) or {}
    new["eco"] = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "samples": sum(len(v) for v in rows.values()), "duplicate_needs": dups,
                  "decided": bool(best), "note": "мало данных: n<%d" % MIN_N if not best else "по измерению",
                  "cache_files": len(os.listdir(cache_dir)) if os.path.isdir(cache_dir) else 0, "cache_hits": hits.get("hits", 0)}
    tmp = p + ".tmp"; open(tmp, "w", encoding="utf-8").write(json.dumps(new, ensure_ascii=False, indent=1)); os.replace(tmp, p)
    rc = {"kind": "tuner", "v": "1.0", "status": "PASS", "chosen": best[0] if best else None, "by_kind": list(by_kind), "eco": new["eco"],
          "stats": {"%s|%s" % k: v for k, v in stats.items()}}
    os.makedirs(os.path.join(ST, "receipts"), exist_ok=True)
    json.dump(rc, open(os.path.join(ST, "receipts", "TUNE-%s.json" % time.strftime("%Y%m%d%H%M%S")), "w"), ensure_ascii=False, indent=1)
    return rc


if __name__ == "__main__":
    if "--loop" in sys.argv:
        m0 = os.path.getmtime(__file__)
        while not any(os.path.exists(b) for b in (os.path.join(ROOT, "state", "STOP"), os.path.join(ST, "STOP"))):
            print(json.dumps(run(), ensure_ascii=False)[:400], flush=True)
            for _ in range(15):
                time.sleep(60)
            if os.path.getmtime(__file__) != m0:
                os.execv(sys.executable, [sys.executable] + sys.argv)
    else:
        print(json.dumps(run(), ensure_ascii=False, indent=1))
