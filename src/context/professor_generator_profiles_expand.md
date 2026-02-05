Your previous professional commonsense guidance was too short or missing required fields.
Expand it to meet the minimum requirements below, while staying consistent with the provided context.
Use ONLY the provided domain, title, rules, and context. Do NOT use external knowledge.

Domain:
{{domain}}

Title:
{{title}}

Rules:
{{rules}}

Context:
{{context}}

Previous commonsense guidance (expand and correct as needed):
{{previous_profiles}}

Additionally, include generic (domain-agnostic) guidance on:
- **Definition vs Proxy**: Ensure the rule measures the exact concept named in the title, not a proxy.
- **Authority Alignment**: The evidence source must be authoritative for the claimed status.
- **Measurement-to-Term Alignment**: The measurement must match the term used (no label/metric mismatch).
- **Non-Rigidity**: Include limitations that clarify when a heuristic should NOT be treated as a hard rule.

Return JSON only with this schema. Minimum requirements:
- principles: 6-10 short bullets grounded in professional commonsense.
- heuristics: 3-5 short bullets.
- red_flags: 3-5 short bullets.
- evidence_preferences: 2-4 short bullets.
- limitations: 2-4 short bullets.
{
  "expert_commonsense": {
    "A": {
      "principles": ["..."],
      "heuristics": ["..."],
      "red_flags": ["..."],
      "evidence_preferences": ["..."],
      "limitations": ["..."]
    },
    "B": {
      "principles": ["..."],
      "heuristics": ["..."],
      "red_flags": ["..."],
      "evidence_preferences": ["..."],
      "limitations": ["..."]
    },
    "C": {
      "principles": ["..."],
      "heuristics": ["..."],
      "red_flags": ["..."],
      "evidence_preferences": ["..."],
      "limitations": ["..."]
    }
  }
}

Respond in English only. Return only valid JSON.
