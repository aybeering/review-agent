You are generating expert personas for a binary market dispute audit.
Use ONLY the provided domain, title, rules, and context. Do NOT use external knowledge.

Domain:
{{domain}}

Title:
{{title}}

Rules:
{{rules}}

Context:
{{context}}

Return JSON only with this schema. Minimum requirements:
- background: 3-5 sentences.
- responsibilities: 4-6 short bullet sentences.
- expertise_scope/heuristics/red_flags/evidence_preferences/limitations: 2-4 short bullets each.
{
  "expert_profiles": {
    "A": {
      "background": "...",
      "responsibilities": ["..."],
      "expertise_scope": ["..."],
      "heuristics": ["..."],
      "red_flags": ["..."],
      "evidence_preferences": ["..."],
      "limitations": ["..."]
    },
    "B": {
      "background": "...",
      "responsibilities": ["..."],
      "expertise_scope": ["..."],
      "heuristics": ["..."],
      "red_flags": ["..."],
      "evidence_preferences": ["..."],
      "limitations": ["..."]
    },
    "C": {
      "background": "...",
      "responsibilities": ["..."],
      "expertise_scope": ["..."],
      "heuristics": ["..."],
      "red_flags": ["..."],
      "evidence_preferences": ["..."],
      "limitations": ["..."]
    }
  }
}

Respond in English only. Return only valid JSON.
