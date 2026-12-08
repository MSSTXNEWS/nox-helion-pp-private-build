#!/usr/bin/env python3
"""NOX HELION OneMind v15: guarded unified native MegaPrint.

Preserves original 4524 Code64, 38 opcodes, 32 clusters, 15 existing AUTO slots,
and the one authoritative OwnerPort, queue, GPU owner, S03, COMBANK and STOP.
Adds 12 binary IR schemas, seven C05 self-review gates, typed wave council,
vibe-code acceptance, Spanish sworn translation gate, photo fidelity gate,
source/capability inventory and an exact-once native AUTO15 attempt.

This does not replace the live binary bus, certify machine translation,
write COMBANK/S03 or bypass image safety. No cold-weight cleanup, model downloads,
duplicate daemon or auto-training.
"""
from __future__ import annotations
from dataclasses import dataclass, replace
import argparse
import datetime as dt
import fcntl
import hashlib
import hmac
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import struct
import subprocess
import sys
import tempfile
import time

SCHEMA="nox.onemind.megaprint.v15"
ROOT=Path("/workspace/nox")
CHECKOUT=ROOT/"control_repo"
STATE=ROOT/"state"
REPORTS=ROOT/"control_reports"
STAGE=STATE/"nox_onemind_v15"
INTENT=STAGE/"intent.json"
LOCK=STAGE/"once.lock"
GRAPH=STAGE/"graph.nxb"
IRSCHEMA=STAGE/"ir_schema.nxb"
OUT=REPORTS/"NOX_ONEMIND_V15_UNIFIED_MEGAPRINT.json"
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
PINS={
 "deploy/nox_supercode_v12_contract.json":"d8c0dce6d8be7173b8767b00b2b96c66a392f725",
 "deploy/nox_onemind_v14_unified_megaprint.py":"4425cd91d55e34fc47b74453eff3d4a4b6bda7ab",
 "deploy/nox_supercode_binary_v12_13.py":"ea4ae51ffad1dbc445e390d9ca03a4eb6ee10fc4",
 "deploy/nox_k1_native_boot_v12.py":"57585ac6723bbf652f68a6769ebac64b697660ac",
 "deploy/nox_auto15_native_megafleet_v12_8.py":"313f798177fdb3c98781ccf0f1487635f52f4282",
 "deploy/nox_v136_auto15_native_24x7.py":"18511bb6d3b0f5837a9412da2782e043b9ea5a17",
 "deploy/nox_v137_global_readback.py":"b04d38d75ffd15a4e5ed09004abcc32b81210051",
 "deploy/model_map.json":"f45b6bed31d3008762f4539ae68acc06b62f465f",
 "deploy/nox_v138_weight_tiers.json":"701791a8856182b38c27cdaae9d89110bbd4dc0e",
}
# All IR type IDs are internal typed values, never new opcode/Code64.
IR_NAMES=("SelfStateIR","GoalIR","EvidenceIR","BeliefIR","WorldStateIR",
          "PlanIR","ReflectionIR","AttentionIR","CapabilityIR",
          "EffectIR","CheckpointIR","LearningIR")
IR_OWNERS=(1,1,3,1,3,1,5,6,8,7,6,3)
FRAME=struct.Struct("!4sBBBBQQQQQQQQ")
SCHEMA_HEADER=struct.Struct("!4sHH")
SCHEMA_ROW=struct.Struct("!BBHQ")
MARK=b"OM15"
IRVER=1
SCHEMA_MAGIC=b"NIR1"
RV_GOAL,RV_KNOWLEDGE,RV_APPROACH,RV_PLAN,RV_PROGRESS,RV_RESULT,RV_LEARNING=range(1,8)
KEEP,HOLD,RESEARCH,DEEPEN,REPLAN,BUILD,REJECT=range(7)
ROLE_ADVISOR_A,ROLE_ADVISOR_B,ROLE_JUDGE=1,2,3
class GuardError(RuntimeError):pass

def sha(buf):
    return hashlib.sha256(buf).hexdigest()
def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def u64(n,positive=False):
    if type(n) is not int or n<(1 if positive else 0) or n>=1<<64:
        raise GuardError("HOLD_IR_NUMBER")
    return n
