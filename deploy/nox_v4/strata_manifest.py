# -*- coding: utf-8 -*-
"""SRV-MODEL-003-V4-01 / (-02 closure): полный Qwen4-Strata manifest: ровно один main pack + ровно одна PLE (+ tokenizer/template), опции по включённым функциям. stdlib.

Только манифест и проверка полноты (dry-run). Ничего не скачивается, inference не запускается, K1 не мерили.
Правила:
  * без PLE комплект = ARTIFACT_INCOMPLETE; vision/MTP/Loop не обязательны для text-only;
  * выбран ровно один main pack и одна PLE; архивные варианты в hot budget не входят; две PLE / два pack = INVALID;
  * при включении MTP/vision/Loop соответствующий полный совместимый набор становится обязательным; tokenizer/template входят в closure (того же revision);
  * размеры — size-on-disk; host RAM / device VRAM / peak — отдельные категории, UNMEASURED до замера на K1; «49.84 GB» не объявляется ни VRAM fit, ни отказом.
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v4common as V

HERE = os.path.dirname(os.path.abspath(__file__))


def load(path=None):
    m = V.jload(path or os.path.join(HERE, "strata_qwen4_manifest.json"))
    if not m: raise FileNotFoundError("strata manifest")
    return m


def resolve(profile, m=None):
    """profile: dict(pack='ultra'|'balanced', ple='q4'|'q8', mtp=False, vision=False, loop=False, tokenizer_pinned=False, runtime_kernels=[...]).
    -> dict(status, files, disk_gb, missing, errors, categories)."""
    m = m or load(); errors, missing, files = [], [], []
    packs = profile.get("pack"); ples = profile.get("ple")
    packs = packs if isinstance(packs, (list, tuple)) else ([packs] if packs else []); ples = ples if isinstance(ples, (list, tuple)) else ([ples] if ples else [])
    for p in packs:
        if p not in m["packs"] or not m["packs"][p].get("in_scope", True): errors.append("pack %r вне сравнения Листа 4 (разрешены balanced/ultra)" % (p,))
    if len(packs) > 1: errors.append("выбрано %d main pack — нужен ровно один (архивные варианты не входят в hot budget)" % len(packs))
    if len(ples) > 1: errors.append("выбрано %d PLE — нужна ровно одна" % len(ples))
    for q in ples:
        if q not in m["ple"]: errors.append("неизвестная PLE %r" % (q,))
    if not packs: missing.append("main pack")
    if not ples: missing.append("PLE (без неё комплект ARTIFACT_INCOMPLETE)")
    if len(packs) == 1 and packs[0] in m["packs"] and not errors: files.append(dict(m["packs"][packs[0]], role="main_pack"))
    if len(ples) == 1 and ples[0] in m["ple"]: files.append(dict(m["ple"][ples[0]], role="ple"))
    feats = []
    for f in ("mtp", "vision", "loop"):
        if profile.get(f):
            o = m["optional"][f]; files.append(dict(o, role="optional:" + f)); feats.append(f)
            if f == "mtp" and "mtp" not in (profile.get("runtime_kernels") or []): errors.append("MTP включён без runtime kernel (profile.runtime_kernels)")
            if f == "vision" and not profile.get("vision_probe_receipt"): errors.append("vision включён без фактического probe (запись vision enabled не появляется до probe)")
            if f == "loop" and o.get("auto_enable") is False and not profile.get("loop_explicit"): errors.append("Loop не включается автоматически как ускорение (нужен явный loop_explicit)")
        if profile.get(f + "_revision") and profile.get(f + "_revision") != profile.get("revision", profile.get(f + "_revision")): errors.append("%s другой ревизии, чем main pack" % f)
    if not profile.get("tokenizer_pinned"): missing.append("tokenizer/template того же revision (closure)")
    if profile.get("tokenizer_from") and packs and profile["tokenizer_from"] != packs[0]: errors.append("tokenizer от другого pack (%s != %s)" % (profile["tokenizer_from"], packs[0]))
    disk = round(sum(f["size_gb"] for f in files), 2); main_set = round(sum(f["size_gb"] for f in files if f["role"] in ("main_pack", "ple")), 2)
    status = "INVALID" if errors else ("ARTIFACT_INCOMPLETE" if missing else "COMPLETE")
    return dict(status=status, features=feats, files=[dict(file=f["file"], role=f["role"], size_gb=f["size_gb"], sha256=f["sha256"], sha256_status=f["sha256_status"]) for f in files],
                disk_gb_total=disk, disk_gb_main_plus_ple=main_set, missing=missing, errors=errors,
                categories=dict(disk_gb=disk, host_ram="UNMEASURED", device_vram="UNMEASURED", peak="UNMEASURED (cache, буферы, transient загрузка — замер на K1)"), fit_claim=None)


def disk_sets(m=None):
    """4 базовых дисковых комплекта main+одна PLE (signed disk sets, не VRAM)."""
    m = m or load(); out = {}
    for p in ("balanced", "ultra"):
        for q in ("q4", "q8"):
            out["%s+%s" % (p, q)] = round(m["packs"][p]["size_gb"] + m["ple"][q]["size_gb"], 2)
    return out


def mode_profiles(m=None):
    """Отдельные профили text-only / tool / vision / MTP из ОДНОГО манифеста; closure пересчитывается при включении флага."""
    base = dict(pack="ultra", ple="q8", tokenizer_pinned=False)
    return dict(text_only=resolve(base, m), tool=resolve(dict(base), m), vision=resolve(dict(base, vision=True), m), mtp=resolve(dict(base, mtp=True), m))


def validate_listing(profile, present, m=None):
    """Dry-run проверка набора на диске. present: {file: {size_gb?|bytes?, sha256?}}. Отсутствие любого файла closure -> ARTIFACT_INCOMPLETE."""
    r = resolve(dict(profile, tokenizer_pinned=True), m); gone = []; badsha = []
    for f in r["files"]:
        p = present.get(f["file"])
        if p is None: gone.append(f["file"]); continue
        if p.get("sha256") and p["sha256"] != f["sha256"]: badsha.append(f["file"])
    status = "BLOCKED" if (r["status"] == "INVALID" or badsha) else ("ARTIFACT_INCOMPLETE" if gone else "COMPLETE")
    return dict(status=status, absent=gone, sha_mismatch=badsha, resolved=r["status"])


def download_plan(profile, m=None):
    """План докачки БЕЗ скачивания: файлы, размеры, статус гейта."""
    m = m or load(); r = resolve(dict(profile, tokenizer_pinned=True), m)
    return dict(files=[dict(file=f["file"], size_gb=f["size_gb"]) for f in r["files"]], total_gb=r["disk_gb_total"], gate="ЖДЁТ owner_consent.json (гейт 4: HF/GPU-тир/докачка); не качать", status=r["status"])


if __name__ == "__main__":
    m = load(); print(json.dumps(dict(disk_sets=disk_sets(m), profiles={k: dict(status=v["status"], disk_gb=v["disk_gb_total"]) for k, v in mode_profiles(m).items()}), ensure_ascii=False))
