import json
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from app.models.domain import Document, RuleCard, ComplianceRun, ComplianceResult, ComplianceIssue
from app.services.vector_store import search_similar_chunks, search_all_regulations
from compliance_rag.checks.checker import _embed_query, _rule_version_key, _client
from compliance_rag.core.config import settings

def run_compliance_check(db: Session, plan_document_id: str, owner: str = "System"):
    """
    Runs compliance checks for a specific plan against all active rules in the DB.
    """
    # 1. Fetch Plan Document
    plan_doc = db.query(Document).filter(Document.id == plan_document_id).first()
    if not plan_doc:
        raise ValueError("Plan document not found")

    # 2. Fetch all Rule Cards
    rules = db.query(RuleCard).all()
    if not rules:
        raise ValueError("No rules found to run compliance check against.")

    # 3. Create a Compliance Run
    run = ComplianceRun(
        plan_document_id=plan_doc.id,
        total_rules=len(rules)
    )
    db.add(run)
    db.commit()

    pass_count = 0
    fail_count = 0
    needs_review_count = 0

    # 4. Check each rule
    for rule in rules:
        q_emb = _embed_query(rule.requirement)

        # Search for Plan chunks
        plan_hits = search_similar_chunks(db, plan_doc.id, q_emb, top_k=5)
        
        # Search for Regulation chunks globally (since rule cards are derived from regulations)
        reg_hits = search_all_regulations(db, q_emb, top_k=3)

        plan_context = "\n\n".join(
            [
                f"[PLAN C{i}] source_name={plan_doc.source_name} page={c.page} section={c.section} chunk_id={c.id}\n{c.text}"
                for i, c in enumerate(plan_hits, start=1)
            ]
        )
        # Using string matching for regulation filename from rule card as an approximation
        reg_context = "\n\n".join(
            [
                f"[REG R{i}] source_name={rule.document.source_name if rule.document else 'Unknown'} page={c.page} section={c.section} chunk_id={c.id}\n{c.text}"
                for i, c in enumerate(reg_hits, start=1)
            ]
        )

        prompt = f"""
You are a compliance checker.
You MUST use only the evidence blocks below. Do not use outside knowledge.
If evidence is missing/ambiguous, output NeedsReview.

Return JSON object with:
- status: "Pass" | "Fail" | "NeedsReview"
- explanation: 1-3 sentences, cite evidence tags like [PLAN C1], [REG R1]
- evidence_pointer: {{"plan": [{{page, section, chunk_id}}...], "regulation": [{{page, section, chunk_id}}...] }}

RULE:
- rule_id: {rule.rule_id}
- requirement: {rule.requirement}
- severity: {rule.severity}
- effective_date: {rule.effective_date}

REGULATION EVIDENCE:
{reg_context}

PLAN EVIDENCE:
{plan_context}
""".strip()

        try:
            resp = _client().responses.create(
                model=settings.chat_model,
                input=prompt,
                text={"format": {"type": "json_object"}},
            )
            obj = json.loads(resp.output_text)
        except Exception as e:
            # Fallback if LLM call fails
            obj = {
                "status": "NeedsReview",
                "explanation": f"LLM Error: {str(e)}",
                "evidence_pointer": {}
            }

        status = obj.get("status", "NeedsReview")
        
        # Update metrics
        if status == "Pass":
            pass_count = pass_count + 1
        elif status == "Fail":
            fail_count = fail_count + 1
        else:
            needs_review_count = needs_review_count + 1

        # Create Result
        result = ComplianceResult(
            run_id=run.id,
            rule_id=rule.id,
            status=status,
            explanation=obj.get("explanation", "No explanation provided"),
            evidence_pointer=obj.get("evidence_pointer", {})
        )
        db.add(result)
        
        # Create Issue if not Pass
        if status in ["Fail", "NeedsReview"]:
            issue = ComplianceIssue(
                run_id=run.id,
                rule_id=rule.id,
                status="Open",
                severity=rule.severity,
                explanation=obj.get("explanation", "Need review or failed compliance check"),
                evidence_pointer=obj.get("evidence_pointer", {}),
                owner=owner
            )
            db.add(issue)

    # Finalize Run
    run.pass_count = pass_count
    run.fail_count = fail_count
    run.needs_review_count = needs_review_count
    db.commit()

    return {
        "run_id": str(run.id),
        "summary": {
            "Pass": pass_count,
            "Fail": fail_count,
            "NeedsReview": needs_review_count,
            "total": run.total_rules
        }
    }
