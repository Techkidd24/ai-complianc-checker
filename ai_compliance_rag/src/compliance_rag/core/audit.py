"""
Audit logging utility.

Responsible for appending structured audit events to the audit log file.
Writes to data/audit/audit_log.jsonl.
"""

import os
import json
from datetime import datetime
from pathlib import Path

AUDIT_LOG_PATH = os.path.join("data", "audit", "audit_log.jsonl")

def ensure_audit_dir():
    Path(os.path.dirname(AUDIT_LOG_PATH)).mkdir(parents=True, exist_ok=True)

def log_event(
    event_type,
    *,
    actor,
    tenant,
    objects,
    metadata=None,
    timestamp=None
):
    """
    Append an audit event to the audit log.
    actor: dict with at least {identity, role}
    tenant: str
    objects: dict (e.g., plan_id, rule_id, issue_id, etc.)
    metadata: dict (e.g., rule_ids, version_keys, results_summary, etc.)
    """
    ensure_audit_dir()
    event = {
        "event_type": event_type,
        "actor": actor,
        "tenant": tenant,
        "objects": objects,
        "metadata": metadata or {},
        "timestamp": timestamp or datetime.utcnow().isoformat() + "Z"
    }
    with open(AUDIT_LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")
    return event
