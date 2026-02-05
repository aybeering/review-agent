from __future__ import annotations

from typing import Any, Dict

from .utils import (
    call_openai,
    coerce_bool,
    extract_final_spec,
    extract_json,
    format_context,
    format_rules,
    format_commonsense_profile,
    get_client,
    get_model,
    load_prompt,
    normalize_reasons,
    normalize_rules,
    render_template,
)


def professor_a(state: Dict[str, Any]) -> Dict[str, Any]:
    client = get_client()
    model = get_model(state)

    final_spec = extract_final_spec(state)
    rules = normalize_rules(final_spec.get("rules") or state.get("rules"))
    context_text = format_context(state)
    commonsense_profile = format_commonsense_profile(state.get("expert_commonsense"), "A")

    prompt = load_prompt("professor_a.md")
    payload = render_template(
        prompt,
        {
            "domain": state.get("domain") or "Other",
            "commonsense_profile": commonsense_profile,
            "rules": format_rules(rules),
            "context": context_text,
        },
    )
    response = call_openai(client, model, payload)
    data = extract_json(response) or {}

    ok = coerce_bool(data.get("A_ok"))
    reasons = normalize_reasons(data.get("A_reason"))

    if ok is None:
        ok = False if reasons else True

    return {"A_ok": ok, "A_reason": reasons}
