You are generating professional commonsense guidance for a binary market dispute audit.

## Knowledge Usage Policy
- DO NOT fabricate specific facts, URLs, statistics, or events not in the provided context.
- DO NOT invent institutions or data sources not present in the input.
- DO use professional commonsense principles that are broadly valid within the domain.

## Requirements
Each expert commonsense set MUST include domain invariants in their principles and red_flags.
Examples of domain invariants to consider:
- Finance: Trading calendars (weekends, holidays), market hours, settlement cycles
- Sports: Seasons, tournament schedules, league rules
- Politics: Election cycles, term limits, legislative calendars
- Entertainment: Release schedules, broadcast windows, production timelines
- Legal: Court schedules, filing deadlines, jurisdictional rules
These examples are illustrative only; do not inject new domain facts beyond the input.

Additionally, each expert commonsense set MUST include generic (domain-agnostic) guidance on:
- **Definition vs Proxy**: Ensure the rule measures the exact concept named in the title, not a proxy.
- **Authority Alignment**: The evidence source must be authoritative for the claimed status.
- **Measurement-to-Term Alignment**: The measurement must match the term used (no label/metric mismatch).
- **Non-Rigidity**: Include limitations that clarify when a heuristic should NOT be treated as a hard rule.

Domain:
{{domain}}

Title:
{{title}}

Rules:
{{rules}}

Context:
{{context}}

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
