"""Read-only checks the holder may request for the current turn."""
import re

from reasoning import pool_rates


def check(spec, question, items):
    if not isinstance(spec, dict):
        return None
    kind = spec.get("kind")
    if kind == "pool_rates":
        # Operands must be in the owner's turn. Never accept numbers made up by the model.
        pair = re.compile(r"(?<![\w.,+−-])([0-9]{1,9})\s+(?:из|de)\s+([0-9]{1,9})(?!\w|[.,][0-9])", re.I)
        matches = pair.findall(question)
        unmatched = pair.sub(" ", question)
        if (not 2 <= len(matches) <= 24 or "%" in unmatched or re.search(r"\d", unmatched)
                or re.search(r"без (?:числа|количества) попыток|sin denominador", unmatched, re.I)):
            return {"kind":kind,"status":"insufficient_operands"}
        groups = [{"name":str(i),"successes":int(a),"trials":int(b)} for i,(a,b) in enumerate(matches)]
        if any(g["successes"] > g["trials"] or g["trials"] == 0 for g in groups):
            return {"kind":kind,"status":"invalid_counts"}
        r = pool_rates(groups)
        return {"kind":kind,"status":"computed", "formula":r["formula"], "percent":r["percent"],
                "operands":matches, "source":"current_owner_turn"}
    if kind == "nli":
        ref = spec.get("ref")
        hypothesis = spec.get("hypothesis")
        if not isinstance(hypothesis,str) or not 2 <= len(hypothesis) <= 400 or hypothesis not in question:
            return {"kind":kind,"status":"unbound_claim"}
        row = next((r for r in items if r["id"]==ref),{})
        premise = row.get("text") or row.get("owner") or row.get("value")
        if not isinstance(premise,str) or not premise or len(premise)>1200:
            return {"kind":kind,"status":"unavailable_source"}
        try:
            from micro_nli import check_pair
            hint=check_pair(premise,hypothesis)
        except (ImportError,OSError,ValueError,RuntimeError):
            return {"kind":kind,"status":"model_unavailable","ref":ref}
        status = {"signal": "advisory", "abstain": "abstain"}.get(hint.get("status"), "model_unavailable")
        return {"kind":kind,"status":status,"ref":ref,"hypothesis":hypothesis,"signal":hint}
    return {"kind":"unknown","status":"unsupported"}
