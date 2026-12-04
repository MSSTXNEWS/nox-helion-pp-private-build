from datetime import datetime,timezone
import hashlib
from pathlib import Path
import subprocess
import unittest

from nox_accept_stage_ref import new_private_stage,accept_into_staging
from staging_acceptance import manifest_sha256,seal,Hold

NOW=datetime(2026,12,4,23,0,tzinfo=timezone.utc)
KEY=b"k"*32
NAME="publish/01-backend/core/handler.py"

def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),"-c","user.name=Fixture","-c","user.email=fixture@example.test",
                                    *args],stderr=subprocess.DEVNULL).decode().strip()

class RefTest(unittest.TestCase):
    def setUp(self):
        self.work=new_private_stage()
        self.addCleanup(self.work.cleanup)
        self.root=Path(self.work.name)
        git(self.root,"init","-q")
        git(self.root,"commit","-q","--allow-empty","-m","base")
        self.base=git(self.root,"rev-parse","HEAD")
        git(self.root,"update-ref","refs/heads/nox-accepted",self.base)
        f=self.root/NAME; f.parent.mkdir(parents=True)
        data=b"raise RuntimeError('must never execute')\n"
        f.write_bytes(data)
        git(self.root,"add",NAME)
        git(self.root,"commit","-q","-m","candidate")
        self.rev=git(self.root,"rev-parse","HEAD")
        self.p={"base":self.base,"candidate":self.rev,"author":"builder","files":{NAME:hashlib.sha256(data).hexdigest()}}
    def packet(self,p):
        r={"schema":"nox.isolated-stage.receipt.v1","author":"builder","verifier":"verifier","run_id":"run-1",
           "checked_at":"2026-12-04T22:59:49Z","scope":"isolated-staging","status":"PASS","base":self.base,
           "candidate":self.rev,"manifest_sha256":manifest_sha256(p["files"]),"evidence_sha256":"d"*64}
        return {"receipt":r,"hmac_sha256":seal(KEY,r)}
    def test_exact_signed_commit_promoted_only_in_disposable_ref(self):
        got=accept_into_staging(self.root,self.p,self.packet(self.p),self.base,{"verifier":KEY},now=NOW)
        self.assertFalse(got["production_changed"])
        self.assertFalse(got["code_executed"])
        self.assertEqual(git(self.root,"rev-parse","refs/heads/nox-accepted"),self.rev)
    def test_signed_but_wrong_blob_hash_never_promoted(self):
        self.p["files"][NAME]="a"*64
        with self.assertRaisesRegex(ValueError,"content hash mismatch"):
            accept_into_staging(self.root,self.p,self.packet(self.p),self.base,{"verifier":KEY},now=NOW)
        self.assertEqual(git(self.root,"rev-parse","refs/heads/nox-accepted"),self.base)
    def test_unsigned_does_not_move_ref(self):
        receipt=self.packet(self.p)
        receipt["hmac_sha256"]="f"*64
        with self.assertRaises(Hold):
            accept_into_staging(self.root,self.p,receipt,self.base,{"verifier":KEY},now=NOW)
        self.assertEqual(git(self.root,"rev-parse","refs/heads/nox-accepted"),self.base)
