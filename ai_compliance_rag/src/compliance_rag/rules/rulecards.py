import json
from typing import Any
from openai import OpenAI
from .config import settings

def _client() -> OpenAI:
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY not set")
    return OpenAI(api_key=settings.openai_api_key)

"""
Rule Card schema (MVP, grounded):
{
  "rule_id": "IND-PED-001",
  "requirement": "PED waiting period must be <= 36 months.",
  "severity": "High",
  "effective_date": "2024-05-01",
  "applicability": { ... optional ... },
  "citation": {
    "source_name": "regulation.pdf",
    "page": 12,
    "quote": "verbatim text from the regulation"
  },
  "check": {
    "type": "llm_grounded"
  }
}

Key safety: citation.quote MUST be copied from retrieved regulation chunks.
"""

def propose_rulecards_from_regulation(
    *,
    reg_index: dict,
    max_rules: int = 20,
    jurisdiction_hint: str = "",
) -> list[dict]:
    """
    API-ready: Propose rulecards from a regulation index.
    Args:
        reg_index: dict, in-memory regulation index (not a file path)
        max_rules: int, maximum number of chunks/rulecards to generate
        jurisdiction_hint: str, optional jurisdiction context
    Returns:
        list of rulecard dicts
    """
    chunks = reg_index["chunks"][:max_rules]
    out = []

    for chunk in chunks:
        context = f"[P{chunk['page']}|{chunk['chunk_id']}] {chunk['text']}"
        prompt = f"""
You are helping a legal/compliance user create Rule Cards from a regulation.

CRITICAL RULES:
1) You MUST NOT invent requirements.
2) Every rule card MUST include a citation.quote that is copied verbatim from the provided context.
3) If you cannot find a verbatim quote, do not create the rule.
4) Output a JSON array of rule card objects, each matching this schema exactly:
{{
  "rule_id": "IND-XXX-001",
  "requirement": "Describe the regulatory requirement.",
  "severity": "High",
  "effective_date": "2024-05-01",
  "applicability": {{ ... optional ... }},
  "citation": {{
    "source_name": "regulation.pdf",
    "page": {chunk['page']},
    "quote": "verbatim text from the regulation"
  }},
  "check": {{
    "type": "llm_grounded"
  }}
}}
Do not include any fields not shown above. Do not wrap the array in an object. Only output the array.

IMPORTANT: Carefully analyze the provided context. For EVERY unique regulatory requirement that can be checked for compliance in this chunk, create a separate rule card. There may be multiple requirements in the chunk—output a rule card for each. Do not skip any requirement that can be checked.

Jurisdiction hint: {jurisdiction_hint}

Context (regulation excerpt):
{context}
""".strip()

        resp = _client().responses.create(
            model=settings.chat_model,
            input=prompt,
            text={"format": {"type": "json_object"}},
        )
        data = json.loads(resp.output_text)
        print("RAW OPENAI RESPONSE:", data)

        # Ensure data is a list of rule cards
        if isinstance(data, dict):
            data = [data]

        # Lightweight validation
        for r in data:
            if not isinstance(r, dict):
                continue
            if "rule_id" not in r or "requirement" not in r or "citation" not in r or "check" not in r:
                continue
            cit = r.get("citation") or {}
            if not cit.get("quote") or not cit.get("page"):
                continue
            if r["check"].get("type") not in ("llm_grounded",):
                r["check"] = {"type": "llm_grounded"}
            out.append(r)

    return out
