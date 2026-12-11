"""Evaluate a project's explicit release gates before rendering reports."""


from datetime import datetime, timezone


def evaluate_release(policy, results, blocking_defects=(), approved_waivers=None, *, now=None):
    """Use latest case results and the project's already-approved waiver records."""
    if not policy or not policy.get("version"):
        return {"verdict": "待决策", "blockers": [], "waivers": []}

    by_id = {}
    for row in results:
        case_id = row["case_id"]
        if case_id in by_id:
            raise ValueError(f"Multiple current results for {case_id}")
        by_id[case_id] = row

    outstanding = {}
    for case_id in policy["required_case_ids"]:
        result = by_id.get(case_id, {})
        status = result.get("status", "NOT_RUN")
        if status != "PASS" or not result.get("evidence_ref"):
            outstanding[f"case:{case_id}"] = status if status != "PASS" else "MISSING_EVIDENCE"
    for defect_id in blocking_defects:
        outstanding[f"defect:{defect_id}"] = "OPEN"

    approved_waivers = approved_waivers or {}
    now = now or datetime.now(timezone.utc)
    blockers = []
    waivers = []
    for item, reason in outstanding.items():
        waiver = approved_waivers.get(item, {})
        try:
            expires = datetime.fromisoformat(waiver.get("expires_at", "").replace("Z", "+00:00"))
        except (AttributeError, ValueError):
            expires = None
        if (waiver.get("reason") and waiver.get("approved_by")
                and expires and expires.tzinfo is not None and expires > now):
            waivers.append({**waiver, "item": item})
        else:
            blockers.append({"item": item, "reason": reason})

    verdict = "No-Go" if blockers else "Conditional Go" if waivers else "Go"
    return {"verdict": verdict, "policy_version": policy["version"],
            "blockers": blockers, "waivers": waivers}
