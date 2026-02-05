from __future__ import annotations

from typing import Any, Dict

from .utils import (
    call_openai,
    coerce_bool,
    extract_json,
    format_context,
    format_commonsense_profile,
    get_client,
    get_model,
    load_prompt,
    normalize_reasons,
    render_template,
)


def professor_b(state: Dict[str, Any]) -> Dict[str, Any]:
    client = get_client()
    model = get_model(state)
    commonsense_profile = format_commonsense_profile(state.get("expert_commonsense"), "B")

    prompt = load_prompt("professor_b.md")
    payload = render_template(
        prompt,
        {
            "A_ok": state.get("A_ok"),
            "A_reason": "\n".join(state.get("A_reason", [])),
            "commonsense_profile": commonsense_profile,
            "context": format_context(state),
        },
    )

    response = call_openai(client, model, payload)
    data = extract_json(response) or {}

    ok = coerce_bool(data.get("B_ok"))
    reasons = normalize_reasons(data.get("B_reason"))
    if ok is None:
        ok = False if reasons else True

    return {"B_ok": ok, "B_reason": reasons}
