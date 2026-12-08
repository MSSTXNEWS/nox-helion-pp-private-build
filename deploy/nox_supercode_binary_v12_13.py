#!/usr/bin/env python3
"""NOX SuperCode v12.13 canonical binary codec and registry compiler.

Every inter-core/inter-worker message is a fixed 52-byte binary frame referencing
the EXISTING master passport's Code64 IDs and 4097..4134 opcodes.  No prompts,
JSON, free-form status strings, generated TextIDs, or tool permissions travel in
these frames.  Content belongs only to trusted EDGE/S03 adapters by opaque ID.

SOURCE-ONLY unless the owner stages and independently validates a K1 rollout.
No worker, daemon, queue, COMBANK/S03 writer, ToolGrant or service is created.
"""
from __future__ import annotations
import argparse, bisect, fcntl, hashlib, json, os, pathlib, stat, struct, sys
import tempfile, zlib
ROOT=pathlib.Path("/workspace/nox")
REG_REL="deploy/nox_supercode_v12_contract.json"
REG_GIT_BLOB="d8c0dce6d8be7173b8767b00b2b96c66a392f725"
POL_REL="deploy/nox_supercode_only_v12_13.json"
POL_GIT_BLOB="79de5e8a3b913a45f9a970ea5e84cc4820b6eff5"
SELF_REL="deploy/nox_supercode_binary_v12_13.py"
SCHEMA=13
MAGIC=0x4E4F5831
FRAME=struct.Struct("!IHHQQQQII")
CRC=struct.Struct("!I")
COMPILED_HEADER=struct.Struct("!4sHII")
COMPILED_MAGIC=b"NXS1"
EXPECTED_ENTRIES=4524
EXPECTED_OPS=38
EXPECTED_NS=74
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
OUTPUT_REL="state/nox_supercode_v12_13/registry.nxb"
class Hold(ValueError):pass

def sha(buf):return hashlib.sha256(buf).hexdigest()
def fnv32_ascii(txt):
    if not isinstance(txt,str):raise Hold("NON_STRING_ID")
    try:src=txt.encode("ascii")
    except UnicodeEncodeError:raise Hold("NON_ASCII_CANONICAL_ID") from None
    h=2166136261
    for b in src:
        h=((h^b)*16777619)&0xffffffff
    return h
def code64(ns_num,canonical_id):
    if type(ns_num) is not int or not(1<=ns_num<=0xffffffff):
        raise Hold("UNKNOWN_NAMESPACE_CODE")
    return (ns_num<<32)|fnv32_ascii(canonical_id)
