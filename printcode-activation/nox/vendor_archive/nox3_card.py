"""Wave 3 isolated card admission. No execution, paths or open-ended handlers."""
import re

FIELDS = frozenset(("task_id", "revision", "handler", "criteria_sha256"))
ALLOWED_HANDLERS = frozenset(("sha256_bytes",))
_TASK_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
_SHA256 = re.compile(r"[a-f0-9]{64}\Z")


def _match(pattern, value):
    return type(value) is str and pattern.fullmatch(value) is not None


def validate_card(card) -> dict:
    """Return a fresh exact four-field card, or raise ValueError (HOLD).

    This check validates shape and the isolated allowlist only; it does not
    verify authority, source-revision provenance or successful execution.
    """
    if type(card) is not dict or card.keys() != FIELDS:
        raise ValueError("HOLD_CARD_FIELD_SET")
    if not _match(_TASK_ID, card["task_id"]):
        raise ValueError("HOLD_TASK_ID_SLUG")
    if not _match(_SHA256, card["revision"]):
        raise ValueError("HOLD_REVISION_SHA256")
    if not _match(_SHA256, card["criteria_sha256"]):
        raise ValueError("HOLD_CRITERIA_SHA256")
    handler = card["handler"]
    if type(handler) is not str or handler not in ALLOWED_HANDLERS:
        raise ValueError("DONT_EXECUTE_HANDLER_NOT_ALLOWLISTED")
    return {"task_id": card["task_id"], "revision": card["revision"],
            "handler": handler, "criteria_sha256": card["criteria_sha256"]}
