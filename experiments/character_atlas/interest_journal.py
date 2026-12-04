"""Local, CPU-only prototype of a permissioned, persistent experimental question."""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import sqlite3
import tempfile
import threading
import time
from xml.etree import ElementTree as ET


# These fixtures are different inputs, never repeated votes on a single image.
CASES = {"build": (192, "COMPILATION", "VERIFY AGAIN"),
         "release": (224, "RELEASE NOTES", "OPEN RECEIPTS")}
LAYOUTS = ("inline", "stacked")
QUESTION = "Какая компоновка разделяет две моноширинные подписи на обоих контрольных экранах?"
SCOPE = "svg_label_geometry_v1"
NS = "{http://www.w3.org/2000/svg}"
DEFAULT_INTERVAL = 86400
# The offline Atlas ships these exact two v1 events. Preserve their original IDs and bytes.
ATLAS_LEGACY_EXAMPLES = {
    "162ed9df9ddbc5c78eb3bfecd5e57594a8e84bc011b0008ad52a5e92a6a4f568",
    "5ce3513548c6d5d076bff443ad0b456875d69aadb4a8e0785e6668d2f6d231ef",
}
SCHEMA = """
CREATE TABLE IF NOT EXISTS control (key TEXT PRIMARY KEY, value INTEGER NOT NULL);
INSERT OR IGNORE INTO control VALUES ('paused',0);
CREATE TABLE IF NOT EXISTS questions (
 id TEXT PRIMARY KEY, project TEXT NOT NULL, task TEXT NOT NULL, scope TEXT NOT NULL,
 question TEXT NOT NULL, rev INTEGER NOT NULL, state TEXT NOT NULL, due INTEGER NOT NULL,
 interval_sec INTEGER NOT NULL, UNIQUE(project,task,scope));
CREATE TABLE IF NOT EXISTS revisions (
 qid TEXT NOT NULL, rev INTEGER NOT NULL, min_gap INTEGER NOT NULL, reason TEXT NOT NULL,
 changed_at INTEGER NOT NULL, PRIMARY KEY(qid,rev));
CREATE TABLE IF NOT EXISTS attempts (
 qid TEXT NOT NULL, rev INTEGER NOT NULL, layout TEXT NOT NULL, fixture TEXT NOT NULL,
 payload TEXT NOT NULL, sha TEXT NOT NULL, PRIMARY KEY(qid,rev,layout,fixture));
"""