def regular(path,limit=2500000):
    if path.is_symlink() or not path.is_file():raise Hold("SOURCE_UNTRUSTED_PATH")
    fd=os.open(str(path),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        meta=os.fstat(f.fileno())
        if not stat.S_ISREG(meta.st_mode) or meta.st_size<=0 or meta.st_size>limit:
            raise Hold("SOURCE_NONREGULAR_OR_TOO_LARGE")
        raw=f.read(limit+1)
    if len(raw)>limit:raise Hold("SOURCE_OVER_LIMIT")
    return raw
def run_git(repo,args):
    import subprocess
    try:
        p=subprocess.run(["git","-C",str(repo)]+list(args),
            stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,text=True,timeout=12,check=False)
        return p.stdout.strip() if p.returncode==0 else None
    except (OSError,subprocess.TimeoutExpired):return None
def check_source(root):
    if root!=ROOT:raise Hold("NOT_AUTHORIZED_NATIVE_K1")
    repo=root/"control_repo"
    for folder in (root,repo,repo/".git",root/"state"):
        if folder.is_symlink() or not folder.is_dir():
            raise Hold("NATIVE_WORKTREE_NOT_TRUSTED")
    if run_git(repo,["symbolic-ref","--quiet","--short","HEAD"])!="ops-activate":
        raise Hold("CONTROL_BRANCH_DRIFT")
    for rel,expected in ((REG_REL,REG_GIT_BLOB),(POL_REL,POL_GIT_BLOB)):
        path=repo/rel
        if run_git(repo,["rev-parse","HEAD:"+rel])!=expected:
            raise Hold("SOURCE_GIT_BLOB_DRIFT")
        if run_git(repo,["hash-object","--no-filters",str(path)])!=expected:
            raise Hold("SOURCE_WORKTREE_HASH_DRIFT")
    x=run_git(repo,["rev-parse","HEAD:"+SELF_REL])
    if not x or x!=run_git(repo,["hash-object","--no-filters",str(pathlib.Path(__file__))]):
        raise Hold("BINARY_CODEC_SOURCE_DRIFT")
    data=json.loads(regular(repo/REG_REL))
    pol=json.loads(regular(repo/POL_REL,100000))
    if pol.get("schema")!="NOX.SuperCodeOnly.CanonicalABI.v12.13":
        raise Hold("SUPERCODE_POLICY_SCHEMA")
    return data,pol
def validate_registry(doc):
    if type(doc)!=dict or doc.get("schema")!="nox.supercode.registry.v12.4":
        raise Hold("CANONICAL_REGISTRY_SCHEMA")
    rows=doc.get("entries");nss=doc.get("namespace_codes");opcodes=doc.get("opcodes")
    if type(rows)!=list or len(rows)!=EXPECTED_ENTRIES:raise Hold("REGISTRY_ENTRY_COUNT")
    if type(nss)!=dict or len(nss)!=EXPECTED_NS or len(set(nss.values()))!=EXPECTED_NS:
        raise Hold("REGISTRY_NAMESPACE_COUNT")
    if type(opcodes)!=dict or len(opcodes)!=EXPECTED_OPS or len(set(opcodes.values()))!=EXPECTED_OPS:
        raise Hold("REGISTRY_OPCODE_COUNT")
    if set(opcodes.values())!=set(range(4097,4135)):
        raise Hold("CANONICAL_OPCODE_SET_CHANGED")
    codes=[];seen=set()
    for r in rows:
        try:
            cid,ns,hexcode=r["id"],r["ns"],r["code64"]
            ns_num=nss[ns]
            compiled=code64(ns_num,cid)
            claimed=int(hexcode,16)
        except (KeyError,TypeError,ValueError):
            raise Hold("REGISTRY_ID_NAMESPACE_INVALID") from None
        if cid in seen or claimed!=compiled:
            raise Hold("CANONICAL_ID_COLLISION_OR_CODE64_DRIFT")
        seen.add(cid);codes.append(compiled)
    if len(set(codes))!=EXPECTED_ENTRIES:raise Hold("CODE64_COLLISION")
    return sorted(codes),sorted(opcodes.values())
def encode_frame(code,opcode,object_ref,trace_ref,task_ref,stop_epoch,flags,
                 codes,opcodes):
    values=(code,opcode,object_ref,trace_ref,task_ref,stop_epoch,flags)
    if any(type(x) is not int for x in values):
        raise Hold("BINARY_NUMERIC_FIELDS_ONLY")
    if code not in codes or opcode not in opcodes:raise Hold("UNREGISTERED_SUPERCODE")
    if not(0<code<=0xffffffffffffffff and 0<object_ref<2**64
           and 0<trace_ref<2**64 and 0<=task_ref<2**64
           and 0<=stop_epoch<2**32 and 0<=flags<=3):
        raise Hold("BINARY_FRAME_FIELD_RANGE")
    raw=FRAME.pack(MAGIC,SCHEMA,opcode,code,object_ref,trace_ref,task_ref,
                   stop_epoch,flags)
    return raw+CRC.pack(zlib.crc32(raw)&0xffffffff)
def decode_frame(raw,codes,opcodes):
    if type(raw) is not bytes or len(raw)!=FRAME.size+CRC.size:
        raise Hold("BINARY_FRAME_SIZE")
    expected=CRC.unpack(raw[-CRC.size:])[0]
    if zlib.crc32(raw[:FRAME.size])&0xffffffff!=expected:
        raise Hold("BINARY_CRC_MISMATCH")
    fields=FRAME.unpack(raw[:FRAME.size])
    magic,version,opcode,code,obj,trace,task,epoch,flags=fields
    if magic!=MAGIC or version!=SCHEMA:raise Hold("BINARY_MAGIC_OR_VERSION")
    if code not in codes or opcode not in opcodes:raise Hold("UNREGISTERED_SUPERCODE")
    if obj==0 or trace==0 or flags>3:raise Hold("BINARY_FRAME_INVALID")
    return (code,opcode,obj,trace,task,epoch,flags)
def compiled_bytes(codes,opcodes):
    if len(codes)!=EXPECTED_ENTRIES or len(opcodes)!=EXPECTED_OPS:
        raise Hold("BAD_BINARY_REGISTRY_INPUT")
    raw=COMPILED_HEADER.pack(COMPILED_MAGIC,SCHEMA,len(codes),len(opcodes))
    raw+=struct.pack("!"+str(len(codes))+"Q",*codes)
    raw+=struct.pack("!"+str(len(opcodes))+"H",*opcodes)
    return raw+hashlib.sha256(raw).digest()
def validate_compiled(raw):
    if len(raw)<COMPILED_HEADER.size+32:raise Hold("COMPILED_TOO_SHORT")
    core,tag=raw[:-32],raw[-32:]
    if hashlib.sha256(core).digest()!=tag:raise Hold("COMPILED_SHA_MISMATCH")
    magic,version,count,nop=COMPILED_HEADER.unpack(core[:COMPILED_HEADER.size])
    if magic!=COMPILED_MAGIC or version!=SCHEMA or count!=EXPECTED_ENTRIES or nop!=EXPECTED_OPS:
        raise Hold("COMPILED_SCHEMA_DRIFT")
    expected=COMPILED_HEADER.size+count*8+nop*2
    if len(core)!=expected:raise Hold("COMPILED_BINARY_SIZE")
    codes=struct.unpack_from("!"+str(count)+"Q",core,COMPILED_HEADER.size)
    ops=struct.unpack_from("!"+str(nop)+"H",core,COMPILED_HEADER.size+count*8)
    if list(codes)!=sorted(set(codes)) or list(ops)!=list(range(4097,4135)):
        raise Hold("COMPILED_CODE_ORDER_OR_DUPLICATE")
    return codes,ops
def stop_is_set(root):
    return any(os.path.lexists(str(p/s)) for p in (root,root/"state") for s in STOP)
def atomic_create(path,payload):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold("OUTPUT_PATH_UNTRUSTED")
    if path.exists():
        if regular(path,150000)!=payload:
            raise Hold("EXISTING_DIFFERENT_COMPILED_FILE")
        return "ALREADY_MATCHED"
    fd,tmp=tempfile.mkstemp(prefix=".nox-binary-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"wb") as file:
            file.write(payload);file.flush();os.fsync(file.fileno())
        os.chmod(tmp,0o600)
        if path.exists():raise Hold("CONCURRENT_COMPILE_EFFECT")
        os.replace(tmp,path)
        df=os.open(str(path.parent),os.O_RDONLY|getattr(os,"O_DIRECTORY",0))
        try:os.fsync(df)
        finally:os.close(df)
        if regular(path,150000)!=payload:raise Hold("COMPILED_READBACK_FAIL")
        return "COMPILED_SOURCE_ONLY_NO_RUNTIME_SWAP"
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def compile_once(root):
    if os.geteuid()!=0 or root!=ROOT:raise Hold("K1_ROOT_REQUIRED")
    if stop_is_set(root):raise Hold("OWNER_STOP_ACTIVE")
    doc,pol=check_source(root)
    codes,ops=validate_registry(doc)
    payload=compiled_bytes(codes,ops)
    validate_compiled(payload)
    folder=root/"state/nox_supercode_v12_13"
    if folder.is_symlink():raise Hold("STATE_DIR_SYMLINK")
    if not folder.exists():folder.mkdir(mode=0o700)
    if not folder.is_dir():raise Hold("STATE_DIR_NOT_DIRECTORY")
    lock=folder/"compile.lock"
    if lock.is_symlink():raise Hold("LOCK_SYMLINK")
    with lock.open("a+") as f:
        try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise Hold("PARALLEL_COMPILER")
        statx=atomic_create(folder/"registry.nxb",payload)
    return {"schema":SCHEMA,"status":statx,"sha256":sha(payload),
            "compiled_bytes":len(payload),"registered_code64":len(codes),
            "opcodes":len(ops),"no_text_inside_bus":True,
            "k1_runtime_switched":False,"fleet_15_attested":False,
            "COMBANK_ACCEPTED":False,"S03_REPLAY_VERIFIED":False}
def selftest():
    assert FRAME.size+CRC.size==52
    a=code64(40,"AUTH-001")
    assert a==int("0x0028b439cec5",16)
    codes=[a];ops=[4121]
    packet=encode_frame(a,4121,1,2,0,9,0,codes,ops)
    assert len(packet)==52
    assert decode_frame(packet,codes,ops)==(a,4121,1,2,0,9,0)
    for payload in (packet+b"hi",packet[:-1],bytes([packet[0]^1])+packet[1:]):
        try:decode_frame(payload,codes,ops)
        except Hold:pass
        else:raise AssertionError("BINARY_CORRUPTION_NOT_REJECTED")
    for invalid in (["text",4121,1,2,0,9,0],[a,10,1,2,0,9,0],
                    [a,4121,1,2,0,9,4]):
        try:encode_frame(*invalid,codes,ops)
        except Hold:pass
        else:raise AssertionError("ILLEGAL_SUPERCODE_ACCEPTED")
    return {"selftest":"SOURCE_ONLY_PASS","frame_bytes":52,"code64":4524,
            "canonical_opcodes":38,"K1":"NOT_PROBED"}
def main(argv=None):
    cli=argparse.ArgumentParser()
    mode=cli.add_mutually_exclusive_group(required=True)
    for v in ("selftest","audit","compile"):
        mode.add_argument("--"+v,action="store_true")
    cli.add_argument("--root",default=str(ROOT))
    a=cli.parse_args(argv);root=pathlib.Path(a.root)
    if a.selftest:
        print(json.dumps(selftest(),sort_keys=True));return 0
    try:
        if a.compile:result=compile_once(root)
        else:
            doc,policy=check_source(root)
            codes,ops=validate_registry(doc)
            data=compiled_bytes(codes,ops)
            validate_compiled(data)
            result={"schema":SCHEMA,"status":"SOURCE_REGISTRY_AUDIT_ONLY",
                    "entries":len(codes),"opcodes":len(ops),"binary_bytes":len(data),
                    "compiled_digest":sha(data),"native_autos_running":"NOT_ATTESTED"}
        print(json.dumps(result,sort_keys=True));return 0
    except (Hold,OSError,ValueError,TypeError,KeyError) as e:
        print(json.dumps({"schema":SCHEMA,"status":"HOLD_SOURCE_OR_NATIVE_REQUIRED",
                          "reason":str(e)[:160] if isinstance(e,Hold)
                          else type(e).__name__},sort_keys=True))
        return 75
if __name__=="__main__":raise SystemExit(main())
