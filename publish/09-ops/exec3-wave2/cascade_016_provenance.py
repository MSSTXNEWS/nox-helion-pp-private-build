"""SRV-CASCADE-016 intake for typed, independent claim evidence (staging only).

Existing deploy/razum/provenance.py groups derivative candidate answers; this
module instead associates the final holder's structured claims with results
from independently run fast checks. Only trusted application code may supply
CheckResult. Model output must never be converted into CheckResult.
"""
from dataclasses import dataclass
from datetime import date
from fractions import Fraction
import hashlib
import json
import operator
import re

KINDS = {"arithmetic": "calculator", "patch": "apply_and_test",
         "ocr_number": "frame_number_check", "retrieval": "source_freshness"}
IDENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")
VALUE = re.compile(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?\Z")
OPERATIONS = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv}


def ident(v):
    return isinstance(v, str) and IDENT.fullmatch(v) is not None


def sha(v):
    return isinstance(v, str) and SHA.fullmatch(v) is not None


@dataclass(frozen=True)
class Claim:
    claim_id: str
    kind: str
    author: str
    subject_sha256: str
    statement: str

    def digest(self):
        if (not ident(self.claim_id) or not isinstance(self.kind, str)
                or self.kind not in KINDS or not ident(self.author)
                or not sha(self.subject_sha256) or not isinstance(self.statement, str)
                or not self.statement.strip() or len(self.statement) > 1024):
            raise ValueError("invalid claim")
        raw = json.dumps([self.claim_id, self.kind, self.author,
                          self.subject_sha256, self.statement], ensure_ascii=True,
                         separators=(",", ":")).encode("ascii")
        return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class Source:
    source_id: str
    captured_on: date


@dataclass(frozen=True)
class CheckResult:
    checker_kind: str
    producer: str
    claim_sha256: str
    subject_sha256: str
    source_id: str
    verdict: str  # supported / contradicted only; unknown is not proof
    prerequisites_met: bool  # only set after every check of the named checker


def arithmetic_subject(left, operation, right):
    if (not isinstance(operation, str) or operation not in OPERATIONS
            or not all(isinstance(v, str) and VALUE.fullmatch(v) for v in (left, right))):
        raise ValueError("invalid arithmetic inputs")
    return hashlib.sha256(json.dumps([left, operation, right],
                                     separators=(",", ":")).encode("ascii")).hexdigest()


def check_arithmetic(claim, left, operation, right, *, source_id):
    """For arithmetic claims statement is the claimed decimal number itself."""
    subject = arithmetic_subject(left, operation, right)
    claim_sha = claim.digest()
    if (claim.kind != "arithmetic" or subject != claim.subject_sha256
            or not VALUE.fullmatch(claim.statement) or not ident(source_id)):
        raise ValueError("calculation must match the exact structured claim")
    try:
        actual = OPERATIONS[operation](Fraction(left), Fraction(right))
    except ZeroDivisionError:
        return None
    status = "supported" if actual == Fraction(claim.statement) else "contradicted"
    return CheckResult("calculator", "stdlib.fraction", claim_sha, subject,
                       source_id, status, True)


def project(claim, checks, *, sources, enabled=False, today=None):
    """A compact sidecar, not prose changes nor an instruction to dispatch checks.

    sources: trusted resolver snapshot (source ID to Source), never model text.
    No lookup, URL fetch, database write, verifier call or model execution here.
    """
    digest = claim.digest()
    if enabled is not True:
        return {"id": claim.claim_id, "status": "disabled"}
    today = date.today() if today is None else today
    matches, seen = [], set()
    for i, check in enumerate(checks):
        if i >= 32:
            raise ValueError("too many candidate checks")
        if (not isinstance(check, CheckResult) or check.checker_kind != KINDS[claim.kind]
                or not ident(check.producer) or check.producer == claim.author
                or check.claim_sha256 != digest or check.subject_sha256 != claim.subject_sha256
                or check.prerequisites_met is not True or not ident(check.source_id)
                or check.verdict not in ("supported", "contradicted")):
            continue
        source = sources.get(check.source_id)
        if (not isinstance(source, Source) or source.source_id != check.source_id
                or type(source.captured_on) is not date or source.captured_on > today):
            continue
        key = (check.verdict, check.source_id)
        if key not in seen:
            seen.add(key)
            matches.append({"id": source.source_id, "date": source.captured_on.isoformat(),
                            "checker": check.checker_kind, "verdict": check.verdict})
    supported = any(r["verdict"] == "supported" for r in matches)
    contradicted = any(r["verdict"] == "contradicted" for r in matches)
    status = ("disputed" if supported else "contradicted") if contradicted else (
        "verified" if supported else "unverified")
    return {"id": claim.claim_id, "status": status, "evidence": matches,
            **({"label": "из общих знаний; не проверено"} if not matches else {})}
