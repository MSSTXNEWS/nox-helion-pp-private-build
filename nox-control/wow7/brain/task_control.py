"""Project-scoped task ledger for the NOX requirements-change-set/v1 format.

Trusted host selects root, project, actor and role; never derive these from chat
text. Register handle() as a structured tool after authenticating the caller.
Roles: viewer (list/show/next/status), worker (+claim/renew/complete), owner
(+import/rule/stop/resume). CLI is for the owner of a private local directory.
There is no shell, network client, model execution, or cross-project lookup.

CLI: python3 task_control.py --root DIR --project NOX --role owner --actor admin
     import --file tasks.json   (global options precede the action).
Other actions accept --data JSON or --file JSON. Use 'show' to get the spec_hash
before binding a machine verifier. Tasks lacking a verifier cannot complete.
"""
import argparse
import hashlib
import json
import os
import re
import secrets
import sqlite3
import stat
import sys
import time
from contextlib import contextmanager
from graphlib import CycleError, TopologicalSorter
from pathlib import Path


FORMAT = "nox.requirements-change-set/v1"
READ = {"status", "list", "show", "next", "native_status"}
WORK = READ | {"claim", "renew", "complete"}
ROLES = {"viewer": READ, "worker": WORK, "owner": WORK | {"import", "rule", "stop", "resume"}}
IDENT = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.:-]{0,127}\Z")
LEAF = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,159}\Z")
SHA = re.compile(r"[a-f0-9]{64}\Z")
MAX_ARTIFACT = 8 * 1024 * 1024


class Problem(Exception):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code = code


def require(ok, code, detail):
    if not ok:
        raise Problem(code, detail)


def obj(p):
    require(type(p) is dict, "invalid", "expected a JSON object")
    return p


def ident(v):
    require(type(v) is str and IDENT.fullmatch(v), "invalid", "invalid identifier")
    return v


def nonempty(v):
    require(type(v) is str and v.strip(), "invalid", "expected nonempty text")
    return v


