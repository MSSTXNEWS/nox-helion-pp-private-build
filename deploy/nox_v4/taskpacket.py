# -*- coding: utf-8 -*-
"""SRV-SELFWORK-015-V4-01: задача из Google Диска = НЕИЗМЕНЯЕМЫЙ ПАКЕТ ИСПОЛНЕНИЯ. stdlib.

Тонкий импортёр существующей canon/selfwork очереди (одна очередь: state/selfwork/queue.jsonl; второй очереди нет).
Пакет связывает: ID листа, ID канона, source file ID + revision ИЛИ export content SHA256, repo/base commit, область файлов,
ожидаемое действие, допустимые инструменты, acceptance IDs, ограничения, связь со spec (spec_hash из studii/vibe_code.make_spec).
Правила:
  * revision Google НЕ выдумывается: если её нет — source.revision=None, а export_sha256 обязателен;
  * пакет пишется один раз (open 'x'); id = hash содержимого; новая цель/канон = НОВАЯ версия, старая не переписывается;
  * повторный импорт той же версии не создаёт дубликат; дрейф канона после старта -> delta к текущей задаче (событие drift);
  * проверка полноты пакета ДО выдачи исполнителю (validate_packet / issue);
  * таблица spec/task/patch/test/receipt (link_patch / trace) восстанавливает каждый патч до канонической строки и base commit.
Откат: вернуть прошлую активную проекцию (rollback_projection); версии и события сохраняются, канон и код не трогаются.
"""
import os, re, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v4common as V

SCHEMA = "nox.task_packet.v1"
REQUIRED_TOP = ("sheet_id", "canon_id", "source", "repo", "base_commit", "files", "expected_action", "allowed_tools", "acceptance_ids", "constraints", "desc")


class PacketError(Exception):
    pass


def default_root():
    return os.environ.get("NOX_ROOT", "/workspace/nox") + "/state/selfwork"


def _paths(root):
    root = root or default_root()
    return dict(root=root, packets=root + "/packets", events=root + "/packets/events.jsonl", active=root + "/packets/active.json",
                active_prev=root + "/packets/active.prev.json", queue=root + "/queue.jsonl", trace=root + "/packets/trace.jsonl")


# ---------- содержимое пакета ----------
def _content(p):
    """То, что определяет идентичность пакета (без версии/времени/статуса)."""
    return {k: p.get(k) for k in REQUIRED_TOP + ("task_type", "canon_line", "spec_hash", "permission")}


def packet_hash(p):
    return V.sha256_obj(_content(p))


def validate_packet(p):
    """-> список проблем (пусто = пакет полон). Проверка полноты перед выдачей исполнителю."""
    why = []
    for k in REQUIRED_TOP:
        v = p.get(k)
        if v in (None, "", [], {}):
            if k in ("constraints", "files") and v == []:
                continue  # пустая область/ограничения допустимы, но ключ обязан быть
            why.append("нет поля " + k)
    src = p.get("source") or {}
    if not src.get("file_id"):
        why.append("source.file_id")
    if not (src.get("revision") or src.get("export_sha256")):
        why.append("source: нужен revision ИЛИ export_sha256 (revision не выдумывается)")
    if src.get("revision") is not None and not str(src.get("revision")).strip():
        why.append("source.revision пустая строка")
    if p.get("base_commit") and not re.fullmatch(r"[0-9a-f]{7,40}", str(p["base_commit"])):
        why.append("base_commit не похож на git SHA")
    if not isinstance(p.get("acceptance_ids"), list):
        why.append("acceptance_ids должен быть списком")
    return why


# ---------- импорт карточки из листа ----------
def extract_card(md_text, card_id):
    """Вырезать карточку `### `ID`` из markdown листа. -> dict(line, text, sha256) либо None. Номер строки = каноническая строка."""
    lines = md_text.split("\n")
    head = "### `%s`" % card_id
    start = next((i for i, l in enumerate(lines) if l.startswith(head)), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("### `") or lines[i].startswith("## ")), len(lines))
    text = "\n".join(lines[start:end]).rstrip()
    return dict(line=start + 1, end_line=end, text=text, sha256=V.sha256_text(text))