def encoded(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def stamp(now):
    return int(time.time() if now is None else now)


def db(root):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(root / "interest.sqlite3", timeout=10)
    con.row_factory = sqlite3.Row
    if con.execute("PRAGMA user_version").fetchone()[0] == 0:
        con.executescript("BEGIN IMMEDIATE;\n" + SCHEMA + "\nPRAGMA user_version=1; COMMIT;")
    return con


def grant(root, project, task, *, approved=False, interval=DEFAULT_INTERVAL, now=None):
    """The local owner supplies an explicit scoped task. Chat text cannot create one."""
    if approved is not True:
        raise ValueError("требуется явное локальное разрешение владельца")
    if not all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", x) for x in (project, task)):
        raise ValueError("нужны идентификаторы проекта и задания")
    if type(interval) is not int or not 3600 <= interval <= 604800:
        raise ValueError("интервал должен быть от часа до недели")
    qid = sha(encoded([project, task, SCOPE]).encode())[:24]
    ts = stamp(now)
    with closing(db(root)) as con, con:
        con.execute("BEGIN IMMEDIATE")
        if con.execute("SELECT 1 FROM questions WHERE id=?", (qid,)).fetchone():
            return qid
        if con.execute("SELECT count(*) FROM questions WHERE state IN ('open','hold')").fetchone()[0] >= 6:
            raise ValueError("уже открыты шесть вопросов")
        con.execute("INSERT INTO questions VALUES (?,?,?,?,?,1,'open',?,?)",
                    (qid, project, task, SCOPE, QUESTION, ts, interval))
        con.execute("INSERT INTO revisions VALUES (?,1,4,?,?)", (qid, "explicit local grant", ts))
    return qid


def correct(root, qid, min_gap, reason, *, now=None):
    if type(min_gap) is not int or not 0 <= min_gap <= 32 or not reason.strip() or len(reason) > 180:
        raise ValueError("нужны зазор 0–32 px и краткое основание")
    with closing(db(root)) as con, con:
        con.execute("BEGIN IMMEDIATE")
        row = con.execute("""SELECT q.rev,q.state,r.min_gap FROM questions q JOIN revisions r
            ON r.qid=q.id AND r.rev=q.rev WHERE q.id=?""", (qid,)).fetchone()
        if row is None:
            raise ValueError("неизвестный вопрос")
        if row["min_gap"] == min_gap:
            return row["rev"]
        if row["rev"] >= 3:
            raise ValueError("исчерпан бюджет трёх версий задания")
        if row["state"] not in {"open", "hold"} and con.execute(
                "SELECT count(*) FROM questions WHERE state IN ('open','hold')").fetchone()[0] >= 6:
            raise ValueError("уже открыты шесть вопросов")
        rev, ts = row["rev"] + 1, stamp(now)
        con.execute("INSERT INTO revisions VALUES (?,?,?,?,?)", (qid, rev, min_gap, reason, ts))
        con.execute("UPDATE questions SET rev=?, state='open', due=? WHERE id=?", (rev, ts, qid))
        return rev


def svg(layout, fixture):
    width, first, second = CASES[fixture]
    image = ET.Element("svg", {"xmlns": NS[1:-1], "width": str(width), "height": "72",
                               "viewBox": f"0 0 {width} 72"})
    ET.SubElement(image, "title").text = "Monospace label geometry"
    places = [(12, 6), (width // 2, 6) if layout == "inline" else (12, 42)]
    for label, (x, y) in zip((first, second), places):
        elem = ET.SubElement(image, "text", {"x": str(x), "y": str(y + 14),
            "font-family": "monospace", "font-size": "14", "textLength": str(9 * len(label)),
            "lengthAdjust": "spacingAndGlyphs"})
        elem.text = label
    return ET.tostring(image, encoding="utf-8", xml_declaration=True)


def geometry(data, min_gap):
    """Checks declared horizontal advance and 18px line boxes, not rendered glyphs."""
    image = ET.fromstring(data)
    width, height = int(image.get("width")), int(image.get("height"))
    boxes = []
    for elem in image.findall(NS + "text"):
        x, y = int(elem.get("x")), int(elem.get("y")) - 14
        boxes.append([x, y, x + int(elem.get("textLength")), y + 18])
    a, b = boxes
    between = max(b[0] - a[2], a[0] - b[2], b[1] - a[3], a[1] - b[3])
    inside = all(0 <= x < right <= width and 0 <= y < bottom <= height
                 for x, y, right, bottom in boxes)
    return {"boxes": boxes, "min_gap": min_gap, "gap_px": between, "inside": inside,
            "passes": inside and between >= min_gap}


def artifact(root, data):
    digest = sha(data)
    folder = Path(root) / "artifacts"
    folder.mkdir(exist_ok=True)
    dest = folder / (digest + ".svg")
    if not dest.exists():
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
        try:
            os.replace(tmp.name, dest)
        finally:
            Path(tmp.name).unlink(missing_ok=True)
    stored = dest.read_bytes()
    if sha(stored) != digest:
        raise ValueError("проверка SHA-256 файла не прошла")
    return dest.relative_to(root).as_posix(), digest, stored


def authentic(root, row, owner, min_gap):
    try:
        obj = json.loads(row["payload"])
        expected = svg(row["layout"], row["fixture"])
        rel = f"artifacts/{sha(expected)}.svg"
        data = (Path(root) / rel).read_bytes()
        return (obj["artifact"] == rel and obj["artifact_sha256"] == sha(data)
                and data == expected and sha(row["payload"].encode()) == row["sha"]
                and obj["question_id"] == row["qid"] and obj["revision"] == row["rev"]
                and obj["fixture"] == row["fixture"] and obj["layout"] == row["layout"]
                and all(obj[k] == owner[k] for k in ("project", "task", "scope"))
                and geometry(data, min_gap) == obj["geometry"])
    except (OSError, KeyError, ValueError, TypeError):
        return False


def conclusion(root, con, q):
    rows = con.execute("SELECT * FROM attempts WHERE qid=? AND rev=?", (q["id"], q["rev"])).fetchall()
    # The two independent proofs must still be readable when the decision is made.
    for layout in LAYOUTS:
        same = [r for r in rows if r["layout"] == layout]
        if len(same) == len(CASES) and all(json.loads(r["payload"])["geometry"]["passes"] for r in same):
            return "verified" if all(authentic(root, r, q, q["min_gap"]) for r in same) else "hold"
    if len(rows) == len(CASES) * len(LAYOUTS):
        return "no_fit" if all(authentic(root, r, q, q["min_gap"]) for r in rows) else "hold"
    return "open"


def tick(root, *, now=None):
    """At most one bounded experiment in one transaction, including concurrent workers."""
    ts = stamp(now)
    with closing(db(root)) as con, con:
        con.execute("BEGIN IMMEDIATE")
        if con.execute("SELECT value FROM control WHERE key='paused'").fetchone()[0]:
            return {"state": "paused"}
        q = con.execute("""SELECT q.*,r.min_gap FROM questions q JOIN revisions r
            ON r.qid=q.id AND r.rev=q.rev WHERE state IN ('open','hold') AND due<=?
            ORDER BY due,id LIMIT 1""", (ts,)).fetchone()
        if q is None:
            return {"state": "idle"}
        if q["state"] == "hold":
            outcome = conclusion(root, con, q)
            con.execute("UPDATE questions SET state=?,due=? WHERE id=?",
                        (outcome, ts + q["interval_sec"], q["id"]))
            return {"state": outcome, "question_id": q["id"], "rechecked": True}
        args = (q["id"], q["rev"])
        previous = {(r["layout"], r["fixture"]): json.loads(r["payload"])["geometry"]["passes"]
                    for r in con.execute("SELECT * FROM attempts WHERE qid=? AND rev=?", args)}
        layout, case = next((l, c) for l in LAYOUTS for c in CASES if (l, c) not in previous)
        rel, digest, data = artifact(root, svg(layout, case))
        obs = geometry(data, q["min_gap"])
        receipt = {"question_id": q["id"], "project": q["project"], "task": q["task"],
                   "scope": q["scope"], "revision": q["rev"], "layout": layout, "fixture": case,
                   "utc_epoch": ts, "artifact": rel, "artifact_sha256": digest, "geometry": obs}
        payload = encoded(receipt)
        receipt_sha = sha(payload.encode())
        con.execute("INSERT INTO attempts VALUES (?,?,?,?,?,?)", (*args, layout, case, payload, receipt_sha))
        state = conclusion(root, con, q)
        con.execute("UPDATE questions SET state=?,due=? WHERE id=?", (state, ts + q["interval_sec"], q["id"]))
        return {"state": state, "receipt_sha256": receipt_sha, **receipt}


def pause(root, enabled):
    with closing(db(root)) as con, con:
        con.execute("UPDATE control SET value=? WHERE key='paused'", (int(enabled),))
    return {"paused": enabled}


def inspect(root, *, verify=False):
    with closing(db(root)) as con:
        con.execute("BEGIN")
        out = {"paused": bool(con.execute("SELECT value FROM control WHERE key='paused'").fetchone()[0]),
               "questions": [dict(r) for r in con.execute("SELECT * FROM questions ORDER BY id")],
               "revisions": [dict(r) for r in con.execute("SELECT * FROM revisions ORDER BY qid,rev")],
               "receipts": []}
        gaps = {(r["qid"], r["rev"]): r["min_gap"] for r in out["revisions"]}
        owners = {q["id"]: q for q in out["questions"]}
        for r in con.execute("SELECT * FROM attempts ORDER BY qid,rev,rowid"):
            obj = json.loads(r["payload"])
            entry = {"receipt_sha256": r["sha"], **obj}
            if verify:
                entry["verified"] = authentic(root, r, owners[r["qid"]], gaps[r["qid"], r["rev"]])
            out["receipts"].append(entry)
        if verify:
            out["all_receipts_valid"] = all(r["verified"] for r in out["receipts"])
        return out


def export_atlas(root, receipt_sha, directory):
    """Export a receipt only after re-reading and verifying its original SVG geometry."""
    result = inspect(root, verify=True)
    matches = [r for r in result["receipts"] if r["receipt_sha256"] == receipt_sha]
    if len(matches) != 1 or not matches[0]["verified"]:
        raise ValueError("подтверждённая квитанция не найдена")
    row = matches[0]
    outcome = "confirmed" if row["geometry"]["passes"] else "refuted"
    name = row["artifact_sha256"] + ".svg"
    legacy = receipt_sha in ATLAS_LEGACY_EXAMPLES
    event = ("label-" if legacy else "label-geom1-") + receipt_sha
    geom = row["geometry"]
    summary = (f"{row['layout']} / {row['fixture']}: зазор по рамкам {geom['gap_px']} px, "
               f"требуется {geom['min_gap']} px; "
               + ("обе подписи в области экрана." if geom["inside"] else "подпись выходит за границу экрана."))
    item = {"schema": "nox.atlas.receipt.v1", "project_id": row["project"], "event_id": event,
            "outcome": outcome, "subject": "label-layout", "artifact_sha256": row["artifact_sha256"],
            "artifact_name": name, "summary": summary}
    if not legacy:
        item["geometry_rule"] = {"version": "label-box-v1", "min_gap": geom["min_gap"],
                                 "revision": row["revision"]}
    data = (Path(root) / row["artifact"]).read_bytes()
    if sha(data) != item["artifact_sha256"]:
        raise ValueError("исходный SVG изменился во время экспорта")
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    for path, payload in ((directory / name, data), (directory / (event + ".json"), (encoded(item) + "\n").encode())):
        try:
            with path.open("xb") as dest:
                dest.write(payload)
        except FileExistsError:
            if path.read_bytes() != payload:
                raise ValueError("целевой файл существует с другими данными") from None
    return item


def serve(root, poll=60):
    if not 1 <= poll <= 3600:
        raise ValueError("период проверки должен быть 1–3600 с")
    stopped = threading.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stopped.set())
    while not stopped.is_set():
        result = tick(root)
        if result["state"] == "paused":
            break
        if result["state"] != "idle":
            print(encoded(result), flush=True)
        stopped.wait(poll)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    cmd = parser.add_mutually_exclusive_group(required=True)
    for option in ("grant", "correct", "once", "serve", "stop", "resume", "status", "verify", "export"):
        cmd.add_argument("--" + option, action="store_const", const=option, dest="cmd")
    parser.add_argument("--project", default="")
    parser.add_argument("--task", default="")
    parser.add_argument("--owner-grant", action="store_true")
    parser.add_argument("--id", default="")
    parser.add_argument("--min-gap", type=int, default=4)
    parser.add_argument("--reason", default="")
    parser.add_argument("--interval", type=int, default=DEFAULT_INTERVAL)
    parser.add_argument("--poll", type=int, default=60)
    parser.add_argument("--receipt", default="")
    parser.add_argument("--output", type=Path)
    a = parser.parse_args()
    try:
        if a.cmd == "grant":
            result = {"id": grant(a.root, a.project, a.task, approved=a.owner_grant, interval=a.interval)}
        elif a.cmd == "correct":
            result = {"revision": correct(a.root, a.id, a.min_gap, a.reason)}
        elif a.cmd == "export":
            if a.output is None:
                raise ValueError("укажите каталог --output")
            result = export_atlas(a.root, a.receipt, a.output)
        elif a.cmd == "serve":
            return serve(a.root, a.poll)
        elif a.cmd == "once":
            result = tick(a.root)
        elif a.cmd in {"stop", "resume"}:
            result = pause(a.root, a.cmd == "stop")
        else:
            result = inspect(a.root, verify=a.cmd == "verify")
    except (ValueError, sqlite3.Error, OSError) as exc:
        parser.exit(1, str(exc) + "\n")
    print(encoded(result))
    return 1 if result.get("all_receipts_valid") is False else 0


if __name__ == "__main__":
    raise SystemExit(main())
