#!/usr/bin/env python3
"""NOX v12 pre-card -> Step0 -> lease -> evidence -> review -> COMBANK candidate.
SAFE CANARY ONLY. No shell, internet, privilege, model calls, code execution or deploy.
Do not treat a local candidate as a production COMBANK receipt.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import tempfile
import time

SCHEMA="nox.exec.v12.canary"
SAFE_HANDLER="sha256_goal"
ACCESS=("cloudflare","caddy","firewall","proxy","dns","ssh","token","secret","password",
        "credential","auth","access","tunnel","keys","доступ","пароль","ключ","туннел")
ID=re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,80}$")
GI=1024**3

def packed(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False)
def sha(data):
    return hashlib.sha256(data).hexdigest()
def clock():
    return time.time()

class Executor:
    def __init__(self, base):
        self.base=Path(base).resolve()
        self.base.mkdir(mode=0o700,parents=True,exist_ok=True)
        self.store=self.base/"objects"
        self.store.mkdir(mode=0o700,exist_ok=True)
        self.db=self.base/"state.sqlite3"
        with self.conn() as c:
            c.executescript("""
              CREATE TABLE IF NOT EXISTS jobs(
                id TEXT PRIMARY KEY, rev INTEGER NOT NULL DEFAULT 1,
                source TEXT NOT NULL, enriched TEXT, state TEXT NOT NULL,
                reason TEXT NOT NULL DEFAULT '', owner TEXT NOT NULL DEFAULT '',
                attempt INTEGER NOT NULL DEFAULT 0, fence INTEGER NOT NULL DEFAULT 0,
                lease_until REAL NOT NULL DEFAULT 0, artifact TEXT, artifact_sha TEXT,
                created REAL NOT NULL, updated REAL NOT NULL
              );
              CREATE TABLE IF NOT EXISTS audit(
                seq INTEGER PRIMARY KEY AUTOINCREMENT, job TEXT NOT NULL,
                event TEXT NOT NULL, proof TEXT NOT NULL, at REAL NOT NULL
              );
              CREATE TABLE IF NOT EXISTS review(
                job TEXT NOT NULL, rev INTEGER NOT NULL, attempt INTEGER NOT NULL,
                fence INTEGER NOT NULL, digest TEXT NOT NULL, reviewer TEXT NOT NULL,
                passed INTEGER NOT NULL CHECK(passed IN (0,1)),
                PRIMARY KEY(job,rev,attempt,fence)
              );
              CREATE TABLE IF NOT EXISTS local_candidates(
                job TEXT NOT NULL, rev INTEGER NOT NULL, attempt INTEGER NOT NULL,
                fence INTEGER NOT NULL, digest TEXT NOT NULL, reviewer TEXT NOT NULL,
                candidate_id TEXT NOT NULL, PRIMARY KEY(job,rev)
              );
            """)
    def conn(self):
        c=sqlite3.connect(str(self.db),isolation_level=None,timeout=10)
        c.row_factory=sqlite3.Row
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA busy_timeout=10000")
        return c
    def audit(self,c,job,event,proof):
        c.execute("INSERT INTO audit(job,event,proof,at) VALUES (?,?,?,?)",
                  (job,event,packed(proof),clock()))
    def transact(self,method,*args):
        with self.conn() as c:
            c.execute("BEGIN IMMEDIATE")
            try:
                ret=method(c,*args)
                c.execute("COMMIT")
                return ret
            except Exception:
                c.execute("ROLLBACK")
                raise
    def get(self,c,job):
        r=c.execute("SELECT * FROM jobs WHERE id=?",(job,)).fetchone()
        if r is None: raise ValueError("unknown job")
        return dict(r)
    def create(self,job,goal,kind="local_proof",deps=(),caps=(),priority=50):
        if not ID.fullmatch(job) or not isinstance(goal,str) or not goal.strip() or len(goal)>4000:
            raise ValueError("invalid job or goal")
        if type(priority) is not int or not 0<=priority<=100:
            raise ValueError("invalid priority")
        if any(not isinstance(d,str) or not ID.fullmatch(d) for d in deps) or len(set(deps))!=len(deps) or job in deps:
            raise ValueError("invalid dependencies")
        if any(not isinstance(cap,str) for cap in caps): raise ValueError("invalid capabilities")
        source={"schema":SCHEMA,"task_id":job,"goal":goal,"kind":kind,
                "dependencies":list(deps),"requested_caps":list(caps),"priority":priority,
                "criteria":["artifact is readable","artifact SHA matches","independent review"],
                "source":"operator","expected_artifact":"json"}
        def action(c):
            c.execute("INSERT INTO jobs(id,source,state,created,updated) VALUES (?,?,?,?,?)",
                      (job,packed(source),"CARD",clock(),clock()))
            self.audit(c,job,"CARD_CREATED",{"source_sha":sha(packed(source).encode())})
            return source
        return self.transact(action)
    def enrich(self,job):
        def action(c):
            r=self.get(c,job)
            if r["state"] not in ("CARD","HOLD"):
                raise ValueError("cannot enrich active/terminal job")
            original=json.loads(r["source"])
            deps=original["dependencies"]
            reasons=[]
            kind=str(original["kind"]).casefold()
            scope=" ".join([original["goal"],kind]+original["requested_caps"]).casefold()
            if any(w in scope for w in ACCESS): reasons.append("HOLD_ACCESS_SCOPE")
            if kind!="local_proof": reasons.append("HOLD_HANDLER_UNREGISTERED")
            if not original["criteria"]: reasons.append("HOLD_EMPTY_CRITERIA")
            for dep in deps:
                row=c.execute("SELECT state FROM jobs WHERE id=?",(dep,)).fetchone()
                if not row or row[0]!="COMBANK_ACCEPTED":
                    reasons.append("HOLD_DEPENDENCY:"+dep)
            # Spec is additive and versioned; this never overwrites source.
            spec={"schema":"nox.job-spec.v12","task_id":job,"revision":r["rev"],
                  "source_sha":sha(r["source"].encode()),"handler":SAFE_HANDLER if kind=="local_proof" else None,
                  "input":{"goal":original["goal"]},"criteria":original["criteria"]+
                  ["owner+attempt+fence required","lease valid","no privilege expansion"],
                  "depends_on":deps,"requested_caps":original["requested_caps"],
                  "sandbox":"local_only","external_effects":False}
            status="HOLD" if reasons else "READY"
            c.execute("UPDATE jobs SET enriched=?,state=?,reason=?,updated=? WHERE id=?",
                      (packed(spec),status,";".join(reasons),clock(),job))
            self.audit(c,job,"STEP0",{"state":status,"reasons":reasons,"spec_sha":sha(packed(spec).encode())})
            return {"task":job,"status":status,"reasons":reasons,"spec":spec}
        return self.transact(action)
    def ready_jobs(self):
        with self.conn() as c:
            rows=c.execute("SELECT * FROM jobs WHERE state='READY' ORDER BY created ASC").fetchall()
            return [r["id"] for r in sorted(rows,key=lambda x:(-(json.loads(x["source"])["priority"]+min(20,int((clock()-x["created"])/900))),x["created"]))]
    def recover_expired(self):
        # Reclaim abandoned work; never accept an expired attempt.
        def action(c):
            rows=c.execute("SELECT id,attempt,fence,state FROM jobs WHERE state IN ('RUNNING','SUBMITTED','REVIEWED') AND lease_until<=?",(clock(),)).fetchall()
            for row in rows:
                c.execute("UPDATE jobs SET state='READY',reason='LEASE_RECOVERED',owner='',lease_until=0,artifact=NULL,artifact_sha=NULL,updated=? WHERE id=?",
                          (clock(),row["id"]))
                self.audit(c,row["id"],"LEASE_RECOVERED",{"previous_state":row["state"],"attempt":row["attempt"],"fence":row["fence"]})
            return {"requeued":len(rows)}
        return self.transact(action)
    def claim(self,job,owner,ttl=30):
        if not ID.fullmatch(owner) or not 3<=ttl<=900: raise ValueError("invalid claim")
        def action(c):
            r=self.get(c,job)
            if r["state"] not in ("READY","RUNNING"): raise ValueError("HOLD_NOT_READY")
            if r["state"]=="RUNNING" and r["lease_until"]>clock():
                raise ValueError("HOLD_OWNED")
            if not r["enriched"]: raise ValueError("HOLD_NO_SPEC")
            spec=json.loads(r["enriched"])
            if spec["handler"]!=SAFE_HANDLER: raise ValueError("HOLD_HANDLER")
            for dep in spec["depends_on"]:
                d=c.execute("SELECT state FROM jobs WHERE id=?",(dep,)).fetchone()
                if not d or d[0]!="COMBANK_ACCEPTED": raise ValueError("HOLD_DEPENDENCY")
            newf=r["fence"]+1
            newa=r["attempt"]+1
            c.execute("UPDATE jobs SET state='RUNNING',owner=?,attempt=?,fence=?,lease_until=?,updated=? WHERE id=?",
                      (owner,newa,newf,clock()+ttl,clock(),job))
            self.audit(c,job,"CLAIM",{"owner":owner,"attempt":newa,"fence":newf})
            return {"job":job,"owner":owner,"attempt":newa,"fence":newf,"rev":r["rev"]}
        return self.transact(action)
    def owned(self,c,token):
        r=self.get(c,token["job"])
        if (r["owner"]!=token["owner"] or r["attempt"]!=token["attempt"] or
            r["fence"]!=token["fence"] or r["rev"]!=token["rev"] or
            r["lease_until"]<=clock() or r["state"]!="RUNNING"):
            raise ValueError("STALE_FENCE_OR_LEASE")
        return r
    def renew(self,token,ttl=30):
        if not 3<=ttl<=900: raise ValueError("invalid ttl")
        def action(c):
            self.owned(c,token)
            c.execute("UPDATE jobs SET lease_until=?,updated=? WHERE id=?",
                      (clock()+ttl,clock(),token["job"]))
            return True
        return self.transact(action)
    def _object(self,job,attempt,fence):
        return self.store/("%s-a%d-f%d.json"%(job,attempt,fence))
    def execute_canary(self,token):
        # No model or arbitrary code: only deterministic built-in local proof.
        def action(c):
            r=self.owned(c,token)
            spec=json.loads(r["enriched"])
            if spec["handler"]!=SAFE_HANDLER: raise ValueError("HOLD_HANDLER")
            expected=sha(spec["input"]["goal"].encode("utf-8"))
            payload={"schema":"nox.artifact.canary.v1","job":token["job"],"rev":r["rev"],
                     "attempt":token["attempt"],"fence":token["fence"],"digest_of_goal":expected}
            content=(packed(payload)+"\n").encode()
            path=self._object(token["job"],token["attempt"],token["fence"])
            fd,tmp=tempfile.mkstemp(prefix=".obj-",dir=self.store)
            try:
                with os.fdopen(fd,"wb") as out:
                    out.write(content);out.flush();os.fsync(out.fileno())
                os.chmod(tmp,0o600)
                os.replace(tmp,path)
            finally:
                if os.path.exists(tmp): os.unlink(tmp)
            c.execute("UPDATE jobs SET state='SUBMITTED',artifact=?,artifact_sha=?,updated=? WHERE id=?",
                      (str(path),sha(content),clock(),token["job"]))
            self.audit(c,token["job"],"SUBMITTED",{"sha":sha(content),"attempt":token["attempt"],"fence":token["fence"]})
            return {"path":str(path),"sha":sha(content)}
        return self.transact(action)
    def verify(self,token,reviewer,passed=True):
        if reviewer==token["owner"] or not ID.fullmatch(reviewer): raise ValueError("reviewer not independent")
        # No truthiness coercion: false, "false", 0, {}, etc NEVER imply pass.
        if type(passed) is not bool: raise ValueError("review must be typed boolean")
        def action(c):
            r=self.get(c,token["job"])
            if (r["state"]!="SUBMITTED" or r["owner"]!=token["owner"] or
                r["attempt"]!=token["attempt"] or r["fence"]!=token["fence"] or
                r["rev"]!=token["rev"] or r["lease_until"]<=clock()):
                raise ValueError("STALE_REVIEW")
            path=self._object(token["job"],token["attempt"],token["fence"])
            if str(path)!=r["artifact"]: raise ValueError("PATH_MISMATCH")
            fd=os.open(path,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
            with os.fdopen(fd,"rb") as f:
                if not stat.S_ISREG(os.fstat(f.fileno()).st_mode): raise ValueError("NOT_REGULAR")
                content=f.read(4097)
                if len(content)>4096: raise ValueError("ARTIFACT_TOO_LARGE")
            spec=json.loads(r["enriched"])
            body=json.loads(content)
            valid=(sha(content)==r["artifact_sha"] and
                   body["digest_of_goal"]==sha(spec["input"]["goal"].encode("utf-8")) and
                   body["attempt"]==token["attempt"] and body["fence"]==token["fence"])
            good=(passed is True and valid)
            c.execute("INSERT INTO review(job,rev,attempt,fence,digest,reviewer,passed) VALUES (?,?,?,?,?,?,?)",
                      (token["job"],token["rev"],token["attempt"],token["fence"],r["artifact_sha"],reviewer,int(good)))
            c.execute("UPDATE jobs SET state=?,reason=?,updated=? WHERE id=?",
                      ("REVIEWED" if good else "HOLD","" if good else "REVIEW_FAILED",clock(),token["job"]))
            self.audit(c,token["job"],"REVIEW",{"reviewer":reviewer,"passed":good,"sha":r["artifact_sha"]})
            return good
        return self.transact(action)
    def candidate(self,token,reviewer):
        # Deliberately local candidate, not an actual COMBANK terminal acceptance.
        def action(c):
            r=self.get(c,token["job"])
            if (r["state"]!="REVIEWED" or r["owner"]!=token["owner"] or
                r["rev"]!=token["rev"] or r["attempt"]!=token["attempt"] or
                r["fence"]!=token["fence"] or r["lease_until"]<=clock()):
                raise ValueError("NOT_REVIEWED_OR_STALE")
            review=c.execute("SELECT reviewer,passed,digest FROM review WHERE job=? AND rev=? AND attempt=? AND fence=?",
                             (token["job"],token["rev"],token["attempt"],token["fence"])).fetchone()
            if not review or review[0]!=reviewer or review[1]!=1 or review[2]!=r["artifact_sha"]:
                raise ValueError("REVIEW_MISMATCH")
            receipt=sha(("%s:%s:%s:%s"%(token["job"],token["rev"],token["attempt"],r["artifact_sha"])).encode())
            c.execute("INSERT INTO local_candidates(job,rev,attempt,fence,digest,reviewer,candidate_id) VALUES (?,?,?,?,?,?,?)",
                      (token["job"],token["rev"],token["attempt"],token["fence"],r["artifact_sha"],reviewer,receipt))
            c.execute("UPDATE jobs SET state='CANDIDATE',updated=? WHERE id=?",(clock(),token["job"]))
            self.audit(c,token["job"],"LOCAL_CANDIDATE_NOT_COMBANK",{"candidate_id":receipt})
            return {"state":"LOCAL_CANDIDATE_NOT_COMBANK","candidate_id":receipt,"job":token["job"]}
        return self.transact(action)
    def record_fault(self,kind,evidence):
        # 24/7 repair supervisor INPUT: fingerprint and bounded recurrence; NO auto-apply.
        if not ID.fullmatch(kind) or not isinstance(evidence,dict):
            raise ValueError("invalid observation")
        payload=packed(evidence)
        if len(payload)>4096: raise ValueError("oversized observation")
        fp=sha((kind+":"+payload).encode())
        def action(c):
            row=c.execute("SELECT observations FROM audit WHERE job=? AND event='FAULT_OBSERVED'",
                          (fp,)).fetchall()
            self.audit(c,fp,"FAULT_OBSERVED",{"kind":kind,"evidence_sha":sha(payload.encode()),"repeat":len(row)+1})
            return {"fingerprint":fp,"observations":len(row)+1,
                    "next":"REPRODUCE_IN_SANDBOX","auto_apply":False}
        return self.transact(action)

def test():
    # tempfile path: isolated and fully removable test state
    with tempfile.TemporaryDirectory(prefix="nox-v12-test-") as p:
        e=Executor(p)
        e.create("alpha","deterministic proof")
        assert e.enrich("alpha")["status"]=="READY"
        assert e.ready_jobs()==["alpha"]
        a=e.claim("alpha","workerA",ttl=30)
        try:
            e.claim("alpha","workerB")
            raise AssertionError("double claim")
        except ValueError as ex: assert "HOLD_OWNED" in str(ex)
        e.execute_canary(a)
        assert e.verify(a,"reviewerB",True) is True
        receipt=e.candidate(a,"reviewerB")
        assert receipt["state"]=="LOCAL_CANDIDATE_NOT_COMBANK"
        assert e.get(e.conn(),"alpha")["state"]=="CANDIDATE"
        e.create("blocked","edit Cloudflare password","local_proof")
        assert e.enrich("blocked")["status"]=="HOLD"
        e.create("unknown","write source code","model_coder")
        assert "HOLD_HANDLER_UNREGISTERED" in e.enrich("unknown")["reasons"]
        e.create("dep","depend on alpha","local_proof",["alpha"])
        assert e.enrich("dep")["status"]=="HOLD"  # candidate != accepted
        e.create("fence","stale owner check")
        e.enrich("fence")
        t=e.claim("fence","workerA",ttl=30)
        with e.conn() as c: c.execute("UPDATE jobs SET lease_until=? WHERE id=?",(clock()-1,"fence"))
        new=e.claim("fence","workerB",ttl=30)
        assert new["fence"]>t["fence"]
        try:
            e.execute_canary(t)
            raise AssertionError("stale worker could write")
        except ValueError as ex: assert "STALE_FENCE_OR_LEASE" in str(ex)
        e.create("bad","reject false proof");e.enrich("bad")
        b=e.claim("bad","workerA");e.execute_canary(b)
        for v in ("false",0,{},None):
            try:
                e.verify(b,"reviewerB",v)
                raise AssertionError("false proof accepted")
            except ValueError as ex: assert "typed" in str(ex)
        assert e.verify(b,"reviewerB",False) is False
        assert e.get(e.conn(),"bad")["state"]=="HOLD"
        assert e.record_fault("MODEL_503",{"port":"local"})["auto_apply"] is False
        e.create("recover","check crash during submit");e.enrich("recover")
        dead=e.claim("recover","workerA");e.execute_canary(dead)
        with e.conn() as c: c.execute("UPDATE jobs SET lease_until=? WHERE id=?",(clock()-1,"recover"))
        assert e.recover_expired()["requeued"] == 1
        newer=e.claim("recover","workerB")
        assert newer["fence"]>dead["fence"]
        try:
            e.verify(dead,"reviewerB",True)
            raise AssertionError("expired submission accepted")
        except ValueError as ex: assert "STALE_REVIEW" in str(ex)
    return {"ok":True,"suite":"deterministic_canary","scope":"isolated_canary","comb_bank":"NOT_CONNECTED",
            "production":"NOT_DEPLOYED","server":"NOT_ATTESTED_BY_THIS_TEST"}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("command",choices=["selftest","status","demo"])
    parser.add_argument("--state-dir",default="/workspace/nox/state/nox_exec_v12_canary")
    args=parser.parse_args()
    if args.command=="selftest":
        print(packed(test()));return
    e=Executor(args.state_dir)
    if args.command=="status":
        with e.conn() as c:
            counts=[dict(r) for r in c.execute("SELECT state,COUNT(*) AS n FROM jobs GROUP BY state")]
            print(packed({"schema":SCHEMA,"counts":counts,"production":"HOLD","comb_bank":"NOT_CONNECTED"}))
        return
    if args.command=="demo":
        import uuid
        name="demo-"+uuid.uuid4().hex[:12]
        e.create(name,"Canary deterministic evidence")
        enriched=e.enrich(name)
        token=e.claim(name,"localworker")
        artifact=e.execute_canary(token)
        verified=e.verify(token,"independentreviewer",True)
        candidate=e.candidate(token,"independentreviewer")
        print(packed({"card":name,"step0":enriched["status"],"artifact_sha":artifact["sha"],
                      "verified":verified,"candidate":candidate,"production":"HOLD"}))
if __name__=="__main__":
    main()