def _section(text, name):
    m = re.search(r"\*\*%s\.?\*\*\.?\s*(.*?)(?=\n\*\*[А-ЯЁA-Z]|\Z)" % re.escape(name), text, re.S)
    return m.group(1).strip() if m else ""


def card_to_fields(card_id, card):
    """Достать из карточки: команду, acceptance-блок, область файлов (упомянутые пути), ограничения. Ничего не придумывать."""
    t = card["text"]
    cmd = _section(t, "Команда")
    prio = re.search(r"\b(P[0-3])\b", t)
    acc_block = re.search(r"\*\*Приёмка\.\*\*\s*\n(.*?)(?=\n\*\*[А-Я])", t, re.S)
    acc = [re.sub(r"^\s*-\s*", "", l).strip() for l in (acc_block.group(1).split("\n") if acc_block else []) if l.strip().startswith("-")]
    acc_ids = ["%s#A%d" % (card_id, i + 1) for i in range(len(acc))]
    paths = sorted(set(re.findall(r"\b((?:deploy|tools|control|docs|tests)/[\w./-]+\.(?:py|sh|json|md|jsonl))\b", t)))
    cons = []
    low = t.lower()
    if "откат" in low:
        cons.append("откат: " + _section(t, "Откат")[:300])
    cons.append("canon: обучение OFF; selfwork applied=false (staging); физическое удаление моделей вне пакета")
    return dict(desc=cmd[:1500] or card_id, priority=prio.group(1) if prio else None, acceptance_text=acc, acceptance_ids=acc_ids, files=paths, constraints=cons)


def build_packet(*, sheet_id, canon_id, file_id, revision=None, export_sha256=None, export_ref=None, repo, base_commit, files, expected_action,
                 allowed_tools, acceptance_ids, constraints, desc, task_type="code", canon_line=None, spec_hash=None, permission=None, version=1, supersedes=None):
    p = dict(schema=SCHEMA, sheet_id=sheet_id, canon_id=canon_id, source=dict(kind="gdrive", file_id=file_id, revision=revision, export_sha256=export_sha256, export_ref=export_ref),
             repo=repo, base_commit=base_commit, files=list(files), expected_action=expected_action, allowed_tools=list(allowed_tools), acceptance_ids=list(acceptance_ids),
             constraints=list(constraints), desc=desc, task_type=task_type, canon_line=canon_line, spec_hash=spec_hash, permission=permission or {})
    p["version"] = version; p["supersedes"] = supersedes; p["content_hash"] = packet_hash(p); p["packet_id"] = "pk-" + p["content_hash"][:16]
    return p