def encode(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def digest(b):
    return hashlib.sha256(b).hexdigest()


def parse(data):
    def unique(pairs):
        result = {}
        for k, v in pairs:
            require(k not in result, "invalid_json", "duplicate JSON key")
            result[k] = v
        return result
    def reject(_):
        raise Problem("invalid_json", "non-finite JSON number")
    return json.loads(data, object_pairs_hook=unique, parse_constant=reject)


def normalized(task):
    obj(task)
    for key in ("id", "task_id", "test_id"):
        ident(task.get(key))
    for key in ("title", "contract", "acceptance"):
        nonempty(task.get(key))
    require(task.get("priority") in ("P0", "P1", "P2", "P3"), "invalid", "invalid priority")
    require(task.get("state") in ("open", "hold", "paused"), "invalid", "import is not completion evidence")
    deps = task.get("depends")
    require(type(deps) is list and all(ident(d) for d in deps), "invalid", "depends must list IDs")
    require(len(deps) == len(set(deps)), "invalid", "duplicate dependency")
    spec = {k: task[k] for k in ("id", "task_id", "test_id", "title", "contract", "acceptance", "depends", "priority", "state")}
    for key in ("legacy", "refs", "canon"):
        if key in task:
            require(type(task[key]) is list and all(type(v) is str for v in task[key]), "invalid", key + " must list strings")
            spec[key] = task[key]
    for key in ("heading", "source"):
        if key in task:
            spec[key] = nonempty(task[key])
    if "section" in task:
        require(type(task["section"]) is int and task["section"] > 0, "invalid", "invalid section number")
        spec["section"] = task["section"]
    return spec


def ranked(tasks, now):
    graph = {k: v["spec"]["depends"] for k, v in tasks.items()}
    order = list(TopologicalSorter(graph).static_order())
    effective = {k: int(tasks[k]["spec"]["priority"][1]) for k in order}
    clients = dict.fromkeys(order, 0)
    for k in reversed(order):
        for dep in graph[k]:
            if tasks[k]["state"] not in ("done","hold"):
                effective[dep] = min(effective[dep], effective[k])
                clients[dep] += 1
    for k, row in tasks.items():
        row["waiting_for"] = [dep for dep in graph[k] if tasks[dep]["state"] != "done"]
        row["effective_priority"] = f"P{effective[k]}"
        row["unblocks_direct"] = clients[k]
        if row["state"] == "leased" and row["expires"] <= now:
            row["state"] = "expired"
    return sorted(tasks.values(), key=lambda r: (effective[r["id"]], -r["unblocks_direct"], r["spec"]["priority"], r["id"]))


class TaskControl:
    def __init__(self, root, project, *, runner=None):
        self.root, self.project = Path(root).resolve(), ident(project)
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.artifacts = self.root / "artifacts"
        self.artifacts.mkdir(exist_ok=True, mode=0o700)
        self.path = self.root / "task-control.sqlite3"
        # Trusted host can inject the existing, project-scoped wow7.act Runner.
        # Only receipt(tid, write=False) is used; Runner owns submit/run/queue sync.
        self.runner = runner
        require(not self.path.is_symlink() and not self.artifacts.is_symlink(), "scope", "use a trusted project directory")
        with self.tx() as db:
            for sql in (
                "CREATE TABLE IF NOT EXISTS scope(singleton INTEGER PRIMARY KEY CHECK(singleton=1),project TEXT,paused INTEGER DEFAULT 0)",
                "CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY,spec TEXT NOT NULL,spec_hash TEXT NOT NULL,state TEXT NOT NULL,"
                "actor TEXT,lease TEXT,expires INTEGER,attempt INTEGER NOT NULL DEFAULT 0,rule TEXT)",
                "CREATE TABLE IF NOT EXISTS receipts(actor TEXT,request_id TEXT,body_hash TEXT,result TEXT,PRIMARY KEY(actor,request_id))",
                "CREATE TABLE IF NOT EXISTS evidence(id TEXT PRIMARY KEY,name TEXT,sha256 TEXT,content BLOB,spec_hash TEXT,rule TEXT,"
                "verifier TEXT,worker TEXT,accepted_at INTEGER)",
                "CREATE TABLE IF NOT EXISTS native_evidence(id TEXT PRIMARY KEY,native_task TEXT,journal_head TEXT,receipt_sha256 TEXT)"
            ):
                db.execute(sql)
            db.execute("INSERT OR IGNORE INTO scope(singleton,project) VALUES(1,?)", (self.project,))
            require(db.execute("SELECT project FROM scope").fetchone()[0] == self.project, "scope", "directory belongs to another project")

    @contextmanager
    def tx(self, write=True):
        db = sqlite3.connect(self.path, timeout=12)
        db.row_factory = sqlite3.Row
        try:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
            db.commit()
        finally:
            db.close()

    @staticmethod
    def tasks(db):
        return {r["id"]: {"id": r["id"], "spec": parse(r["spec"]), "spec_hash": r["spec_hash"],
                           "state": r["state"], "actor": r["actor"], "expires": r["expires"],
                           "attempt": r["attempt"], "has_verifier": bool(r["rule"])}
                for r in db.execute("SELECT * FROM tasks")}

    def import_pack(self, db, p):
        require(p.get("format") == FORMAT, "invalid", "unsupported task package")
        require("project" not in p or p["project"] == self.project, "scope", "package is for a different project")
        raw = p.get("tasks")
        require(type(raw) is list and 0 < len(raw) <= 20000, "invalid", "invalid task list")
        incoming = [normalized(t) for t in raw]
        by_id = {t["id"]: t for t in incoming}
        require(len(by_id) == len(raw), "invalid", "duplicate requirement ID")
        current = self.tasks(db)
        graph = {k: row["spec"]["depends"] for k, row in current.items()}
        graph.update({k: t["depends"] for k, t in by_id.items()})
        missing = sorted({d for deps in graph.values() for d in deps if d not in graph})
        require(not missing, "missing_dependency", ", ".join(missing[:20]))
        try:
            list(TopologicalSorter(graph).static_order())
        except CycleError as error:
            raise Problem("dependency_cycle", str(error.args[1])) from error
        inserted = 0
        for k, spec in by_id.items():
            body = encode(spec)
            h = digest(body.encode())
            if k in current:
                require(current[k]["spec_hash"] == h, "spec_conflict", f"{k}: existing requirement differs; review the version")
            else:
                db.execute("INSERT INTO tasks(id,spec,spec_hash,state) VALUES(?,?,?,?)",
                           (k, body, h, "open" if spec["state"] == "open" else "hold"))
                inserted += 1
        return {"inserted": inserted, "unchanged": len(by_id)-inserted, "total": len(graph)}

    def artifact(self, name, want_json):
        require(type(name) is str and LEAF.fullmatch(name), "scope", "artifact must be a leaf name in artifacts/")
        require(os.open in os.supports_dir_fd and hasattr(os, "O_NOFOLLOW"), "unsupported_host", "safe artifact reads need POSIX directory descriptors")
        directory = os.open(self.artifacts, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
            with os.fdopen(fd, "rb") as stream:
                st = os.fstat(stream.fileno())
                require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_size > 0, "artifact", "expected a private nonempty regular file")
                require(not want_json or st.st_size <= MAX_ARTIFACT, "artifact", "JSON evidence exceeds the 8 MiB verifier limit")
                h = hashlib.sha256()
                snapshot = bytearray()
                remaining = st.st_size
                while remaining:
                    chunk = stream.read(min(1024 * 1024, remaining))
                    require(bool(chunk), "artifact_changed", "artifact shrank during read")
                    remaining -= len(chunk)
                    h.update(chunk)
                    if st.st_size <= MAX_ARTIFACT:
                        snapshot.extend(chunk)
                after = os.fstat(stream.fileno())
                require(st.st_size == after.st_size and st.st_mtime_ns == after.st_mtime_ns and st.st_ctime_ns == after.st_ctime_ns,
                        "artifact_changed", "artifact changed during read")
                return h.hexdigest(), bytes(snapshot) if snapshot else None
        finally:
            os.close(directory)

    @staticmethod
    def validate_rule(r):
        obj(r)
        if r.get("kind") == "sha256":
            require(set(r) == {"kind","expected"} and isinstance(r["expected"],str) and SHA.fullmatch(r["expected"]), "invalid_rule", "expected SHA-256")
        elif r.get("kind") == "json_fields":
            require(set(r) == {"kind","expected"} and type(r["expected"]) is dict and 0 < len(r["expected"]) <= 128,
                    "invalid_rule","expected a nonempty object of required exact fields")
        elif r.get("kind") == "native_verified":
            require(set(r) == {"kind","native_id"}, "invalid_rule", "bind an existing runner card ID")
            ident(r["native_id"])
        else:
            raise Problem("invalid_rule", "supported verifiers: sha256, json_fields, native_verified")

    def native_receipt(self, task_id):
        require(self.runner is not None, "native_unavailable", "no project runner is attached")
        try:
            # Runner.receipt replays verify_all; legacy cards can contain cmd_ok.
            # Inspect the journal card before calling any native verification.
            state = self.runner.state(task_id)
            card = state.get("card")
            require(isinstance(card, dict) and card.get("id") == task_id, "native_mismatch", "native card identity differs")
            allowed_checks = {"file_exists", "file_absent", "file_contains", "file_not_contains", "file_sha", "json_eq", "json_has_item"}
            for part in [card, *card.get("steps", [])]:
                for check in part.get("verify") or []:
                    require(isinstance(check, dict) and check.get("kind") in allowed_checks, "native_scope", "native card requires a check outside the read-only scope")
            receipt = self.runner.receipt(task_id, write=False)
        except Problem:
            raise
        except Exception as error:
            raise Problem("native_unavailable", "native task or receipt unavailable") from error
        require(isinstance(receipt, dict) and receipt.get("task_id") == task_id, "native_mismatch", "native task ID differs")
        return receipt

    def handle(self, action, payload, *, actor, role):
        """Trusted dispatcher injects actor and role; payload is untrusted JSON."""
        actor, p = ident(actor), obj(payload)
        require(role in ROLES and action in ROLES[role], "forbidden","operation outside granted scope")
        require("project" not in p or p["project"] == self.project, "scope","project mismatch")
        if action == "import":
            with self.tx() as db:
                return self.import_pack(db, p)
        if action == "native_status":
            with self.tx(False) as db:
                id_ = ident(p.get("id"))
                raw = db.execute("SELECT spec,rule FROM tasks WHERE id=?", (id_,)).fetchone()
                require(raw is not None, "not_found", "unknown requirement")
                predicate = parse(raw["rule"])["predicate"] if raw["rule"] else {}
                native = predicate.get("native_id", parse(raw["spec"])["task_id"])
            receipt = self.native_receipt(native)
            return {"id": id_, "native_id": native, "board_id": "act-" + native, "status": receipt.get("status"),
                    "verified": (receipt.get("live_verify") or {}).get("ok") is True,
                    "journal_head": (receipt.get("journal") or {}).get("head")}
        with self.tx(action not in READ and action != "complete") as db:
            now = int(time.time())
            paused = bool(db.execute("SELECT paused FROM scope").fetchone()[0])
            if action in READ:
                return self.read(db, action, p, paused, now)
            request_id = ident(p.get("request_id"))
            body_hash = digest(encode([action,p]).encode())
            saved = self.replay(db, actor, request_id, body_hash)
            if saved is not None:
                return saved
            if action != "complete":
                result = self.change(db, action, p, actor, paused, now)
                db.execute("INSERT INTO receipts VALUES(?,?,?,?)", (actor, request_id, body_hash, encode(result)))
                return result
            spec = self.completion_claim(db, p, actor)
        # The expensive file read/native verifier does not hold a database lock.
        sha, snapshot, native_proof = self.verify_artifact(spec, p)
        with self.tx() as db:
            saved = self.replay(db, actor, request_id, body_hash)
            if saved is not None:
                return saved
            live = self.completion_claim(db, p, actor)
            require((live["spec_hash"], live["rule"]) == (spec["spec_hash"], spec["rule"]), "spec_conflict", "contract changed during verification")
            id_, accepted_at = live["id"], int(time.time())
            verifier = parse(live["rule"])["by"]
            db.execute("INSERT INTO evidence VALUES(?,?,?,?,?,?,?,?,?)",
                       (id_, p["artifact"], sha, snapshot, live["spec_hash"], live["rule"], verifier, actor, accepted_at))
            if native_proof:
                db.execute("INSERT INTO native_evidence VALUES(?,?,?,?)", (id_, *native_proof))
            db.execute("UPDATE tasks SET state='done',actor=NULL,lease=NULL,expires=NULL WHERE id=?", (id_,))
            result = {"id": id_, "state": "done", "sha256": sha, "test_id": parse(live["spec"])["test_id"], "accepted_at": accepted_at}
            db.execute("INSERT INTO receipts VALUES(?,?,?,?)", (actor, request_id, body_hash, encode(result)))
            return result

    @staticmethod
    def replay(db, actor, request_id, body_hash):
        old = db.execute("SELECT body_hash,result FROM receipts WHERE actor=? AND request_id=?", (actor, request_id)).fetchone()
        if not old:
            return None
        require(old[0] == body_hash, "idempotency_conflict", "request ID reused with different arguments")
        result = parse(old[1])
        if "lease" in result:
            live = db.execute("SELECT state,lease,expires FROM tasks WHERE id=?", (result["id"],)).fetchone()
            result["lease_current"] = bool(live and live[0] == "leased" and live[1] == result["lease"] and live[2] > int(time.time()))
        return {**result, "replayed": True}

    @staticmethod
    def completion_claim(db, payload, actor):
        require(not db.execute("SELECT paused FROM scope").fetchone()[0], "stopped", "project stopped")
        row = db.execute("SELECT * FROM tasks WHERE id=?", (ident(payload.get("id")),)).fetchone()
        require(row is not None, "not_found", "unknown requirement")
        require(row["state"] == "leased" and row["actor"] == actor and row["lease"] == payload.get("lease")
                and row["expires"] > int(time.time()), "stale_lease", "claim expired, revoked, or owned by another worker")
        require(bool(row["rule"]), "needs_verifier", "owner must bind a verifier for this acceptance criterion")
        return row

    def dispatch(self, action, payload, *, actor, role):
        """Return an HTTP-style status and JSON object for the authenticated chat host."""
        try:
            return 200, {"ok": True, "result": self.handle(action, payload, actor=actor, role=role)}
        except Problem as error:
            if error.code in {"scope", "forbidden", "native_scope"}:
                status = 403
            elif error.code == "not_found":
                status = 404
            elif error.code in {"invalid", "invalid_json", "invalid_rule"}:
                status = 400
            else:
                status = 409
            return status, {"ok": False, "error": error.code, "detail": str(error)}
        except (ValueError, UnicodeError, TypeError, RecursionError):
            return 400, {"ok": False, "error": "invalid_input", "detail": "invalid JSON document or payload"}
        except OSError:
            return 409, {"ok": False, "error": "artifact_io", "detail": "artifact could not be opened in project scope"}
        except sqlite3.Error:
            return 503, {"ok": False, "error": "ledger_unavailable", "detail": "task ledger unavailable"}

    def read(self, db, action, p, paused, now):
        if action == "status":
            return {"project":self.project,"paused":paused,"total":db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0],
                    "accepted":db.execute("SELECT COUNT(*) FROM evidence").fetchone()[0]}
        items = ranked(self.tasks(db),now)
        if action == "show":
            id_ = ident(p.get("id"))
            row = next((r for r in items if r["id"] == id_),None)
            require(row is not None,"not_found","unknown requirement")
            proof = db.execute("SELECT name,sha256,spec_hash,verifier,worker,accepted_at FROM evidence WHERE id=?", (id_,)).fetchone()
            native = db.execute("SELECT native_task,journal_head,receipt_sha256 FROM native_evidence WHERE id=?", (id_,)).fetchone()
            return {**row,"evidence": dict(proof) if proof else None,"native_evidence":dict(native) if native else None}
        if action == "list":
            offset,limit=p.get("offset",0),p.get("limit",50)
            require(type(offset) is int and offset >= 0 and type(limit) is int and 1 <= limit <= 500,"invalid","invalid pagination")
            return {"total":len(items),"offset":offset,"items":[self.summary(r) for r in items[offset:offset+limit]]}
        best=next((r for r in items if r["state"] in ("open","expired") and not r["waiting_for"]),None)
        return {"next": None if paused or not best else self.summary(best),
                "reason":"project_stopped" if paused else "no_ready_task" if not best else "effective_priority_then_direct_dependents_then_stable_id"}

    @staticmethod
    def summary(row):
        return {**{k:row[k] for k in ("id","state","waiting_for","effective_priority","unblocks_direct","has_verifier")},
                **{k:row["spec"][k] for k in ("title","task_id","priority","test_id")}}

    def change(self,db,action,p,actor,paused,now):
        if action in ("stop","resume") and "id" not in p:
            stopping = action == "stop"
            db.execute("UPDATE scope SET paused=?", (stopping,))
            if stopping:
                db.execute("UPDATE tasks SET state='open',actor=NULL,lease=NULL,expires=NULL WHERE state='leased'")
            return {"project":self.project,"paused":stopping}
        if action == "claim" and "id" not in p:
            candidate=self.read(db,"next",{},paused,now)
            require(candidate["next"] is not None,"not_ready",candidate["reason"])
            id_=candidate["next"]["id"]
        else:
            id_=ident(p.get("id"))
        row=db.execute("SELECT * FROM tasks WHERE id=?",(id_,)).fetchone()
        require(row is not None,"not_found","unknown requirement")
        if action in ("stop","resume"):
            require(row["state"] != "done", "state", "accepted tasks retain their evidence")
            if action == "stop":
                db.execute("UPDATE tasks SET state='hold',actor=NULL,lease=NULL,expires=NULL WHERE id=?", (id_,))
            elif row["state"] == "hold":
                db.execute("UPDATE tasks SET state='open' WHERE id=?", (id_,))
            return {"id": id_, "state": db.execute("SELECT state FROM tasks WHERE id=?", (id_,)).fetchone()[0]}
        if action == "rule":
            require(row["state"] not in ("done","leased"),"state","bind verifier before active execution")
            require(p.get("spec_hash")==row["spec_hash"],"spec_conflict","verifier must match exact requirement")
            self.validate_rule(p.get("rule"))
            db.execute("UPDATE tasks SET rule=? WHERE id=?", (encode({"by":actor,"predicate":p["rule"]}),id_))
            return {"id":id_,"test_id":parse(row["spec"])["test_id"],"rule_bound":True}
        require(not paused,"stopped","project stopped")
        if action in ("claim","renew"):
            seconds=p.get("lease_seconds",300)
            require(type(seconds) is int and 1<=seconds<=86400,"invalid","invalid lease seconds")
        if action == "claim":
            require(row["state"]=="open" or row["state"]=="leased" and row["expires"]<=now,"not_ready","task is held, leased or completed")
            deps=parse(row["spec"])["depends"]
            blocked=[d for d in deps if db.execute("SELECT state FROM tasks WHERE id=?",(d,)).fetchone()[0]!="done"]
            require(not blocked,"blocked","unfinished: "+", ".join(blocked))
            token=secrets.token_urlsafe(24)
            db.execute("UPDATE tasks SET actor=?,lease=?,expires=?,state='leased',attempt=attempt+1 WHERE id=?", (actor,token,now+seconds,id_))
            return {"id":id_,"task_id":parse(row["spec"])["task_id"],"attempt":row["attempt"]+1,"lease":token,"expires":now+seconds,"lease_current":True}
        require(row["state"]=="leased" and row["actor"]==actor and row["lease"]==p.get("lease") and row["expires"]>now,
                "stale_lease","claim is expired, superseded, stopped or belongs to another worker")
        db.execute("UPDATE tasks SET expires=? WHERE id=?", (now + seconds, id_))
        return {"id": id_, "lease": row["lease"], "expires": now + seconds, "lease_current": True}

    def verify_artifact(self, row, payload):
        rule = parse(row["rule"])["predicate"]
        sha, data = self.artifact(payload.get("artifact"), rule["kind"] == "json_fields")
        require(sha == payload.get("sha256"), "digest_mismatch", "artifact does not match submitted digest")
        native_proof = None
        if rule["kind"] == "sha256":
            accepted = sha == rule["expected"]
        elif rule["kind"] == "native_verified":
            receipt = self.native_receipt(rule["native_id"])
            accepted = (receipt.get("status") == "done" and (receipt.get("live_verify") or {}).get("ok") is True
                        and bool((receipt.get("journal") or {}).get("head"))
                        and any(step.get("post_sha") == sha and step.get("status") == "done" for step in receipt.get("steps", [])))
            if accepted:
                native_proof = (rule["native_id"], receipt["journal"]["head"], digest(encode(receipt).encode()))
        else:
            try:
                actual = parse(data)
            except (ValueError, Problem, RecursionError) as error:
                raise Problem("acceptance_failed", "artifact is not valid strict JSON") from error
            accepted = type(actual) is dict and all(k in actual and encode(actual[k]) == encode(v) for k, v in rule["expected"].items())
        require(accepted, "acceptance_failed", "artifact did not satisfy the bound verifier")
        return sha, data, native_proof


def main(argv=None):
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("root","project","actor"):
        cli.add_argument("--"+key,required=True)
    cli.add_argument("--role",choices=tuple(ROLES),default="viewer")
    cli.add_argument("action",choices=sorted(ROLES["owner"]))
    arg=cli.add_mutually_exclusive_group()
    arg.add_argument("--data")
    arg.add_argument("--file",type=Path)
    opts=cli.parse_args(argv)
    try:
        data=parse(opts.file.read_bytes() if opts.file else opts.data or "{}")
        control=TaskControl(opts.root,opts.project)
        result=control.handle(opts.action,data,actor=opts.actor,role=opts.role)
        print(encode({"ok":True,"result":result}))
        return 0
    except (Problem,OSError,ValueError,TypeError,sqlite3.Error) as exc:
        print(encode({"ok":False,"error":exc.code if isinstance(exc,Problem) else type(exc).__name__, "detail":str(exc)}))
        return 1


if __name__=="__main__":
    sys.exit(main())