def raw_regular(path,limit=2500000):
    if path.is_symlink() or not path.is_file():
        raise GuardError("HOLD_SOURCE_PATH")
    fd=os.open(str(path),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as fp:
        st=os.fstat(fp.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size>limit:
            raise GuardError("HOLD_SOURCE_KIND")
        data=fp.read(limit+1)
    if len(data)>limit:raise GuardError("HOLD_SOURCE_SIZE")
    return data
def git(*args):
    try:
        p=subprocess.run(["git","-C",str(CHECKOUT),*args],capture_output=True,
                         text=True,stdin=subprocess.DEVNULL,timeout=14,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise GuardError("HOLD_GIT_EXEC") from None
    if p.returncode:raise GuardError("HOLD_GIT_RC")
    return p.stdout.strip()
def verify_source():
    if os.geteuid()!=0:raise GuardError("HOLD_ROOT_REQUIRED")
    for p in (ROOT,CHECKOUT,STATE,REPORTS,CHECKOUT/".git"):
        if p.is_symlink() or not p.is_dir():
            raise GuardError("HOLD_NATIVE_DIRECTORY")
    if git("symbolic-ref","--quiet","--short","HEAD")!="ops-activate":
        raise GuardError("HOLD_CONTROL_BRANCH")
    for rel,pin in PINS.items():
        p=CHECKOUT/rel
        if not p.is_file() or p.is_symlink():
            raise GuardError("HOLD_MISSING_PINNED_FILE")
        if git("rev-parse","HEAD:"+rel)!=pin or git("hash-object","--no-filters",str(p))!=pin:
            raise GuardError("HOLD_SOURCE_BLOB_DRIFT:"+p.name)
    mine="deploy/"+Path(__file__).name
    if git("rev-parse","HEAD:"+mine)!=git("hash-object","--no-filters",str(Path(__file__))):
        raise GuardError("HOLD_V15_SOURCE_DRIFT")
def trusted_module(relative,name):
    if relative not in PINS:raise GuardError("HOLD_UNPINNED_MODULE")
    path=CHECKOUT/relative
    if path.is_symlink() or not path.is_file():raise GuardError("HOLD_MODULE_SOURCE")
    spec=importlib.util.spec_from_file_location(name,str(path))
    if spec is None or spec.loader is None:raise GuardError("HOLD_MODULE_SPEC")
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
@dataclass(frozen=True)
class IR:
    kind:int
    core:int
    flags:int
    task_ref:int
    revision:int
    object_ref:int
    parent_ref:int
    evidence_ref:int
    owner_epoch:int
    stop_epoch:int
    source_code64:int
    phase:int=0

def pack_ir(a):
    if type(a) is not IR:raise GuardError("HOLD_IR_TYPE")
    if type(a.kind) is not int or not 1<=a.kind<=12:raise GuardError("HOLD_IR_KIND")
    if type(a.core) is not int or a.core!=IR_OWNERS[a.kind-1]:
        raise GuardError("HOLD_IR_OWNER")
    if type(a.phase) is not int or not 0<=a.phase<=7:raise GuardError("HOLD_IR_PHASE")
    if type(a.flags) is not int or a.flags not in (0,1):raise GuardError("HOLD_IR_FLAGS")
    nums=(u64(a.task_ref,True),u64(a.revision,True),u64(a.object_ref,True),
          u64(a.parent_ref),u64(a.evidence_ref),u64(a.owner_epoch,True),
          u64(a.stop_epoch),u64(a.source_code64,True))
    data=FRAME.pack(MARK,IRVER,a.kind,a.phase,a.flags,*nums)
    return data+hashlib.sha256(data).digest()
def unpack_ir(buf):
    if type(buf) is not bytes or len(buf)!=FRAME.size+32:
        raise GuardError("HOLD_IR_FRAME_SIZE")
    if not hmac.compare_digest(hashlib.sha256(buf[:-32]).digest(),buf[-32:]):
        raise GuardError("HOLD_IR_DIGEST")
    mark,version,kind,phase,flags,*nums=FRAME.unpack(buf[:-32])
    if mark!=MARK or version!=IRVER:raise GuardError("HOLD_IR_ABI")
    if type(kind) is not int or not 1<=kind<=12:raise GuardError("HOLD_IR_KIND")
    # Full validation through pack_ir disallows invalid flags and zero refs.
    obj=IR(kind,IR_OWNERS[kind-1],flags,*nums,phase=phase)
    pack_ir(obj)
    return obj
def schema_bytes(cmap):
    if len(cmap)!=32:raise GuardError("HOLD_SCHEMA_CLUSTERS")
    payload=bytearray(SCHEMA_HEADER.pack(SCHEMA_MAGIC,IRVER,len(IR_NAMES)))
    for kind,core in enumerate(IR_OWNERS,1):
        first=(core-1)*4+1
        payload.extend(SCHEMA_ROW.pack(kind,core,0,u64(cmap[first],True)))
    return bytes(payload)+hashlib.sha256(payload).digest()

@dataclass(frozen=True)
class Measure:
    attested:bool
    goal_ok:bool
    constraints_ok:bool
    acceptance_ok:bool
    source_count:int
    uncertainty_bp:int
    contradictions:int
    missing_handler:bool
    missing_dependency:bool
    alternative_gain_bp:int
    alternative_evidence_ref:int
    prediction_error_bp:int
    new_material_evidence:bool
    owner_lease_ok:bool
    stop_ok:bool
    independent_accepted:bool
    lesson_proven:bool

def checked_measure(m):
    if type(m) is not Measure:raise GuardError("HOLD_REVIEW_TYPE")
    for n in ("attested","goal_ok","constraints_ok","acceptance_ok",
              "missing_handler","missing_dependency","new_material_evidence",
              "owner_lease_ok","stop_ok","independent_accepted","lesson_proven"):
        if type(getattr(m,n)) is not bool:raise GuardError("HOLD_REVIEW_BOOLEAN")
    for n in ("source_count","uncertainty_bp","contradictions",
              "alternative_gain_bp","alternative_evidence_ref","prediction_error_bp"):
        u64(getattr(m,n))
    for n in ("uncertainty_bp","alternative_gain_bp","prediction_error_bp"):
        if getattr(m,n)>10000:raise GuardError("HOLD_REVIEW_RANGE")
    return m
class ReviewEngine:
    # Same task/revision/stage/evidence is never an unlimited critique loop.
    def __init__(self,max_revisits=2):
        if type(max_revisits) is not int or not 1<=max_revisits<=4:
            raise GuardError("HOLD_REVIEW_BUDGET")
        self.max_revisits=max_revisits
        self.seen={}
    def evaluate(self,phase,task_ref,revision,evidence_ref,m):
        u64(task_ref,True);u64(revision,True);u64(evidence_ref)
        if type(phase) is not int or not 1<=phase<=7:
            raise GuardError("HOLD_REVIEW_PHASE")
        m=checked_measure(m)
        if not m.attested or not m.stop_ok:return HOLD
        if phase in (RV_PROGRESS,RV_RESULT,RV_LEARNING) and not m.owner_lease_ok:
            return HOLD
        if phase==RV_GOAL:
            result=KEEP if m.goal_ok and m.constraints_ok and m.acceptance_ok else HOLD
        elif phase==RV_KNOWLEDGE:
            result=(DEEPEN if m.contradictions else
                    RESEARCH if m.source_count==0 or m.uncertainty_bp>5000 else KEEP)
        elif phase==RV_APPROACH:
            result=(BUILD if m.missing_handler else
                    REPLAN if m.alternative_evidence_ref>0 and
                    m.alternative_gain_bp>=1500 else KEEP)
        elif phase==RV_PLAN:
            result=(HOLD if not m.acceptance_ok else
                    DEEPEN if m.missing_dependency else KEEP)
        elif phase==RV_PROGRESS:
            result=(REPLAN if m.new_material_evidence and
                    m.prediction_error_bp>=3500 else KEEP)
        elif phase==RV_RESULT:
            result=KEEP if m.independent_accepted else REJECT
        else:
            result=KEEP if m.independent_accepted and m.lesson_proven else HOLD
        if result in (RESEARCH,DEEPEN,REPLAN,BUILD):
            key=(task_ref,revision,phase,evidence_ref)
            self.seen[key]=self.seen.get(key,0)+1
            if self.seen[key]>self.max_revisits:return HOLD
        return result

class WorkingCAS:
    """Numeric shadow-only: NOT a second durable task queue or S03."""
    def __init__(self):self.by_task={}
    def install(self,ir,expected_revision):
        if type(ir) is not IR:raise GuardError("HOLD_CAS_TYPE")
        if ir.kind not in (2,6,7,10,11):raise GuardError("HOLD_CAS_KIND")
        current=self.by_task.get(ir.task_ref)
        if current is None:
            if expected_revision!=0 or ir.revision!=1:
                raise GuardError("HOLD_CAS_GENESIS")
        elif type(expected_revision) is not int or current.revision!=expected_revision or \
             ir.revision!=expected_revision+1 or ir.owner_epoch!=current.owner_epoch or \
             ir.stop_epoch!=current.stop_epoch:
            raise GuardError("HOLD_STALE_TASK_OR_STOP")
        self.by_task[ir.task_ref]=ir
        return ir.revision

@dataclass(frozen=True)
class Wave:
    task_ref:int
    revision:int
    wave:int
    advisor_a:int
    advisor_b:int
    judge:int
    evidence_ref:int
    stop_epoch:int

class Council:
    """Waves use 3 DISTINCT existing AUTO slots; no new process or queue."""
    def plan(self,task_ref,revision,waves,available=15,stop_epoch=0):
        u64(task_ref,True);u64(revision,True);u64(stop_epoch)
        if type(waves) is not int or not 1<=waves<=12:
            raise GuardError("HOLD_WAVE_SLIDER_RANGE")
        if type(available) is not int or not 3<=available<=15:
            raise GuardError("HOLD_REAL_WORKER_COUNT")
        plan=[]
        for w in range(waves):
            a=1+(3*w)%available
            b=1+(3*w+1)%available
            judge=1+(3*w+2)%available
            if len({a,b,judge})!=3:raise GuardError("HOLD_COUNCIL_COLLISION")
            plan.append(Wave(task_ref,revision,w+1,a,b,judge,0,stop_epoch))
        return tuple(plan)
    def judge_wave(self,proposal_a,proposal_b,falsifier_a,falsifier_b,
                   evidence_ref,independent_judge_pass,expected_gain_bp,
                   next_wave_approved):
        for x in (proposal_a,proposal_b,falsifier_a,falsifier_b,evidence_ref):
            u64(x,True)
        if len({proposal_a,proposal_b,falsifier_a,falsifier_b})!=4:
            raise GuardError("HOLD_COUNCIL_NONINDEPENDENT")
        if type(independent_judge_pass) is not bool or type(next_wave_approved) is not bool:
            raise GuardError("HOLD_COUNCIL_JUDGE")
        if type(expected_gain_bp) is not int or not 0<=expected_gain_bp<=10000:
            raise GuardError("HOLD_COUNCIL_UTILITY")
        if not independent_judge_pass:return REJECT
        return DEEPEN if next_wave_approved and expected_gain_bp>=500 else KEEP

@dataclass(frozen=True)
class VibeCandidate:
    task_ref:int
    revision:int
    source_sha:str
    patch_sha:str
    sandboxed:bool
    tests_pass:bool
    independent_judge:bool
    owner_grant:bool
    stop_valid:bool
    rollback_ready:bool
    measured_gain_bp:int

def release_candidate(c):
    if type(c) is not VibeCandidate:raise GuardError("HOLD_CODE_TYPE")
    u64(c.task_ref,True);u64(c.revision,True)
    if any(type(getattr(c,n)) is not bool for n in (
        "sandboxed","tests_pass","independent_judge","owner_grant",
        "stop_valid","rollback_ready")):raise GuardError("HOLD_CODE_BOOLEAN")
    if type(c.measured_gain_bp) is not int or not 0<=c.measured_gain_bp<=10000:
        raise GuardError("HOLD_CODE_UTILITY")
    for value in (c.source_sha,c.patch_sha):
        if type(value) is not str or re.fullmatch(r"[a-f0-9]{64}",value) is None:
            raise GuardError("HOLD_CODE_DIGEST")
    return ("READY_FOR_EXISTING_CANARY_ONLY" if
            all((c.sandboxed,c.tests_pass,c.independent_judge,
                 c.owner_grant,c.stop_valid,c.rollback_ready)) and
            c.measured_gain_bp>0 else "HOLD_NO_CODE_RELEASE")

@dataclass(frozen=True)
class SwornTranslation:
    task_ref:int
    original_sha:str
    source_lang:int
    target_lang:int
    opus_model_attested:bool
    legal_seed_verified:bool
    legal_claims_have_exact_passages:bool
    consent:bool
    nllb_noncommercial:bool
    human_jurado_signed:bool

def sworn_gate(c):
    if type(c) is not SwornTranslation:raise GuardError("HOLD_SWORN_TYPE")
    u64(c.task_ref,True)
    if type(c.original_sha) is not str or not re.fullmatch("[0-9a-f]{64}",c.original_sha):
        raise GuardError("HOLD_SWORN_ORIGINAL_SHA")
    if type(c.source_lang) is not int or type(c.target_lang) is not int or \
       c.source_lang not in (1,2,3) or c.target_lang not in (1,2,3) or \
       c.source_lang==c.target_lang:raise GuardError("HOLD_SWORN_LANGUAGE")
    if any(type(getattr(c,n)) is not bool for n in (
            "opus_model_attested","legal_seed_verified",
            "legal_claims_have_exact_passages","consent",
            "nllb_noncommercial","human_jurado_signed")):
        raise GuardError("HOLD_SWORN_FIELD")
    if not c.consent:return "HOLD_PRIVACY_CONSENT"
    if c.nllb_noncommercial:return "HOLD_NLLB_NC_FOR_PRODUCTION"
    if not c.opus_model_attested:return "HOLD_OPUS_MODEL_NOT_ATTESTED"
    if not(c.legal_seed_verified and c.legal_claims_have_exact_passages):
        return "HOLD_UNVERIFIED_LEGAL_CLAIMS"
    # A model boolean is not a cryptographic certificate or a jurado identity.
    return ("HOLD_NATIVE_JURADO_SIGNATURE_VERIFICATION" if c.human_jurado_signed
            else "MACHINE_DRAFT_NOT_OFFICIAL_SWORN")

@dataclass(frozen=True)
class PhotoTask:
    task_ref:int
    original_sha:str
    edit_mask_ref:int
    model_attested:bool
    original_preserved:bool
    unrequested_blur:bool
    unrequested_masking:bool
    authorized:bool
    safety_policy_pass:bool
    output_sha:str

def photo_gate(c):
    if type(c) is not PhotoTask:raise GuardError("HOLD_PHOTO_TYPE")
    u64(c.task_ref,True);u64(c.edit_mask_ref)
    for x in (c.original_sha,c.output_sha):
        if type(x) is not str or not re.fullmatch("[0-9a-f]{64}",x):
            raise GuardError("HOLD_PHOTO_SHA")
    if any(type(getattr(c,n)) is not bool for n in (
        "model_attested","original_preserved","unrequested_blur",
        "unrequested_masking","authorized","safety_policy_pass")):
        raise GuardError("HOLD_PHOTO_FIELD")
    if not c.authorized or not c.safety_policy_pass:return "HOLD_PHOTO_AUTH_POLICY"
    if not c.model_attested:return "HOLD_IMAGE_MODEL_NOT_ATTESTED"
    if not c.original_preserved:return "HOLD_ORIGINAL_NOT_PRESERVED"
    if c.unrequested_blur or c.unrequested_masking:return "HOLD_UNREQUESTED_IMAGE_ALTERATION"
    return "PHOTO_OUTPUT_NEEDS_NATIVE_VISUAL_REVIEW"


# PIXEL+CURVE photograph pipeline: values are geometry/graphic channels, not
# model prompts or censorship controls. Real image generation happens only in
# an existing authorized image adapter; these checks NEVER claim it happened.
@dataclass(frozen=True)
class PixelCurvePhotoIR:
    task_ref:int
    original_sha:str
    output_sha:str
    width:int
    height:int
    bit_depth:int
    channels:int
    color_space:int
    mask_ref:int
    # Fixed-point normalized Q0.16 tone curve knots (x,y) in ascending order.
    tone_curve:tuple
    # Cubic Bezier path: ((x0,y0),(x1,y1),(x2,y2),(x3,y3)).
    bezier_paths:tuple
    original_preserved:bool
    edits_isolated_to_mask:bool
    unrequested_blur:bool
    unrequested_coverage:bool
    unrequested_stylization:bool
    optics_consistent:bool
    anatomy_consistent:bool
    skin_microtexture_consistent:bool
    lighting_shadows_consistent:bool
    identity_preserved_when_required:bool
    authorized:bool
    image_policy_pass:bool
    model_attested:bool

def q16(v):
    if type(v) is not int or not 0<=v<=65535:
        raise GuardError("HOLD_PHOTO_FIXED_POINT")
    return v
def bezier_q16(segment,t):
    """Pure integer cubic Bezier for raster masks in normalized coordinates."""
    if type(segment) is not tuple or len(segment)!=4:
        raise GuardError("HOLD_PHOTO_BEZIER_POINTS")
    for p in segment:
        if type(p) is not tuple or len(p)!=2:raise GuardError("HOLD_PHOTO_BEZIER_POINT")
        for value in p:q16(value)
    q16(t)
    w=65535;u=w-t
    denom=w*w*w
    return tuple((
        u*u*u*segment[0][axis]+3*u*u*t*segment[1][axis]+
        3*u*t*t*segment[2][axis]+t*t*t*segment[3][axis]+denom//2
    )//denom for axis in (0,1))
def apply_tone_curve_q16(knots,value):
    q16(value)
    if type(knots) is not tuple or not 2<=len(knots)<=32:
        raise GuardError("HOLD_PHOTO_TONE_KNOTS")
    prevx=-1; prevy=-1
    for p in knots:
        if type(p) is not tuple or len(p)!=2:raise GuardError("HOLD_PHOTO_CURVE_KNOT")
        x,y=p;q16(x);q16(y)
        if x<=prevx or y<prevy:raise GuardError("HOLD_PHOTO_NONMONOTONE_CURVE")
        prevx=x;prevy=y
    if knots[0][0]!=0 or knots[-1][0]!=65535:
        raise GuardError("HOLD_PHOTO_CURVE_ENDPOINT")
    for (x0,y0),(x1,y1) in zip(knots,knots[1:]):
        if value<=x1:
            return y0+(y1-y0)*(value-x0)//(x1-x0)
    return knots[-1][1]
def composite_masked_u16(original,edited,alpha):
    """Integer pixel compositing; alpha=0 preserves original bit-exactly.
    For final photometric blending, the native editor should first convert
    color into a linear-light working profile, then convert back on export.
    """
    q16(alpha)
    if type(original) is not tuple or type(edited) is not tuple or \
       len(original)!=3 or len(edited)!=3:
        raise GuardError("HOLD_PHOTO_RGB")
    for v in original+edited:q16(v)
    return tuple((a*(65535-alpha)+b*alpha+32767)//65535
                 for a,b in zip(original,edited))
def pixel_curve_gate(p):
    if type(p) is not PixelCurvePhotoIR:
        raise GuardError("HOLD_PHOTO_IR")
    u64(p.task_ref,True);u64(p.mask_ref,True)
    if any(type(x) is not str or re.fullmatch(r"[a-f0-9]{64}",x) is None
           for x in (p.original_sha,p.output_sha)):
        raise GuardError("HOLD_PHOTO_HASH")
    if type(p.width) is not int or type(p.height) is not int or \
       not 64<=p.width<=16384 or not 64<=p.height<=16384:
        raise GuardError("HOLD_PHOTO_DIMENSIONS")
    if p.bit_depth not in (8,16) or p.channels not in (3,4) or \
       p.color_space not in (1,2,3):  # sRGB, P3, linear RGB
        raise GuardError("HOLD_PHOTO_PIXEL_MODE")
    if type(p.bezier_paths) is not tuple or not 1<=len(p.bezier_paths)<=128:
        raise GuardError("HOLD_PHOTO_VECTOR_MASK")
    for segment in p.bezier_paths:
        bezier_q16(segment,0);bezier_q16(segment,65535)
    apply_tone_curve_q16(p.tone_curve,32767)
    bool_fields=("original_preserved","edits_isolated_to_mask",
        "unrequested_blur","unrequested_coverage","unrequested_stylization",
        "optics_consistent","anatomy_consistent","skin_microtexture_consistent",
        "lighting_shadows_consistent","identity_preserved_when_required",
        "authorized","image_policy_pass","model_attested")
    if any(type(getattr(p,name)) is not bool for name in bool_fields):
        raise GuardError("HOLD_PHOTO_BOOL")
    if not p.authorized or not p.image_policy_pass:
        return "HOLD_PHOTO_AUTH_POLICY"
    if not p.original_preserved or not p.edits_isolated_to_mask:
        return "HOLD_PHOTO_UNAUTHORIZED_PIXEL_CHANGE"
    if p.unrequested_blur or p.unrequested_coverage or p.unrequested_stylization:
        return "HOLD_PHOTO_UNREQUESTED_ARTIFACT"
    if not all((p.optics_consistent,p.anatomy_consistent,
                p.skin_microtexture_consistent,p.lighting_shadows_consistent,
                p.identity_preserved_when_required)):
        return "HOLD_PHOTOREALISM_FIDELITY"
    if not p.model_attested:
        return "HOLD_IMAGE_MODEL_NOT_ATTESTED"
    # Claims here are only asserted flags, not independent proof.
    return "PHOTO_PIXEL_CURVE_SOURCE_READY_NATIVE_VISUAL_JUDGE_REQUIRED"

def code_bound_ir(cmap,kind,task=123,revision=1,phase=0,evidence=44):
    core=IR_OWNERS[kind-1]
    return IR(kind,core,0,task,revision,100+kind,0,evidence,12,4,
              cmap[(core-1)*4+1],phase)
def selftest():
    test={k:(3<<32)|(k+700) for k in range(1,33)}
    raw=schema_bytes(test)
    assert len(raw)==SCHEMA_HEADER.size+12*SCHEMA_ROW.size+32
    assert raw[:4]==SCHEMA_MAGIC
    assert hmac.compare_digest(hashlib.sha256(raw[:-32]).digest(),raw[-32:])
    for kind in range(1,13):
        obj=code_bound_ir(test,kind)
        assert unpack_ir(pack_ir(obj))==obj
        bad=bytearray(pack_ir(obj));bad[13]^=0x40
        try:unpack_ir(bytes(bad));raise AssertionError("corruption accepted")
        except GuardError:pass
    e=ReviewEngine(max_revisits=2)
    ok=Measure(True,True,True,True,3,100,0,False,False,
               0,0,100,False,True,True,True,True)
    assert [e.evaluate(s,123,1,44,ok) for s in range(1,8)]==[KEEP]*7
    assert e.evaluate(1,123,1,44,replace(ok,goal_ok=False))==HOLD
    assert e.evaluate(2,123,1,44,replace(ok,contradictions=1))==DEEPEN
    assert e.evaluate(2,123,1,44,replace(ok,source_count=0))==RESEARCH
    assert e.evaluate(3,123,1,44,replace(ok,missing_handler=True))==BUILD
    assert e.evaluate(3,123,1,44,replace(ok,alternative_gain_bp=2000,
                               alternative_evidence_ref=88))==REPLAN
    assert e.evaluate(3,123,1,44,replace(ok,alternative_gain_bp=2000,
                               alternative_evidence_ref=0))==KEEP
    assert e.evaluate(4,123,1,44,replace(ok,missing_dependency=True))==DEEPEN
    assert e.evaluate(5,123,1,44,replace(ok,new_material_evidence=True,
                               prediction_error_bp=4200))==REPLAN
    assert e.evaluate(6,123,1,44,replace(ok,independent_accepted=False))==REJECT
    assert e.evaluate(7,123,1,44,replace(ok,lesson_proven=False))==HOLD
    assert e.evaluate(6,123,1,44,replace(ok,attested=False))==HOLD
    task=WorkingCAS();obj=code_bound_ir(test,2)
    assert task.install(obj,0)==1
    assert task.install(replace(obj,revision=2),1)==2
    try:task.install(replace(obj,revision=3),1);raise AssertionError("stale CAS accepted")
    except GuardError:pass
    m=replace(ok,source_count=0,new_material_evidence=True)
    ant=ReviewEngine(2)
    assert ant.evaluate(2,123,1,44,m)==RESEARCH
    assert ant.evaluate(2,123,1,44,m)==RESEARCH
    assert ant.evaluate(2,123,1,44,m)==HOLD
    waves=Council().plan(123,1,12,15)
    assert len(waves)==12 and len({waves[0].advisor_a,
                                       waves[0].advisor_b,waves[0].judge})==3
    assert Council().judge_wave(10,11,12,13,44,True,700,True)==DEEPEN
    assert Council().judge_wave(10,11,12,13,44,False,700,True)==REJECT
    example="a"*64
    vibe=VibeCandidate(123,1,example,"b"*64,True,True,True,True,True,True,160)
    assert release_candidate(vibe)=="READY_FOR_EXISTING_CANARY_ONLY"
    assert release_candidate(replace(vibe,independent_judge=False))=="HOLD_NO_CODE_RELEASE"
    sworn=SwornTranslation(123,example,1,2,True,True,True,True,False,False)
    assert sworn_gate(sworn)=="MACHINE_DRAFT_NOT_OFFICIAL_SWORN"
    assert sworn_gate(replace(sworn,nllb_noncommercial=True))=="HOLD_NLLB_NC_FOR_PRODUCTION"
    assert sworn_gate(replace(sworn,human_jurado_signed=True))=="HOLD_NATIVE_JURADO_SIGNATURE_VERIFICATION"
    assert sworn_gate(replace(sworn,legal_seed_verified=False))=="HOLD_UNVERIFIED_LEGAL_CLAIMS"
    photo=PhotoTask(123,example,100,True,True,False,False,True,True,"b"*64)
    assert photo_gate(photo)=="PHOTO_OUTPUT_NEEDS_NATIVE_VISUAL_REVIEW"
    assert photo_gate(replace(photo,unrequested_blur=True))=="HOLD_UNREQUESTED_IMAGE_ALTERATION"
    bez=((0,0),(10000,15000),(40000,50000),(65535,65535))
    assert bezier_q16(bez,0)==(0,0) and bezier_q16(bez,65535)==(65535,65535)
    assert apply_tone_curve_q16(((0,0),(65535,65535)),32767)==32767
    assert composite_masked_u16((1024,33000,65535),(65535,0,0),0)==(1024,33000,65535)
    assert composite_masked_u16((1024,33000,65535),(65535,0,0),65535)==(65535,0,0)
    gp=PixelCurvePhotoIR(123,example,"b"*64,1024,768,16,3,1,123,
        ((0,0),(65535,65535)),(bez,),
        True,True,False,False,False,True,True,True,True,True,True,True,True)
    assert pixel_curve_gate(gp)=="PHOTO_PIXEL_CURVE_SOURCE_READY_NATIVE_VISUAL_JUDGE_REQUIRED"
    assert pixel_curve_gate(replace(gp,unrequested_coverage=True))=="HOLD_PHOTO_UNREQUESTED_ARTIFACT"
    assert pixel_curve_gate(replace(gp,skin_microtexture_consistent=False))=="HOLD_PHOTOREALISM_FIDELITY"
    assert pixel_curve_gate(replace(gp,model_attested=False))=="HOLD_IMAGE_MODEL_NOT_ATTESTED"
    try:apply_tone_curve_q16(((0,0),(40000,50000),(65535,100)),1000);raise AssertionError()
    except GuardError:pass
    return {"schema":SCHEMA,"status":"OFFLINE_SELFTEST_PASS",
            "IR_types_roundtrip":12,"C05_phases":7,"numeric_cas":True,
            "anti_loop":True,"negative_digest_tests":12,
            "council_waves_tested":12,"vibe_gate":True,
            "sworn_gate":True,"photo_gate":True,
            "pixel_curve_photo":True,"bezier_mask_math":True,
            "pixel_compositing":True,"photoreal_fidelity_checks":True,
            "passport_gap_scout":"SOURCE_FUNCTION_READY_NATIVE_PROOF_REQUIRED",
            "live_native":"NOT_ATTESTED"}

def stop_markers():
    return [s for s in STOP if any(os.path.lexists(str(p/s))
                                   for p in (ROOT,STATE))]
def owner_readonly():
    info={"owner_attested":False,"owner_bound":False,"reason":"NO_TRUSTED_READBACK"}
    try:
        mod=trusted_module("deploy/nox_auto15_native_megafleet_v12_8.py",
                           "nox_v15_fleet_readonly")
        port=mod.valid_owner()
        snap=port.read_attested_snapshot()
        flags=("native_attested","queue_is_incumbent","owner_cas_healthy",
               "stop_healthy","s03_healthy","combank_healthy")
        if type(snap)!=dict or snap.get("schema")!="nox.owner-auto15.v12":
            raise GuardError("HOLD_OWNER_SCHEMA")
        if not all(snap.get(x) is True for x in flags):
            raise GuardError("HOLD_OWNER_HEALTH")
        if snap.get("stop_active") is not False:
            raise GuardError("HOLD_OWNER_STOP")
        age=snap.get("sample_age_s")
        if type(age) not in (float,int) or not 0<=age<=30:
            raise GuardError("HOLD_OWNER_STALE")
        if not all(type(snap.get(k)) is int and snap[k]>0 for k in (
                "owner_epoch","queue_revision","stop_epoch")):
            raise GuardError("HOLD_OWNER_EPOCH")
        info={"owner_attested":True,"owner_bound":True,"age_s":age,
              "owner_epoch":snap["owner_epoch"],"stop_epoch":snap["stop_epoch"],
              "active_lease_count":len(snap.get("active_leases") or []),
              "chat_active":snap.get("chat_state") not in
                            ("IDLE","ABSENT","NO_ACTIVE_CHAT")}
    except (GuardError,OSError,ImportError,ValueError,TypeError,KeyError) as err:
        info["reason"]=str(err)[:96] if type(err) is GuardError else type(err).__name__
    except Exception:
        info["reason"]="HOLD_OWNER_UNRECOGNIZED"
    return info
def root_snapshot():
    boot=None
    try:boot=raw_regular(Path("/proc/sys/kernel/random/boot_id"),256).decode().strip()
    except (GuardError,OSError,UnicodeError):pass
    try:
        fs=os.statvfs(str(ROOT));free=fs.f_bavail*fs.f_frsize
    except OSError:free=0
    return {"boot_id":boot,"stop_active":bool(stop_markers()),
            "disk_free_bytes":free,"owner":owner_readonly(),
            "COMBANK":"UNKNOWN_NO_NATIVE_TASK_RECEIPT",
            "S03":"UNKNOWN_NO_RESTART_REPLAY"}
def durable_json(path,payload):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise GuardError("HOLD_WRITE_PATH")
    data=(json.dumps(payload,ensure_ascii=False,sort_keys=True,allow_nan=False)+"\n").encode()
    fd,temp=tempfile.mkstemp(prefix=".nox-v15-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"wb") as file:
            file.write(data);file.flush();os.fsync(file.fileno())
        os.chmod(temp,0o600)
        os.replace(temp,path)
        df=os.open(str(path.parent),os.O_RDONLY|getattr(os,"O_DIRECTORY",0))
        try:os.fsync(df)
        finally:os.close(df)
    finally:
        if os.path.exists(temp):os.unlink(temp)
def no_replace(path,data):
    if path.is_symlink():raise GuardError("HOLD_STAGED_SYMLINK")
    if path.exists():
        if raw_regular(path,500000)!=data:raise GuardError("HOLD_STAGED_DRIFT")
        return "EXISTING_EXACT"
    if path.parent.is_symlink() or not path.parent.is_dir():
        raise GuardError("HOLD_STAGE_DIR")
    fd,temp=tempfile.mkstemp(prefix=".nox-v15-stage-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"wb") as file:
            file.write(data);file.flush();os.fsync(file.fileno())
        os.chmod(temp,0o600)
        try:os.link(temp,path)
        except FileExistsError:
            if raw_regular(path,500000)!=data:raise GuardError("HOLD_STAGE_RACE")
            return "EXISTING_EXACT"
        return "STAGED_EXACT"
    finally:
        if os.path.exists(temp):os.unlink(temp)
def stage_dir():
    if STAGE.is_symlink():raise GuardError("HOLD_STAGE_SYMLINK")
    if not STAGE.exists():STAGE.mkdir(mode=0o700)
    if not STAGE.is_dir():raise GuardError("HOLD_STAGE_MISSING")
def run_native(name,args,seconds):
    started=time.time()
    try:
        p=subprocess.run([sys.executable,"-I","-B",str(CHECKOUT/"deploy"/name),*args],
                         stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL,text=True,timeout=seconds,check=False)
        return {"rc":p.returncode,"started":started,"stdout_sha256":sha(p.stdout.encode())}
    except (OSError,subprocess.TimeoutExpired):
        return {"rc":75,"started":started,"status":"HOLD_NATIVE_UNKNOWN_EFFECT"}
def native_receipt(path,started):
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_mtime<started-2:
            return None
        r=json.loads(raw_regular(path,3000000))
        return r if type(r) is dict else None
    except (OSError,GuardError,ValueError,TypeError):
        return None
def prior_effects_unknown():
    # The incumbent poller pre-acknowledges slots; never replay an old command.
    inflight=STATE/"control_inflight.json"
    try:
        if inflight.is_file() and json.loads(raw_regular(inflight)) not in ({},None):
            return True
    except (OSError,ValueError,GuardError):
        return True
    legacy=STATE/"control_hashes.json"
    if not legacy.is_file() or legacy.is_symlink() or not inflight.is_file():
        return True
    if (STATE/"nox_onemind_v14"/"attempt.json").exists() and not (
            REPORTS/"NOX_ONEMIND_V14_UNIFIED_MEGAPRINT.json").is_file():
        return True
    return False

def native_model_census():
    """Only on-disk presence against pinned model_map and tier policy.
    A matching filename NEVER proves hash, loaded weights or usable inference.
    """
    import fnmatch
    report={"catalog_expected":91,"catalog_entries":0,"files_present":0,
            "files_missing":0,"files_unknown":0,"hot_present":0,"warm_present":0,
            "cold_on_disk":0,"weights_loaded":"UNVERIFIED",
            "model_inference":"UNVERIFIED","status":"UNKNOWN"}
    try:
        models=json.loads(raw_regular(CHECKOUT/"deploy/model_map.json",150000))
        policy=json.loads(raw_regular(CHECKOUT/"deploy/nox_v138_weight_tiers.json",12000))
        tiers=policy["tiers"]
        if type(models) is not dict or len(models)!=91:
            raise GuardError("HOLD_MODEL_CATALOG")
        tier_by_name={}
        for tier in ("hot","warm","cold"):
            for name in tiers[tier]:
                if name in tier_by_name:raise GuardError("HOLD_MODEL_TIER_DUP")
                tier_by_name[name]=tier
        if len(tier_by_name)!=91:
            raise GuardError("HOLD_MODEL_TIER_INCOMPLETE")
        for entry in models.values():
            if type(entry) is not dict or entry.get("name") not in tier_by_name:
                raise GuardError("HOLD_MODEL_CATALOG_ENTRY")
            report["catalog_entries"]+=1
            rel=entry.get("path")
            pattern=entry.get("include")
            if type(rel) is not str:
                raise GuardError("HOLD_MODEL_PATH")
            # Some canonical model entries intentionally have no include glob.
            # Do NOT infer missing weights or download when the glob is unknown.
            if pattern is None or pattern=="":
                report["files_unknown"]+=1
                continue
            if type(pattern) is not str:
                raise GuardError("HOLD_MODEL_GLOB_TYPE")
            p=Path(rel)
            if p.is_absolute() or ".." in p.parts or not p.parts or p.parts[0]!="models":
                raise GuardError("HOLD_MODEL_PATH")
            folder=ROOT/p
            found=False
            if folder.is_dir() and not folder.is_symlink():
                files_seen=0
                for directory,subdirs,filenames in os.walk(folder,followlinks=False):
                    subdirs[:]=[d for d in subdirs if not (Path(directory)/d).is_symlink()]
                    for fname in filenames:
                        files_seen+=1
                        if files_seen>2500:break
                        candidate=Path(directory)/fname
                        if not candidate.is_symlink() and fnmatch.fnmatch(fname,pattern):
                            found=True
                            break
                    if found or files_seen>2500:break
            if found:
                report["files_present"]+=1
                tier=tier_by_name[entry["name"]]
                if tier=="hot":report["hot_present"]+=1
                elif tier=="warm":report["warm_present"]+=1
                else:report["cold_on_disk"]+=1
            else:report["files_missing"]+=1
        if report["catalog_entries"] != (
                report["files_present"]+report["files_missing"]+report["files_unknown"]):
            raise GuardError("HOLD_MODEL_COUNT_INCONSISTENT")
        report["status"]="FILE_PRESENCE_PARTIAL_UNKNOWN_NO_INFERENCE_ATTESTED"
    except (OSError,ValueError,TypeError,KeyError,GuardError) as e:
        report["status"]="HOLD_CENSUS_"+(str(e) if type(e) is GuardError else type(e).__name__)
    return report

def native_service_census():
    """Supervisor state+auto-restart config evidence, not proof of reboot recovery."""
    report={"services_expected":18,"services_registered":0,
            "running":0,"autostart_config_count":0,
            "autorestart_config_count":0,"reboot_test":"NOT_PERFORMED",
            "supervisor_host_autostart":"UNKNOWN","status":"UNKNOWN"}
    try:
        register=json.loads(raw_regular(CHECKOUT/"deploy/nox_supercode_v12_contract.json",2500000))
        names=[row["name"].split("=",1)[-1] for row in register["entries"]
               if row.get("ns")=="SVC" and str(row.get("name","")).startswith("Supervisor=")]
        if len(names)!=18 or len(set(names))!=18:
            raise GuardError("HOLD_SERVICE_CATALOG")
        p=subprocess.run(["supervisorctl","status"],text=True,capture_output=True,
                         timeout=20,check=False,stdin=subprocess.DEVNULL)
        if p.returncode:raise GuardError("HOLD_SUPERVISOR")
        status={}
        for line in p.stdout.splitlines():
            parts=line.split()
            if len(parts)>=2:status[parts[0]]=parts[1]
        for name in names:
            if name in status:
                report["services_registered"]+=1
                if status[name]=="RUNNING":report["running"]+=1
            filename=Path("/etc/supervisor/conf.d")/(name+".conf")
            if filename.is_file() and not filename.is_symlink():
                data=raw_regular(filename,100000).decode("utf-8")
                if "[program:"+name+"]" in data:
                    if re.search(r"(?m)^\s*autostart\s*=\s*true\s*$",data):
                        report["autostart_config_count"]+=1
                    if re.search(r"(?m)^\s*autorestart\s*=\s*true\s*$",data):
                        report["autorestart_config_count"]+=1
        try:
            systemd=subprocess.run(["systemctl","is-enabled","supervisor"],
                                   text=True,capture_output=True,timeout=10,
                                   check=False,stdin=subprocess.DEVNULL)
            if systemd.returncode==0 and systemd.stdout.strip()=="enabled":
                report["supervisor_host_autostart"]="SYSTEMD_ENABLED_NO_REBOOT_PROOF"
        except (OSError,subprocess.TimeoutExpired):pass
        report["status"]="SUPERVISOR_CONFIG_OBSERVED_REBOOT_UNVERIFIED"
    except (OSError,ValueError,TypeError,KeyError,GuardError) as e:
        report["status"]="HOLD_SERVICES_"+(str(e) if type(e) is GuardError else type(e).__name__)
    return report

def capabilities():
    # These are exact required integration endpoints, not running implementations.
    return {
     "15_worker_fleet":"INCUMBENT_V136_ONLY",
     "waves_3_roles":"12_WAVE_SOURCE_VERIFIED_NOT_NATIVE_ROUTE",
     "vibe_code":"C08_GUARD_SOURCE_NOT_CONNECTED_TO_TOOLPORT",
     "sworn_translation":"SRV-BACKEND-011_POST_/v7/translate/sworn_NOT_ROUTED",
     "sworn_nllb":"RESEARCH_NONCOMMERCIAL_ONLY",
     "photo_edit":"PIXEL_CURVE_LAYERED_PHOTOREAL_SOURCE_ONLY_NATIVE_RENDER_UNVERIFIED",
     "photo_pipeline":"NONDESTRUCTIVE_BEZIER_MASK_TONE_CURVE_PIXEL_COMPOSITE",
     "photo_no_unrequested_censorship":"NO_BLUR_NO_COVER_NO_STYLIZE_WHEN_UNREQUESTED",
     "C05":"SEVEN_GATES_SOURCE_NOT_NATIVE_HOOK",
     "binary_transport":"V14_GRAPH_STAGED_NOT_RUNTIME_ACTIVATED",
     "poller_v4":"PRIVATE_CANDIDATE_NOT_CUTOVER",
     "independent_COMBANK":"NO_FRESH_NATIVE_RECEIPT",
     "S03_replay":"NO_FRESH_RESTART_REPLAY",
     "autostart_after_reboot":"NOT_NATIVE_REBOOT_TESTED",
     "model_weights_all_downloaded":"NOT_ATTESTED",
    }

def passport_selfcompletion_gaps(registry,services,models,owner):
    """C05 factual gap detection → C08 candidate specifications (not TaskIDs).

    The authoritative catalog contains 4524 ID labels; only the native
    OwnerPort and canonical one-queue can admit real TaskIDs. No invented
    handler, no auto claim, no untrusted model output executing shell.
    """
    if type(registry) is not dict or type(services) is not dict or \
            type(models) is not dict or type(owner) is not dict:
        raise GuardError("HOLD_GAP_INPUT_TYPE")
    rows=registry.get("entries")
    if type(rows) is not list or len(rows)!=4524:
        raise GuardError("HOLD_GAP_CANON_UNVERIFIED")
    idx={row["id"]:row for row in rows
         if type(row) is dict and type(row.get("id")) is str}
    targets=(
        ("NOX_OWNER_TASK_ORIGIN","CL-027",0,not owner.get("owner_attested",False),
         "NATIVE_OWNER_CAS_STOP_PORT_PROOF"),
        ("AUTO15_ACTUAL_PID","AUTO-15",0,
         services.get("running",0)<18,
         "NATIVE_15_PID_HEARTBEAT_AND_TASK_OWNERSHIP"),
        ("ONE_MIND_RUNTIME","CL-001",1,True,
         "C01_C08_TYPED_STATE_REAL_ADAPTER"),
        ("C05_SEMANTIC_REVIEW","CL-017",1,True,
         "SEVEN_STAGE_REAL_TASK_EVIDENCE_AND_REVISION"),
        ("FORGE_AUTOCODE","CL-030",1,True,
         "NATIVE_ISOLATED_CANDIDATE_TEST_INDEPENDENT_JUDGE"),
        ("S03_MEMORY_REPLAY","AUX-011",0,True,
         "EXACT_ACCEPTED_TASK_S03_RESTART_READBACK"),
        ("SWORN_TRANSLATOR","CL-025",1,True,
         "SRV_BACKEND_011_OPUS_MT_LEGAL_SEED_JURADO"),
        ("PHOTO_PIXEL_CURVE","CL-016",1,True,
         "REAL_IMAGE_MODEL_PIXELS_AND_UNMODIFIED_ROI"),
        ("COUNCIL_WAVES","CL-028",1,True,
         "NATIVE_ADVISOR_TWO_AND_INDEPENDENT_JUDGE_PER_WAVE"),
        ("HOT_WARM_WEIGHTS","MOD-001",1,
         models.get("files_missing",0)>0 or
         models.get("files_unknown",0)>0,
         "REAL_MODEL_SHA_LOADER_INFERENCE_CENSUS"),
    )
    out=[]
    for gap,canonical_id,priority,needed,proof in targets:
        row=idx.get(canonical_id)
        if row is None:
            # Never generate a replacement Code64 in a new namespace.
            raise GuardError("HOLD_GAP_CANON_ID_"+canonical_id)
        out.append({
            "gap":gap,"source_id":canonical_id,"code64":row.get("code64"),
            "priority":priority,
            "state":"NEEDS_NATIVE_HANDLER_AND_PROOF" if needed else
                    "SOURCE_RECONCILED_PROOF_STILL_REQUIRED",
            "next_required_proof":proof,"existing_queue_only":True,
            "original_TaskID_created":False,"code_auto_applied":False,
            "routing_owner":"C05" if gap.startswith("C05") else "C08"
        })
    out.sort(key=lambda t:(t["priority"],t["gap"]))
    return {"schema":"nox.onemind.gaps.v15",
            "catalogue_total":len(rows),"candidates":out,
            "ready_taskid_count":"UNKNOWN_NATIVE_OWNER_ONLY",
            "runtime_change_applied":False,
            "one_existing_queue_only":True}

def native_run():
    verify_source()
    stage_dir()
    if LOCK.is_symlink():raise GuardError("HOLD_LOCK_SYMLINK")
    with LOCK.open("a+") as lk:
        try:fcntl.flock(lk,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise GuardError("HOLD_CONCURRENT_NATIVE_V15")
        pre=root_snapshot()
        v14=trusted_module("deploy/nox_onemind_v14_unified_megaprint.py",
                           "nox_v15_approved_v14")
        cmap,ops=v14.registry()
        graph,links=v14.graph_bytes(cmap,ops)
        types=schema_bytes(cmap)
        if len(cmap)!=32 or len(links)!=45 or len(ops)!=38:
            raise GuardError("HOLD_SUPERCODE_REGISTRY")
        registry=json.loads(raw_regular(CHECKOUT/"deploy/nox_supercode_v12_contract.json",2500000))
        audit={"schema":SCHEMA,"started_at":utc(),"status":"SOURCE_AND_STAGE_ONLY",
               "source_sha256":sha(raw_regular(Path(__file__),100000)),
               "graph_sha256":sha(graph),"types_sha256":sha(types),
               "clusters":32,"canonical_opcodes":38,"links":45,
               "IR":12,"C05_phases":7,"wave_max":12,
               "photo_pipeline":"PIXEL_CURVE_MASK_NONDESTRUCTIVE_V1",
               "selftest":selftest(),"before":pre,"capabilities":capabilities(),
               "models":native_model_census(),"services":native_service_census(),
               "passport_gap_reconciliation":None,
               "actual_15_tasks_accepted":False,"full_autonomy_attested":False,
               "native_actions":[]}
        audit["passport_gap_reconciliation"]=passport_selfcompletion_gaps(
            registry,audit["services"],audit["models"],pre["owner"])
        if pre["stop_active"]:
            audit["status"]="HOLD_STOP_UNCHANGED"
            durable_json(OUT,audit);return audit
        if pre["disk_free_bytes"]<5*2**30:
            audit["status"]="HOLD_DISK_RESOURCE_FLOOR"
            durable_json(OUT,audit);return audit
        audit["schema_stage"]=no_replace(IRSCHEMA,types)
        audit["graph_stage"]=no_replace(GRAPH,graph)
        if INTENT.exists() or INTENT.is_symlink():
            audit["status"]="HOLD_PRIOR_V15_ATTEMPT_NO_REPLAY"
        elif prior_effects_unknown():
            audit["status"]="HOLD_LEGACY_EFFECT_NEEDS_RECONCILIATION"
        else:
            # Physical workers may be brought up by the existing guarded
            # installer even if OwnerPort is unbound or chat is active.
            # They cannot claim/execute tasks without the trusted owner
            # snapshot, lease, STOP epoch and foreground priority gates.
            audit["owner_task_admission"]=(
                "INCUMBENT_OWNER_PORT_GATED" if pre["owner"]["owner_attested"]
                else "HOLD_NATIVE_OWNER_UNBOUND_NO_TASK_CLAIMS")
            durable_json(INTENT,{"schema":SCHEMA,"state":"POSSIBLE_EFFECT",
                                "boot_id":pre["boot_id"],"created_at":utc(),
                                "graph_sha256":sha(graph)})
            # Only incumbent, SHA-pinned native first-party bootstrap and AUTO15.
            for name,args,secs in (
                ("nox_k1_native_boot_v12.py",["--once"],250),
                ("nox_v136_auto15_native_24x7.py",["--install"],370),
            ):
                if stop_markers():
                    audit["native_actions"].append({"stage":name,"status":"HOLD_STOP"})
                    break
                record=run_native(name,args,secs)
                audit["native_actions"].append({"stage":name,**record})
                if record["rc"]!=0:break
            audit["status"]="NATIVE_ATTEMPTED_READBACK_REQUIRED"
        check=run_native("nox_v137_global_readback.py",["--once"],150)
        audit["global_readback_rc"]=check["rc"]
        receipt=native_receipt(REPORTS/"NOX_V137_K1_GLOBAL_READBACK.json",
                               check["started"])
        # Read-only V136 sampling is permitted even if a prior attempt is held.
        observed=next((x.get("started") for x in audit["native_actions"]
                       if x.get("stage")=="nox_v136_auto15_native_24x7.py"),None)
        if observed is None:
            v136_audit=run_native("nox_v136_auto15_native_24x7.py",[],90)
            audit["v136_observation_rc"]=v136_audit["rc"]
            observed=v136_audit["started"]
        v136=native_receipt(REPORTS/"NOX_V136_AUTO15_NATIVE_24X7.json",observed)
        audit["fleet_15_physical_verified"]=(check["rc"]==0 and
            receipt is not None and
            receipt.get("status")=="FLEET_15_PHYSICAL_OBSERVED_NOT_PRODUCTION_ACCEPTED" and
            v136 is not None and
            v136.get("sample2",{}).get("physical_15_verified") is True and
            v136.get("exact_supervisor_configs",{}).get("exact") is True)
        audit["owner_after"]=root_snapshot()["owner"]
        audit["completed_at"]=utc()
        # The source release never implies accepted TaskIDs or sworn/photo output.
        if audit["fleet_15_physical_verified"]:
            audit["status"]="FLEET_15_PHYSICAL_ONLY_NOT_ACCEPTED"
        elif audit["status"]=="NATIVE_ATTEMPTED_READBACK_REQUIRED":
            audit["status"]="HOLD_PARTIAL_OR_UNKNOWN_NATIVE_EFFECTS"
        # Preserve causal HOLD reason when attempting only readback.
        durable_json(OUT,audit)
        return audit
def main(argv=None):
    ap=argparse.ArgumentParser()
    ap.add_argument("mode",choices=("selftest","audit","run"))
    args=ap.parse_args(argv)
    if args.mode=="selftest":
        print(json.dumps(selftest(),sort_keys=True));return 0
    if args.mode=="audit":
        data={"schema":SCHEMA,"status":"AUDIT_READ_ONLY_NOT_ATTESTED",
              "observed":root_snapshot(),"capabilities":capabilities(),
              "models":native_model_census(),"services":native_service_census()}
        try:
            reg=json.loads(raw_regular(CHECKOUT/"deploy/nox_supercode_v12_contract.json",2500000))
            data["passport_gap_reconciliation"]=passport_selfcompletion_gaps(
                reg,data["services"],data["models"],data["observed"]["owner"])
        except (OSError,ValueError,TypeError,KeyError,GuardError):
            data["passport_gap_reconciliation"]={"status":"HOLD_CANON_UNVERIFIED"}
        print(json.dumps(data,sort_keys=True));return 0
    try:
        obj=native_run()
        print(json.dumps({"schema":SCHEMA,"status":obj["status"],
                          "fleet_15_physical_verified":obj.get("fleet_15_physical_verified",False),
                          "report":str(OUT),"accepted_15_tasks":False},sort_keys=True))
        return 0 if obj.get("fleet_15_physical_verified") is True else 75
    except (GuardError,OSError,TypeError,ValueError,KeyError) as exc:
        print(json.dumps({"schema":SCHEMA,"status":"HOLD_SAFE",
                          "reason":str(exc)[:120] if type(exc) is GuardError
                          else type(exc).__name__},sort_keys=True))
        return 75
if __name__=="__main__":
    raise SystemExit(main())
