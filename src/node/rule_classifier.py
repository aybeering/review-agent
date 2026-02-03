from __future__ import annotations

import json
from typing import Any, Dict, List

from .utils import (
    call_openai,
    extract_final_spec,
    extract_json,
    format_context,
    format_rules,
    get_client,
    get_model,
    heuristic_rule_classes,
    load_prompt,
    normalize_rules,
    render_template,
)


def rule_classifier(state: Dict[str, Any]) -> Dict[str, Any]:
    client = get_client()
    model = get_model(state)

    final_spec = extract_final_spec(state)
    rules = normalize_rules(final_spec.get("rules") or state.get("rules"))
    context_text = format_context(state)
    heuristic = heuristic_rule_classes(rules)

    prompt = load_prompt("rule_classifier.md")
    payload = render_template(
        prompt,
        {
            "rules": format_rules(rules),
            "context": context_text,
            "heuristic": json.dumps(heuristic, ensure_ascii=False, indent=2),
        },
    )

    response = call_openai(client, model, payload)
    data = extract_json(response) or {}

    rule_classes = data.get("rule_classes")
    if not isinstance(rule_classes, list):
        rule_classes = heuristic

    normalized: List[Dict[str, Any]] = []
    for item in rule_classes:
        if not isinstance(item, dict):
            continue
        index = item.get("index")
        category = item.get("category") or item.get("label") or "Other"
        label = item.get("label") or category
        normalized.append({"index": index, "category": category, "label": label})

    if not normalized:
        normalized = heuristic

    return {"rule_classes": normalized}
