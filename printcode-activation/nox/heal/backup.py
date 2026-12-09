"""CAN-BLK-029 BACKUP_RESTORE: поколения снимков состояния с CRC и проверкой восстановления. Готовность: TL2 (K1: restore-тест на реальном state).

backup_state(dest) копирует состояние ЯДРА (taskadmin.sqlite через sqlite3 backup API, journal.jsonl, effects.jsonl, proposals/, memory/)
в dest/gen_<N>/ и пишет manifest.json: SHA256+CRC32 каждого файла, номер поколения, хеш предыдущего поколения (цепь).
Секреты (ключ владельца, nox_config.json, *.key) НЕ копируются. verify_generation() сверяет файлы с манифестом;
restore_check() восстанавливает во ВРЕМЕННЫЙ каталог и проверяет: sqlite integrity_check + цепь журнала. Перезапись живого state — только владелец (restore() не вызывается автоматически).
Хранение: keep последних поколений (старше — удаляются только внутри dest, не state).
"""
from __future__ import annotations
import json, re, shutil, sqlite3, tempfile, zlib
from pathlib import Path
from ..common import Hold, state_dir, sha256_bytes, now
from ..safety import journal

_SKIP = re.compile(r"(?i)(\.key$|key\.bin$|nox_config\.json$|secret|token|passkey|\.tmp_|\.lock$|-wal$|-shm$)")
ITEMS = ("taskadmin.sqlite", "journal.jsonl", "effects.jsonl", "proposals", "memory", "passport_dispositions.json", "STEP_CAP")

def _files(root: Path):
    for name in ITEMS:
        p = root / name
        if p.is_file(): yield p
        elif p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file(): yield f

def _crc(data: bytes) -> int:
    return zlib.crc32(data) & 0xFFFFFFFF

def _gens(dest: Path) -> list:
    return sorted((int(m.group(1)), p) for p in dest.glob("gen_*") if (m := re.fullmatch(r"gen_(\d+)", p.name)))

def backup_state(dest, keep: int = 5, src=None) -> dict:
    src = Path(src) if src else state_dir(); dest = Path(dest); dest.mkdir(parents=True, exist_ok=True)
    gens = _gens(dest); n = (gens[-1][0] + 1) if gens else 1
    prev = ""
    if gens:
        pm = gens[-1][1] / "manifest.json"
        prev = sha256_bytes(pm.read_bytes()) if pm.exists() else ""
    g = dest / f"gen_{n}"
    g.mkdir()
    entries = {}
    for f in _files(src):
        rel = str(f.relative_to(src))
        if _SKIP.search(rel): continue
        out = g / rel; out.parent.mkdir(parents=True, exist_ok=True)
        if f.suffix == ".sqlite":
            a = sqlite3.connect(f); b = sqlite3.connect(out)
            try: a.backup(b)
            finally: a.close(); b.close()
        else:
            shutil.copyfile(f, out)
        data = out.read_bytes()
        entries[rel] = {"sha256": sha256_bytes(data), "crc32": _crc(data), "bytes": len(data)}
    man = {"generation": n, "ts": now(), "prev_manifest_sha": prev, "files": entries}
    (g / "manifest.json").write_text(json.dumps(man, sort_keys=True, ensure_ascii=False, indent=1), encoding="utf-8")
    for _, old in _gens(dest)[:-max(1, keep)]:
        shutil.rmtree(old, ignore_errors=True)
    journal.append("BACKUP", "backup", f"gen {n}", files=len(entries))
    return {"generation": n, "path": str(g), "files": len(entries)}

def verify_generation(gen_dir) -> dict:
    g = Path(gen_dir); man = json.loads((g / "manifest.json").read_text(encoding="utf-8")); bad = []
    for rel, e in man["files"].items():
        p = g / rel
        try: data = p.read_bytes()
        except OSError: bad.append(rel + ":missing"); continue
        if sha256_bytes(data) != e["sha256"] or _crc(data) != e["crc32"]: bad.append(rel + ":mismatch")
    return {"generation": man["generation"], "ok": not bad, "bad": bad}

def restore_check(gen_dir) -> dict:
    """Восстановить во временный каталог и проверить целостность (sqlite + цепь журнала). Живой state не трогает."""
    v = verify_generation(gen_dir)
    if not v["ok"]: return {**v, "restore_ok": False}
    g = Path(gen_dir); tmp = Path(tempfile.mkdtemp(prefix="nox_restore_"))
    try:
        shutil.copytree(g, tmp / "s", dirs_exist_ok=True)
        notes = []
        db = tmp / "s" / "taskadmin.sqlite"
        if db.exists():
            c = sqlite3.connect(db)
            try: notes.append("sqlite:" + c.execute("PRAGMA integrity_check").fetchone()[0])
            finally: c.close()
        jp = tmp / "s" / "journal.jsonl"; chain = True
        if jp.exists():
            prev = journal.GENESIS
            from ..common import sha256_text
            for line in jp.read_text(encoding="utf-8").splitlines():
                try: r = json.loads(line); h = r.pop("hash")
                except (ValueError, KeyError): chain = False; break
                if r["prev"] != prev or sha256_text(json.dumps(r, sort_keys=True, ensure_ascii=False)) != h: chain = False; break
                prev = h
        ok = chain and all(n.endswith("ok") for n in notes if n.startswith("sqlite"))
        return {**v, "restore_ok": ok, "sqlite": notes, "journal_chain": chain}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