# ---------- хранилище ----------
class Store:
    def __init__(self, root=None):
        self.P = _paths(root)
        os.makedirs(self.P["packets"], exist_ok=True)

    def _file(self, pid):
        return "%s/%s.json" % (self.P["packets"], pid)

    def get(self, pid):
        return V.jload(self._file(pid))

    def active(self):
        return V.jload(self.P["active"], {})  # sheet_id -> packet_id

    def _write_once(self, p):
        path = self._file(p["packet_id"])
        try:
            with open(path, "x", encoding="utf-8") as f:   # неизменяемость: второй записи нет
                import json
                json.dump(p, f, ensure_ascii=False, indent=1, sort_keys=True)
        except FileExistsError:
            pass
        return path

    def verify(self, pid):
        """Целостность: содержимое на диске совпадает с хэшем идентичности."""
        p = self.get(pid)
        return bool(p) and packet_hash(p) == p.get("content_hash") and p.get("packet_id") == "pk-" + p["content_hash"][:16]

    def _set_active(self, sheet_id, pid):
        cur = self.active()
        V.jsave_atomic(self.P["active_prev"], cur)          # прошлая проекция сохраняется для отката
        cur[sheet_id] = pid
        V.jsave_atomic(self.P["active"], cur)

    def rollback_projection(self):
        prev = V.jload(self.P["active_prev"])
        if prev is None:
            return False
        V.jsave_atomic(self.P["active"], prev)
        V.jappend(self.P["events"], dict(ev="rollback_projection"))
        return True

    # --- импорт ---
    def import_packet(self, p):
        """Идемпотентно. -> dict(status=created|duplicate|new_version, packet_id, delta?)."""
        why = validate_packet(p)
        if why:
            raise PacketError("пакет неполон: " + "; ".join(why))
        if p["packet_id"] != "pk-" + packet_hash(p)[:16]:
            raise PacketError("packet_id не совпадает с содержимым")
        cur_id = self.active().get(p["sheet_id"])
        if cur_id == p["packet_id"]:
            return dict(status="duplicate", packet_id=cur_id)
        if os.path.exists(self._file(p["packet_id"])):      # тот же контент уже был (откат канона к прежней версии): неизменяемый файл переиспользуется
            if not self.verify(p["packet_id"]):
                raise PacketError("файл пакета на диске повреждён: " + p["packet_id"])
            self._set_active(p["sheet_id"], p["packet_id"])
            V.jappend(self.P["events"], dict(ev="reactivate", packet_id=p["packet_id"], sheet_id=p["sheet_id"]))
            return dict(status="reactivated", packet_id=p["packet_id"])
        out = dict(status="created", packet_id=p["packet_id"])
        if cur_id:
            old = self.get(cur_id)
            p = dict(p, version=old["version"] + 1, supersedes=cur_id)
            self._carry_permission(old, p)
            p["content_hash"] = packet_hash(p); p["packet_id"] = "pk-" + p["content_hash"][:16]   # id по содержимому; version/supersedes в идентичность не входят
            out = dict(status="new_version", packet_id=p["packet_id"], supersedes=cur_id, delta=self.delta(old, p))
            V.jappend(self.P["events"], dict(ev="drift", sheet_id=p["sheet_id"], old=cur_id, new=p["packet_id"], delta=out["delta"]))
        self._write_once(p)
        self._set_active(p["sheet_id"], p["packet_id"])
        V.jappend(self.P["events"], dict(ev=out["status"], packet_id=p["packet_id"], sheet_id=p["sheet_id"], source=p["source"], content_hash=p["content_hash"]))
        return out

    @staticmethod
    def _carry_permission(old, new):
        # уже разрешённая задача не требует нового общего запроса разрешения, если область/инструменты не расширились
        if old.get("permission", {}).get("granted") and set(new["files"]) <= set(old["files"]) and set(new["allowed_tools"]) <= set(old["allowed_tools"]):
            new["permission"] = dict(old["permission"], carried_from=old["packet_id"])

    @staticmethod
    def delta(old, new):
        o, n = _content(old), _content(new)
        return {k: dict(old=o.get(k), new=n.get(k)) for k in sorted(set(o) | set(n)) if o.get(k) != n.get(k)}

    def check_drift(self, sheet_id, current_export_sha256, current_card_sha=None):
        """Канон изменился после старта? -> dict(drift=bool, packet_id). Событие drift пишется; delta создаёт новый импорт."""
        pid = self.active().get(sheet_id)
        p = self.get(pid) if pid else None
        if not p:
            return dict(drift=False, packet_id=None, why="нет активного пакета")
        changed = p["source"].get("export_sha256") != current_export_sha256 or (current_card_sha and (p.get("canon_line") or {}).get("sha256") != current_card_sha)
        if changed:
            V.jappend(self.P["events"], dict(ev="drift_detected", sheet_id=sheet_id, packet_id=pid, export_sha256=current_export_sha256))
        return dict(drift=bool(changed), packet_id=pid)

    # --- выдача исполнителю ---
    def issue(self, sheet_id):
        """Пакет выдаётся только если он активен, цел и полон. Полный Drive-документ НЕ пересылается: исполнитель получает пакет + ссылки."""
        pid = self.active().get(sheet_id)
        if not pid or not self.verify(pid):
            raise PacketError("нет активного целого пакета для " + sheet_id)
        p = self.get(pid)
        why = validate_packet(p)
        if why:
            raise PacketError("неполон: " + "; ".join(why))
        return p

    # --- таблица spec/task/patch/test/receipt ---
    def link_patch(self, packet_id, patch_sha, *, spec_hash=None, code_id=None, test_id=None, receipt=None):
        p = self.get(packet_id)
        if not p:
            raise PacketError("нет пакета " + packet_id)
        row = dict(packet_id=packet_id, sheet_id=p["sheet_id"], patch_sha=patch_sha, spec_hash=spec_hash or p.get("spec_hash"), code_id=code_id, test_id=test_id,
                   receipt=receipt, base_commit=p["base_commit"], source=p["source"], canon_line=p.get("canon_line"),
                   stale=(self.active().get(p["sheet_id"]) != packet_id))
        V.jappend(self.P["trace"], row)
        return row

    def trace(self, patch_sha):
        """Патч -> каноническая строка + base commit. Если с тех пор вышла новая версия пакета — stale=True (старая квитанция не засчитывается)."""
        rows = [r for r in V.jlines(self.P["trace"]) if r.get("patch_sha") == patch_sha]
        if not rows:
            return None
        r = rows[-1]
        r["stale"] = self.active().get(r["sheet_id"]) != r["packet_id"]
        return r


