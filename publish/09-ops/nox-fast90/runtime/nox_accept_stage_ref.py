"""Promote a verifier-approved commit only within a private disposable staging repo."""
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import tempfile

REF = "refs/heads/nox-accepted"
MAX_FILES = 32
MAX_BLOB = 1024 * 1024
_COMMIT = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?\Z")
_REL = re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\Z")

def _git(repo,*args):
    p=subprocess.run(["git","-c","core.hooksPath=/dev/null","-c","protocol.file.allow=never",
                     "-C",str(repo),*args],check=False,timeout=8,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                     env={"HOME":str(repo),"PATH":"/usr/bin:/bin","LANG":"C.UTF-8",
                          "GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":"/dev/null","GIT_TERMINAL_PROMPT":"0",
                          "GIT_OPTIONAL_LOCKS":"0","GIT_NO_REPLACE_OBJECTS":"1"})
    if p.returncode!=0:
        raise ValueError("staging Git precondition not met")
    return p.stdout

def new_private_stage():
    """Caller owns cleanup. Configuration cannot point this module at production."""
    return tempfile.TemporaryDirectory(prefix="nox-fast-stage-",dir="/tmp")

def _root(repo):
    repo=Path(repo)
    if repo.resolve(strict=True)!=repo.absolute() or repo.parent!=Path("/tmp") or not repo.name.startswith("nox-fast-stage-"):
        raise ValueError("not a disposable stage")
    for d in (repo,repo/".git"):
        s=d.lstat()
        if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.geteuid():
            raise ValueError("not an owned Git checkout")
    if repo.stat().st_mode & 0o077:
        raise ValueError("stage must be owner-only")
    if any((repo/".git"/name).exists() or (repo/".git"/name).is_symlink()
           for name in ("commondir","objects/info/alternates","objects/info/http-alternates")):
        raise ValueError("shared Git database not allowed")
    if _git(repo,"rev-parse","--absolute-git-dir").decode().strip()!=str(repo/".git"):
        raise ValueError("unexpected Git directory")
    return repo

def safe_path(name):
    if not isinstance(name,str) or len(name)>240 or not _REL.fullmatch(name):
        return False
    components=PurePosixPath(name).parts
    return (len(components)>=2 and components[0] in {"deploy","tests","docs","src","publish"}
            and all(x.startswith(".")==False and x.lower() not in {"secrets","credentials"} for x in components)
            and PurePosixPath(name).suffix in {".py",".js",".mjs",".ts",".json",".md",".txt"})

def accept_into_staging(repo,proposal,packet,current_base,trusted_verifiers,*,verify=None,now=None):
    if verify is None:
        from staging_acceptance import candidate_record as verify
    accepted=verify(proposal,packet,current_base,trusted_verifiers,now=now)
    base,candidate=proposal["base"],proposal["candidate"]
    if accepted.get("decision")!="ACCEPTED_ISOLATED_STAGING_ONLY" or accepted.get("base")!=base or accepted.get("candidate")!=candidate:
        raise ValueError("independent acceptance requires exact stage/base")
    if base!=current_base or not all(type(x) is str and _COMMIT.fullmatch(x) for x in (base,candidate)) or base==candidate:
        raise ValueError("invalid git object pins")
    rows=proposal["files"]
    if type(rows) is not dict or not 1<=len(rows)<=MAX_FILES or not all(safe_path(p) for p in rows):
        raise ValueError("paths outside automatic staging policy")
    repo=_root(repo)
    if _git(repo,"rev-parse","--verify",REF).decode().strip()!=base:
        raise ValueError("staging base changed")
    if _git(repo,"rev-list","--parents","-n","1",candidate).decode().split()!=[candidate,base]:
        raise ValueError("candidate is not one direct child of the verified base")
    raw=_git(repo,"diff-tree","--no-commit-id","-r","--no-renames","--name-status","-z",base,candidate)
    flat=raw.split(b"\x00")
    if not raw or flat[-1] or len(flat)!=2*len(rows)+1:
        raise ValueError("changed paths do not match manifest")
    changed={}
    for i in range(0,len(flat)-1,2):
        change,path=flat[i].decode("ascii"),flat[i+1].decode("ascii")
        if change not in ("A","M") or path in changed:
            raise ValueError("only regular-file additions and modifications are supported")
        changed[path]=change
    if set(changed)!=set(rows):
        raise ValueError("changed path manifest mismatch")
    for path in rows:
        stage_entry=_git(repo,"ls-tree",candidate,"--",path).split()
        before=_git(repo,"ls-tree",base,"--",path).split()
        if len(stage_entry)!=4 or stage_entry[:2]!=[b"100644",b"blob"] or (before and before[:2]!=[b"100644",b"blob"]):
            raise ValueError("unexpected file type")
        oid=stage_entry[2].decode("ascii")
        size=int(_git(repo,"cat-file","-s",oid))
        if not 0<=size<=MAX_BLOB:
            raise ValueError("oversized staged object")
        if hashlib.sha256(_git(repo,"cat-file","blob",oid)).hexdigest()!=rows[path]:
            raise ValueError("candidate content hash mismatch")
    _git(repo,"update-ref",REF,candidate,base)
    return {"scope":"isolated-staging-ref-only","base":base,"candidate":candidate,"files":len(rows),
            "production_changed":False,"code_executed":False}
