from __future__ import annotations

from typing import Any, Dict, List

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
    normalize_rules,
    render_template,
)


def professor_c(state: Dict[str, Any]) -> Dict[str, Any]:
    client = get_client()
    model = get_model(state)

    final_spec = extract_final_spec(state)
    rules = normalize_rules(final_spec.get("rules") or state.get("rules"))
    context_text = format_context(state)
    commonsense_profile = format_commonsense_profile(state.get("expert_commonsense"), "C")

    prompt = load_prompt("professor_c.md")
    payload = render_template(
        prompt,
        {
            "A_ok": state.get("A_ok"),
            "A_reason": "\n".join(state.get("A_reason", [])),
            "B_ok": state.get("B_ok"),
            "B_reason": "\n".join(state.get("B_reason", [])),
            "commonsense_profile": commonsense_profile,
            "rules": format_rules(rules),
            "context": context_text,
        },
    )

    response = call_openai(client, model, payload)
    data = extract_json(response) or {}

    error_summary = str(data.get("error_summary") or "").strip()
    patch_suggestions = [
        str(item).strip() for item in data.get("patch_suggestions", []) if str(item).strip()
    ]
    citations = [str(item).strip() for item in data.get("citations", []) if str(item).strip()]

    a_ok = bool(state.get("A_ok"))
    b_ok = bool(state.get("B_ok"))
    c_final = coerce_bool(data.get("final_has_commonsense_error"))

    if a_ok and b_ok:
        # Both A and B found no error; only override if C finds undeniable oversight
        final_has_error = c_final if c_final is not None else False
        if final_has_error:
            verdict_reason = "Expert C identified a clear oversight and overrode the A/B no-error consensus."
        else:
            verdict_reason = "Both Expert A and Expert B found no clear commonsense errors."
    elif not a_ok and b_ok:
        # A claims error, B agrees reasoning is sound; C must independently verify
        final_has_error = c_final if c_final is not None else False
        if final_has_error:
            verdict_reason = "Expert A identified errors, Expert B agreed, and Expert C independently confirmed."
        else:
            verdict_reason = "Expert A flagged concerns but Expert C did not find conclusive evidence of error."
    elif a_ok and not b_ok:
        # A passed, B challenged; C decides
        final_has_error = c_final if c_final is not None else False
        verdict_reason = "Expert B questioned the evidence; the final verdict relies on Expert C review."
    else:
        # Both raised concerns but disagree; C decides
        final_has_error = c_final if c_final is not None else False
        verdict_reason = "Both experts raised concerns; the final verdict relies on Expert C review."
    
    # Set default error_summary if not provided
    if not error_summary:
        error_summary = verdict_reason if final_has_error else "No commonsense errors detected."

    report = _build_report(
        state=state,
        final_spec=final_spec,
        rules=rules,
        verdict_reason=verdict_reason,
        final_has_error=final_has_error,
        error_summary=error_summary,
        patch_suggestions=patch_suggestions,
        citations=citations,
    )

    return {
        "final_has_commonsense_error": final_has_error,
        "error_summary": error_summary,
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
    error_summary: str,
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
    lines.append(f"- Summary: {error_summary}")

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
