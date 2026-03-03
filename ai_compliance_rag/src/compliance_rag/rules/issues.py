import uuid
from datetime import datetime
from typing import List, Dict, Tuple, Any

# API-ready: All functions operate on in-memory lists of issues and return updated lists/objects.
# No file I/O or audit logging in this module.

def create_issue_from_result(
    issues: List[Dict[str, Any]],
    run_id,
    plan_ref,
    rule_result,
    *,
    severity,
    owner,
    status="Open"
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    Add a new issue to the issues list from a rule result.
    Returns (updated_issues, new_issue).
    """
    issue_id = str(uuid.uuid4())
    now = datetime.utcnow().isoformat() + "Z"
    issue = {
        "issue_id": issue_id,
        "run_id": run_id,
        "plan_ref": plan_ref,
        "rule_id": rule_result.get("rule_id"),
        "rule_version_key": rule_result.get("rule_version_key"),
        "status": status,
        "severity": severity,
        "owner": owner,
        "created_at": now,
        "updated_at": now,
        "evidence_pointer": rule_result.get("evidence_pointer"),
        "explanation": rule_result.get("explanation"),
    }
    issues = issues + [issue]
    return issues, issue

def update_issue_status(
    issues: List[Dict[str, Any]],
    issue_id,
    new_status,
    updater
) -> Tuple[List[Dict[str, Any]], bool]:
    """
    Update the status of an issue in the issues list.
    Returns (updated_issues, updated: bool).
    """
    now = datetime.utcnow().isoformat() + "Z"
    updated = False
    new_issues = []
    for issue in issues:
        if issue["issue_id"] == issue_id:
            issue = dict(issue)
            issue["status"] = new_status
            issue["updated_at"] = now
            updated = True
        new_issues.append(issue)
    return new_issues, updated

def push_ticket_mock(
    issues: list,
    issue_id,
    destination="mock"
) -> dict:
    """
    Return a mock ticket payload for the given issue.
    """
    issue = next((i for i in issues if i["issue_id"] == issue_id), None)
    if not issue:
        return None
    payload = {
        "external_ticket_id": str(uuid.uuid4()),
        "issue_id": issue_id,
        "destination": destination,
        "summary": issue.get("explanation"),
        "severity": issue.get("severity"),
        "status": issue.get("status"),
        "owner": issue.get("owner"),
        "created_at": issue.get("created_at"),
        "evidence_pointer": issue.get("evidence_pointer"),
    }
    return payload
