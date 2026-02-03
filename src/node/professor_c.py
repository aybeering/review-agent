from __future__ import annotations

from typing import Any, Dict, List

from .utils import (
    call_openai,
    coerce_bool,
    extract_final_spec,
    extract_json,
    format_context,
    format_rules,
    format_expert_profile,
    get_client,
    get_model,
    load_prompt,
    normalize_error_types,
    normalize_rules,
    render_template,
)


def professor_c(state: Dict[str, Any]) -> Dict[str, Any]:
    client = get_client()
    model = get_model(state)

    final_spec = extract_final_spec(state)
    rules = normalize_rules(final_spec.get("rules") or state.get("rules"))
    context_text = format_context(state)
    expert_profile = format_expert_profile(state.get("expert_profiles"), "C")

    prompt = load_prompt("professor_c.md")
    payload = render_template(
        prompt,
        {
            "A_ok": state.get("A_ok"),
            "A_reason": "\n".join(state.get("A_reason", [])),
            "B_ok": state.get("B_ok"),
            "B_reason": "\n".join(state.get("B_reason", [])),
            "expert_profile": expert_profile,
            "rules": format_rules(rules),
            "context": context_text,
        },
    )

    response = call_openai(client, model, payload)
    data = extract_json(response) or {}

    error_types = normalize_error_types(data.get("error_types"))
    patch_suggestions = [
        str(item).strip() for item in data.get("patch_suggestions", []) if str(item).strip()
    ]
    citations = [str(item).strip() for item in data.get("citations", []) if str(item).strip()]

    a_ok = bool(state.get("A_ok"))
    b_ok = bool(state.get("B_ok"))
    c_final = coerce_bool(data.get("final_has_commonsense_error"))

    if a_ok and b_ok:
        final_has_error = False
        verdict_reason = "Both Expert A and Expert B found no clear commonsense errors."
    elif not a_ok and b_ok:
        final_has_error = True
        verdict_reason = "Expert A identified errors and Expert B agreed the reasoning was sound."
    elif a_ok and not b_ok:
        final_has_error = c_final if c_final is not None else bool(error_types)
        verdict_reason = "Expert B questioned the evidence; the final verdict relies on Expert C review."
    else:
        final_has_error = c_final if c_final is not None else bool(error_types)
        verdict_reason = "Both experts raised concerns; the final verdict relies on Expert C review."

    report = _build_report(
        state=state,
        final_spec=final_spec,
        rules=rules,
        verdict_reason=verdict_reason,
        final_has_error=final_has_error,
        error_types=error_types,
        patch_suggestions=patch_suggestions,
        citations=citations,
    )

    return {
        "final_has_commonsense_error": final_has_error,
        "error_types": error_types,
        "patch_suggestions": patch_suggestions,
        "citations": citations,
        "report": report,
    }


def _build_report(
    state: Dict[str, Any],
    final_spec: Dict[str, Any],
    rules: List[str],
    verdict_reason: str,
    final_has_error: bool,
    error_types: List[str],
    patch_suggestions: List[str],
    citations: List[str],
) -> str:
    lines: List[str] = []
    domain_confidence = state.get("domain_confidence")
    try:
        domain_conf_value = float(domain_confidence)
    except (TypeError, ValueError):
        domain_conf_value = 0.0

    lines.extend([
        "**Overview**",
        f"- Title: {final_spec.get('title') or state.get('title') or 'N/A'}",
        f"- EndDate: {final_spec.get('EndDate') or 'N/A'}",
        f"- Domain: {state.get('domain') or 'Other'}",
        f"- Domain Confidence: {domain_conf_value:.2f}",
    ])

    lines.append("**Rule Classification**")
    rule_classes = state.get("rule_classes", [])
    if rule_classes:
        for item in rule_classes:
            idx = item.get("index")
            label = item.get("label") or item.get("category") or "Other"
            lines.append(f"- rules[{idx}]: {label}")
    else:
        lines.append("- No rule classification available.")

    lines.append("**Domain Detection**")
    lines.append(f"- Domain: {state.get('domain') or 'Other'}")
    lines.append(f"- Confidence: {domain_conf_value:.2f}")

    lines.append("**Expert A Conclusion**")
    lines.append(f"- A_ok: {state.get('A_ok')}")
    for reason in state.get("A_reason", []):
        lines.append(f"- {reason}")

    lines.append("**Expert B Review**")
    lines.append(f"- B_ok: {state.get('B_ok')}")
    for reason in state.get("B_reason", []):
        lines.append(f"- {reason}")

    lines.append("**Expert C Verdict**")
    lines.append(f"- final_has_commonsense_error: {final_has_error}")
    lines.append(f"- Reason: {verdict_reason}")
    if error_types:
        lines.append(f"- Error Types: {', '.join(error_types)}")

    lines.append("**Commonsense Warning**")
    lines.append("- This audit is warning-only and does not change PASS/FAIL outcomes.")

    lines.append("**Suggested Patches**")
    if patch_suggestions:
        for patch in patch_suggestions:
            lines.append(f"- {patch}")
    else:
        lines.append("- No mandatory patches suggested.")

    lines.append("**Traceable Citations**")
    if citations:
        for citation in citations:
            lines.append(f"- {citation}")
    else:
        lines.append("- No citations provided.")

    return "\n".join(lines)
