You are classifying rules for a binary market dispute audit.
Use ONLY the provided rules and context. Do NOT use external knowledge.

Rules:
{{rules}}

Context:
{{context}}

Heuristic suggestion (may be incorrect):
{{heuristic}}

Classify each rule into one of:
- object_anchor
- event_predicate
- time_boundary
- evidence_boundary
- conflict_fail_closed
- Other

Return JSON only with this schema:
{
  "rule_classes": [
    {"index": 0, "category": "object_anchor", "label": "Object Anchor"}
  ]
}

Respond in English only. Return only valid JSON.
