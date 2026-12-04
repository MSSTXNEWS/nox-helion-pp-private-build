"""Contracts for browser smoke receipts and owner control. No browser drivers."""
from dataclasses import dataclass
import re

_ENGINES = ("chromium", "firefox", "webkit")
_HEX = re.compile(r"[0-9a-f]{64}\Z")


def c16_verdict(by_engine):
    """Gate validated measurements from a pinned, independently run smoke suite."""
    reasons = {}
    seen = set()
    for engine in _ENGINES:
        observed = by_engine.get(engine)
        if not isinstance(observed, dict):
            reasons[engine] = ("NOT_RUN",)
            continue
        failures = []
        if observed.get("turns_verified") != 2 or type(observed.get("turns_verified")) is not int:
            failures.append("NEED_TWO_REAL_TURNS")
        if type(observed.get("ndjson_deltas")) is not int or observed["ndjson_deltas"] < 2:
            failures.append("NDJSON_NOT_PROVEN")
        if type(observed.get("history_count")) is not int or observed["history_count"] < 150:
            failures.append("HISTORY_NOT_PROVEN")
        if observed.get("image_loaded") is not True:
            failures.append("IMAGE_NOT_PROVEN")
        if observed.get("page_errors") != []:
            failures.append("PAGE_ERRORS_OR_UNKNOWN")
        checksum = observed.get("evidence_sha256")
        if not isinstance(checksum, str) or not _HEX.fullmatch(checksum):
            failures.append("MISSING_EVIDENCE_REF")
        elif checksum in seen:
            failures.append("EVIDENCE_REUSED_ACROSS_BROWSERS")
        else:
            seen.add(checksum)
        if failures:
            reasons[engine] = tuple(failures)
    return ("FAIL" if reasons else "PASS"), reasons


@dataclass(frozen=True)
class ScreenControl:
    """One owner lease at a time; trusted adapter authenticates actor and token."""

    epoch: int = 0
    holder: str = "agent"
    owner_until: int | None = None

    def takeover(self, *, by_owner, now, duration=300):
        if by_owner is not True or type(now) is not int or type(duration) is not int:
            raise PermissionError("verified owner and integer clock required")
        if not 1 <= duration <= 600:
            raise ValueError("invalid lease")
        return ScreenControl(self.epoch+1, "owner", now+duration)

    def holder_at(self, now):
        if type(now) is not int:
            raise ValueError("invalid clock")
        if self.holder == "owner" and (self.owner_until is None or now >= self.owner_until):
            return "hold"  # Never silently resume agent actions.
        return self.holder

    def resume(self, *, by_owner):
        if by_owner is not True:
            raise PermissionError("verified owner required")
        return ScreenControl(self.epoch+1)

    def permits_input(self, *, actor, epoch, now):
        return actor in {"agent", "owner"} and type(epoch) is int and epoch == self.epoch and actor == self.holder_at(now)
