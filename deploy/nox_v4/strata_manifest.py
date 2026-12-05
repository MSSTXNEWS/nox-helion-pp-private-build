# -*- coding: utf-8 -*-
"""SRV-MODEL-003-V4-01 / (-02 closure): полный Qwen4-Strata manifest: ровно один main pack + ровно одна PLE (+ tokenizer/template), опции по включённым функциям. stdlib.

Только манифест и проверка полноты (dry-run). Ничего не скачивается, inference не запускается, K1 не мерили.
Правила:
  * без PLE комплект = ARTIFACT_INCOMPLETE; vision/MTP/Loop не обязательны для text-only;
  * выбран ровно один main pack и одна PLE; архивные варианты в hot budget не входят; две PLE / два pack = INVALID;
  * при включении MTP/vision/Loop соответствующий полный совместимый набор становится обязательным; tokenizer/template входят в closure (того же revision);
  * размеры — size-on-disk; host RAM / device VRAM / peak — отдельные категории, UNMEASURED до замера на K1; «49.84 GB» не объявляется ни VRAM fit, ни отказом.
"""
import hashlib, json, os, re, stat, sys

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
    return dict(status=status, verified_local=False, features=feats, files=[dict(file=f["file"], role=f["role"], size_gb=f["size_gb"], sha256=f["sha256"], sha256_status=f["sha256_status"]) for f in files],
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
    """Check declared metadata only; even exact claims cannot verify local contents."""
    r = resolve(profile, m); gone, badsha, bad_metadata = [], [], []
    for f in r["files"]:
        p = present.get(f["file"])
        if p is None:
            gone.append(f["file"])
        elif not isinstance(p, dict):
            bad_metadata.append(f["file"])
        elif "sha256" in p and p["sha256"] != f["sha256"]:
            badsha.append(f["file"])
    blocked = r["status"] == "INVALID" or badsha or bad_metadata
    status = ("BLOCKED" if blocked else "ARTIFACT_INCOMPLETE"
              if gone or r["missing"] else "LISTING_ONLY")
    return dict(status=status, absent=gone, sha_mismatch=badsha,
                invalid_metadata=bad_metadata, resolved=r["status"], verified_local=False)


def verify_local(profile, directory, m=None):
    """Verify actual local byte counts and SHA256 against independently pinned source metadata.

    A verified manifest revision is a full 40-hex source commit. All records must
    carry its revision, an exact positive byte count, a SHA256, and status
    SOURCE_PINNED, set by the source-metadata resolver (not the model card).
    tokenizer_template.files must enumerate specific pinned artifacts covering
    both roles, tokenizer and template (or tokenizer_template for a joint file).
    This is an artifact check, not a K1 runtime or memory measurement.
    """
    m = m or load()
    r = resolve(profile, m)
    problems = []
    if r["status"] != "COMPLETE":
        return dict(status="BLOCKED" if r["status"] == "INVALID" else "ARTIFACT_INCOMPLETE",
                    verified_local=False, errors=r["errors"], missing=r["missing"], files=[])
    revision = m["model"].get("revision")
    if (not isinstance(revision, str) or not re.fullmatch(r"[a-f0-9]{40}", revision)
            or profile.get("revision") != revision):
        problems.append("model_revision_not_pinned")
    closure = m.get("tokenizer_template", {}).get("files", [])
    roles = {a.get("role") for a in closure if isinstance(a, dict)} if isinstance(closure, list) else set()
    if not ({"tokenizer", "template"} <= roles or "tokenizer_template" in roles):
        problems.append("tokenizer_template_not_pinned")
    if problems:
        return dict(status="ARTIFACT_INCOMPLETE", verified_local=False, errors=problems, files=[])
    selected = {f["file"] for f in r["files"]}
    entries = [e for k in ("packs", "ple", "optional") for e in m[k].values() if e["file"] in selected] + closure
    names = set()
    for e in entries:
        name = e.get("file") if isinstance(e, dict) else None
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+", name) or name in (".", "..") or name in names:
            problems.append("invalid_artifact_name")
            continue
        names.add(name)
        sha = e.get("sha256")
        if (e.get("revision") != revision or e.get("sha256_status") != "SOURCE_PINNED"
                or type(e.get("bytes")) is not int or e["bytes"] <= 0
                or not isinstance(sha, str) or not re.fullmatch(r"[a-f0-9]{64}", sha)):
            problems.append("artifact_metadata_not_pinned:" + name)
    if problems:
        return dict(status="ARTIFACT_INCOMPLETE", verified_local=False, errors=problems, files=[])

    checked = []
    try:
        # Files must be regular files directly under this directory. No symlink follow,
        # and a nonblocking open prevents a special file from hanging the check.
        path = os.path.abspath(directory)
        if os.path.realpath(path) != path:
            raise OSError("artifact directory contains a symbolic link")
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            for e in entries:
                name = e["file"]
                try:
                    descriptor = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
                    with os.fdopen(descriptor, "rb") as obj:
                        first = os.fstat(obj.fileno())
                        if not stat.S_ISREG(first.st_mode) or first.st_size != e["bytes"]:
                            problems.append("artifact_size_or_type_mismatch:" + name)
                            continue
                        digest = hashlib.sha256()
                        for block in iter(lambda: obj.read(1024 * 1024), b""):
                            digest.update(block)
                        final = os.fstat(obj.fileno())
                        current = os.stat(name, dir_fd=fd, follow_symlinks=False)
                        stat_id = lambda x: (x.st_dev, x.st_ino, x.st_size, x.st_mtime_ns, x.st_ctime_ns)
                        if stat_id(first) != stat_id(final) or stat_id(final) != stat_id(current):
                            problems.append("artifact_changed:" + name)
                        elif digest.hexdigest() != e["sha256"]:
                            problems.append("artifact_sha256_mismatch:" + name)
                        else:
                            checked.append(dict(file=name, bytes=final.st_size, sha256=digest.hexdigest()))
                except OSError:
                    problems.append("artifact_unavailable:" + name)
            opened_root = os.fstat(fd)
            current_root = os.stat(path, follow_symlinks=False)
            if (opened_root.st_dev, opened_root.st_ino) != (current_root.st_dev, current_root.st_ino):
                problems.append("artifact_directory_changed")
        finally:
            os.close(fd)
    except OSError:
        problems.append("artifact_directory_unavailable")
    return dict(status="BLOCKED" if problems else "VERIFIED_LOCAL", verified_local=not problems,
                revision=revision, errors=problems, files=checked)


def download_plan(profile, m=None):
    """План докачки БЕЗ скачивания: файлы, размеры, статус гейта."""
    m = m or load(); r = resolve(profile, m)
    return dict(files=[dict(file=f["file"], size_gb=f["size_gb"]) for f in r["files"]], total_gb=r["disk_gb_total"], gate="ЖДЁТ owner_consent.json (гейт 4: HF/GPU-тир/докачка); не качать", status=r["status"], missing=r["missing"], verified_local=False)


if __name__ == "__main__":
    m = load(); print(json.dumps(dict(disk_sets=disk_sets(m), profiles={k: dict(status=v["status"], disk_gb=v["disk_gb_total"]) for k, v in mode_profiles(m).items()}), ensure_ascii=False))