# ---------- импорт с листа ----------
def import_card_from_sheet(store, sheet_path, card_id, *, file_id, revision=None, repo, base_commit, allowed_tools=("git", "python3", "rg"), spec_hash=None, permission=None):
    with open(sheet_path, "rb") as fh: raw = fh.read()
    text = raw.decode("utf-8")
    card = extract_card(text, card_id)
    if card is None:
        raise PacketError("карточка %s не найдена в %s" % (card_id, sheet_path))
    f = card_to_fields(card_id, card)
    p = build_packet(sheet_id=card_id, canon_id=_canon_id(card_id), file_id=file_id, revision=revision, export_sha256=V.sha256_text(raw), export_ref=os.path.basename(sheet_path),
                     repo=repo, base_commit=base_commit, files=f["files"], expected_action=("implement:" + card_id), allowed_tools=allowed_tools,
                     acceptance_ids=f["acceptance_ids"], constraints=f["constraints"], desc=f["desc"], canon_line=dict(line=card["line"], end_line=card["end_line"], sha256=card["sha256"]),
                     spec_hash=spec_hash, permission=permission)
    return store.import_packet(p), p


def _canon_id(card_id):
    m = re.match(r"([A-Z]+-[A-Z]+-\d+)", card_id)
    return m.group(1) if m else card_id


def to_queue_entry(p):
    """Строка для СУЩЕСТВУЮЩЕЙ очереди selfwork (queue.jsonl): происхождение сохраняется, а не теряется при норме id/type/desc/files/src."""
    return dict(id=p["sheet_id"] + "@" + p["packet_id"][3:11], type=p.get("task_type", "code"), desc=p["desc"], files=p["files"], packet_id=p["packet_id"],
                packet_sha=p["content_hash"], provenance=dict(source=p["source"], canon_line=p.get("canon_line"), base_commit=p["base_commit"], repo=p["repo"]))


def enqueue(store, p):
    """Положить пакет в единую очередь один раз (повтор версии — без дубликата)."""
    q = store.P["queue"]
    ent = to_queue_entry(p)
    if any(r.get("packet_id") == p["packet_id"] for r in V.jlines(q)):
        return False
    V.jappend(q, ent)
    return True


def to_spec_md(p):
    """Spec Kit-совместимый вид (spec/plan/tasks) из пакета, без второй очереди."""
    return "# %s\n\n## Spec\n%s\n\n## Plan\n- файлы: %s\n- действие: %s\n- инструменты: %s\n\n## Tasks / Acceptance\n%s\n" % (
        p["sheet_id"], p["desc"], ", ".join(p["files"]) or "—", p["expected_action"], ", ".join(p["allowed_tools"]), "\n".join("- [ ] " + a for a in p["acceptance_ids"]))


if __name__ == "__main__":  # CLI: import <sheet.md> <card_id> <file_id> <repo> <base_commit> [root]
    import json
    if len(sys.argv) >= 7 and sys.argv[1] == "import":
        st = Store(sys.argv[7] if len(sys.argv) > 7 else None)
        res, pk = import_card_from_sheet(st, sys.argv[2], sys.argv[3], file_id=sys.argv[4], repo=sys.argv[5], base_commit=sys.argv[6])
        print(json.dumps(res, ensure_ascii=False))
    else:
        print("usage: taskpacket.py import <sheet.md> <card_id> <file_id> <repo> <base_commit> [root]")
