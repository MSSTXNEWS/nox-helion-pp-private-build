"""IMP-MEM-009 (LONG-ядро): markdown-vault как КАНОН памяти; индексы производные и пересобираемые. Готовность: TL1 (клон).

Заметка = файл notes/<id>.r<rev>.md с frontmatter (id, rev, status, sha, valid_from). Ревизии неизменяемы: правка = новая ревизия,
забывание = ревизия status: invalidated (файл не удаляется). Последняя ревизия по id побеждает. Путь не выходит за vault (защита от ../),
секреты не пишутся, запись атомарна. reindex() строит в памяти поисковый индекс из файлов (БД = кэш, vault = истина).
"""
from __future__ import annotations
import os, re, tempfile
from pathlib import Path
from ..common import Hold, state_dir, sha256_text, now
from ..safety import secrets_guard

_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}\Z")
_FILE = re.compile(r"(?P<id>[A-Za-z0-9][A-Za-z0-9_.-]*)\.r(?P<rev>\d+)\.md\Z")


class Vault:
    def __init__(self, root=None):
        self.root = Path(root) if root else state_dir() / "vault"
        (self.root / "notes").mkdir(parents=True, exist_ok=True)

    def _path(self, nid: str, rev: int) -> Path:
        if not _ID.fullmatch(nid): raise Hold("VAULT_BAD_ID")
        p = (self.root / "notes" / f"{nid}.r{rev}.md").resolve()
        if (self.root / "notes").resolve() not in p.parents: raise Hold("VAULT_PATH_ESCAPE")
        return p

    def _revs(self, nid: str) -> list:
        out = []
        for f in (self.root / "notes").glob(nid + ".r*.md"):
            m = _FILE.fullmatch(f.name)
            if m and m["id"] == nid: out.append(int(m["rev"]))
        return sorted(out)

    def write(self, nid: str, body: str, status: str = "active", source: str = "") -> dict:
        secrets_guard.assert_clean(body, "vault")
        if status not in ("active", "invalidated"): raise Hold("VAULT_BAD_STATUS")
        revs = self._revs(nid); rev = (revs[-1] + 1) if revs else 1
        p = self._path(nid, rev); sha = sha256_text(body)
        text = f"---\nid: {nid}\nrev: {rev}\nstatus: {status}\nsha: {sha}\nsource: {source.replace(chr(10), ' ')[:200]}\nvalid_from: {now():.3f}\n---\n{body}\n"
        fd, tmp = tempfile.mkstemp(dir=str(p.parent), prefix=".tmp_")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text); f.flush(); os.fsync(f.fileno())
        try:
            os.link(tmp, p)                      # link атомарно падает, если ревизия уже есть (ревизии неизменяемы)
        except FileExistsError:
            raise Hold("VAULT_REV_EXISTS")
        finally:
            os.unlink(tmp)
        return {"id": nid, "rev": rev, "sha": sha}

    def invalidate(self, nid: str, reason: str) -> dict:
        cur = self.read(nid, include_invalid=True)
        if cur is None: raise Hold("VAULT_NOT_FOUND")
        return self.write(nid, cur["body"], status="invalidated", source="invalidated:" + reason[:100])

    def read(self, nid: str, include_invalid: bool = False):
        revs = self._revs(nid)
        if not revs: return None
        raw = self._path(nid, revs[-1]).read_text(encoding="utf-8")
        head, _, body = raw.partition("\n---\n")
        meta = dict(l.split(": ", 1) for l in head.splitlines()[1:] if ": " in l)
        body = body[:-1] if body.endswith("\n") else body
        if sha256_text(body) != meta.get("sha"): raise Hold("VAULT_SHA_MISMATCH:" + nid)       # целостность: правка файла мимо write
        if meta.get("status") == "invalidated" and not include_invalid: return None
        return {"id": nid, "rev": revs[-1], "status": meta.get("status"), "body": body, "source": meta.get("source", "")}

    def ids(self) -> list:
        return sorted({_FILE.fullmatch(f.name)["id"] for f in (self.root / "notes").glob("*.md") if _FILE.fullmatch(f.name)})

    def reindex(self) -> dict:
        """Производный индекс {id: body} только активных заметок. Нарушенный SHA -> Hold (vault повреждён)."""
        return {i: n["body"] for i in self.ids() if (n := self.read(i))}
