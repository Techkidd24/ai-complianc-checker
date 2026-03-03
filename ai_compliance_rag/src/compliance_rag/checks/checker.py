"""
Compliance checking logic for plans against rules and regulations.

Responsible for orchestrating the compliance check process, embedding queries, and formatting results.
Reads in-memory plan/regulation indexes and rules; outputs result dicts (not files).
"""

import json
from typing import Any
from openai import OpenAI
from compliance_rag.core.config import settings
from compliance_rag.retrieval.embeddings import embed_texts
from compliance_rag.storage.store import search

def _client() -> OpenAI:
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY not set")
    return OpenAI(api_key=settings.openai_api_key)

def _embed_query(q: str) -> list[float]:
    return embed_texts([q])[0]

import hashlib

def _rule_version_key(rule):
    # Use effective_date if present, else hash of rule_id + requirement + citation_quote (if present)
    if rule.get("effective_date"):
        return str(rule["effective_date"])
    base = (rule.get("rule_id", "") or "") + "|" + (rule.get("requirement", "") or "")
    citation = rule.get("citation_quote", "")
    key = base + "|" + (citation or "")
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:12]

def check_plan_against_rules(
    *,
    plan_index: dict,
    reg_index: dict,
    rules: list[dict],
    top_k_plan: int = 5,
    top_k_reg: int = 3,
    run_id: str = None,
) -> dict:
    """
    API-ready: Run compliance checks for a plan against rules and regulation.
    Args:
        plan_index: dict, in-memory plan index (not a file path)
        reg_index: dict, in-memory regulation index
        rules: list of rule dicts
        top_k_plan: int, number of plan chunks to retrieve per rule
        top_k_reg: int, number of regulation chunks to retrieve per rule
        run_id: optional string, unique run identifier
    Returns:
        dict: {
            "run_id": ...,
            "timestamp": ...,
            "summary": {Pass, Fail, NeedsReview, total},
            "results": [ per-rule result dicts ]
        }
    """
    import uuid
    import time
    results = []
    if run_id is None:
        run_id = str(uuid.uuid4())
    run_timestamp = time.time()

    for rule in rules:
        rule_id = rule.get("rule_id", "UNKNOWN")
        requirement = rule.get("requirement", "")
        severity = rule.get("severity", "Med")
        effective_date = rule.get("effective_date", None)
        rule_version_key = _rule_version_key(rule)

        q_emb = _embed_query(requirement)

        plan_hits = search(plan_index, query_embedding=q_emb, top_k=top_k_plan)
        reg_hits = search(reg_index, query_embedding=q_emb, top_k=top_k_reg)

        plan_context = "\n\n".join(
            [
                f"[PLAN C{i}] source_name={c.get('source_name')} page={c.get('page')} section={c.get('section')} chunk_id={c.get('chunk_id')} chunk_index={c.get('chunk_index')}\n{c['text']}"
                for i, c in enumerate(plan_hits, start=1)
            ]
        )
        reg_context = "\n\n".join(
            [
                f"[REG R{i}] source_name={c.get('source_name')} page={c.get('page')} section={c.get('section')} chunk_id={c.get('chunk_id')} chunk_index={c.get('chunk_index')}\n{c['text']}"
                for i, c in enumerate(reg_hits, start=1)
            ]
        )

        # Grounded decision: only with provided evidence. If insufficient => NeedsReview.
        prompt = f"""
You are a compliance checker.
You MUST use only the evidence blocks below. Do not use outside knowledge.
If evidence is missing/ambiguous, output NeedsReview.

Return JSON object with:
- status: "Pass" | "Fail" | "NeedsReview"
- explanation: 1-3 sentences, cite evidence tags like [PLAN C1], [REG R1]
- evidence_pointer: {{"plan": [{{source_name, page, section, chunk_id, chunk_index}}...], "regulation": [{{source_name, page, section, chunk_id, chunk_index}}...] }}

RULE:
- rule_id: {rule_id}
- requirement: {requirement}
- severity: {severity}
- effective_date: {effective_date}

REGULATION EVIDENCE:
{reg_context}

PLAN EVIDENCE:
{plan_context}
""".strip()

        resp = _client().responses.create(
            model=settings.chat_model,
            input=prompt,
            text={"format": {"type": "json_object"}},
        )
        obj = json.loads(resp.output_text)

        ev = {
            "plan": [
                {
                    "source_name": c.get("source_name"),
                    "page": c.get("page"),
                    "section": c.get("section"),
                    "chunk_id": c.get("chunk_id"),
                    "chunk_index": c.get("chunk_index"),
                }
                for c in plan_hits[:2]
            ],
            "regulation": [
                {
                    "source_name": c.get("source_name"),
                    "page": c.get("page"),
                    "section": c.get("section"),
                    "chunk_id": c.get("chunk_id"),
                    "chunk_index": c.get("chunk_index"),
                }
                for c in reg_hits[:2]
            ],
        }

        results.append({
            "rule_id": rule_id,
            "rule_version_key": rule_version_key,
            "status": obj.get("status", "NeedsReview"),
            "explanation": obj.get("explanation", "No explanation provided"),
            "severity": severity,
            "effective_date": effective_date,
            "evidence_pointer": ev,
        })

    summary = {
        "Pass": sum(1 for r in results if r["status"] == "Pass"),
        "Fail": sum(1 for r in results if r["status"] == "Fail"),
        "NeedsReview": sum(1 for r in results if r["status"] == "NeedsReview"),
        "total": len(results),
    }
    return {
        "run_id": run_id,
        "timestamp": run_timestamp,
        "summary": summary,
        "results": results
    }
