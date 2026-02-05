from __future__ import annotations

from typing import Any, Dict

import json

from .utils import (
    call_openai,
    clamp_confidence,
    extract_final_spec,
    extract_json,
    format_context,
    format_rules,
    get_client,
    get_model,
    load_prompt,
    normalize_commonsense_list,
    normalize_rules,
    render_template,
)


def professor_generator(state: Dict[str, Any]) -> Dict[str, Any]:
    client = get_client()
    model = get_model(state)

    final_spec = extract_final_spec(state)
    title = str(final_spec.get("title") or state.get("title") or "").strip()
    rules = normalize_rules(final_spec.get("rules") or state.get("rules"))
    context_text = format_context(state)

    domain_prompt = load_prompt("professor_generator_domain.md")
    domain_payload = render_template(
        domain_prompt,
        {
            "title": title or "(missing title)",
            "rules": format_rules(rules),
            "context": context_text,
        },
    )
    domain_response = call_openai(client, model, domain_payload)
    domain_json = extract_json(domain_response) or {}

    domain = str(domain_json.get("domain") or "Other").strip() or "Other"
    confidence = clamp_confidence(domain_json.get("domain_confidence"))

    expert_commonsense = _generate_commonsense(
        client=client,
        model=model,
        domain=domain,
        title=title or "(missing title)",
        rules=rules,
        context_text=context_text,
    )

    return {
        "domain": domain,
        "domain_confidence": confidence,
        "expert_commonsense": expert_commonsense,
    }


def _generate_commonsense(
    client: Any,
    model: str,
    domain: str,
    title: str,
    rules: list[str],
    context_text: str,
) -> Dict[str, Any]:
    profiles_prompt = load_prompt("professor_generator_profiles.md")
    profiles_payload = render_template(
        profiles_prompt,
        {
            "domain": domain,
            "title": title,
            "rules": format_rules(rules),
            "context": context_text,
        },
    )
    profiles_response = call_openai(client, model, profiles_payload)
    profiles_json = extract_json(profiles_response) or {}
    expert_commonsense = _coerce_commonsense(profiles_json.get("expert_commonsense"))

    if not _commonsense_quality_ok(expert_commonsense):
        expand_prompt = load_prompt("professor_generator_profiles_expand.md")
        expand_payload = render_template(
            expand_prompt,
            {
                "domain": domain,
                "title": title,
                "rules": format_rules(rules),
                "context": context_text,
                "previous_profiles": json.dumps(expert_commonsense, ensure_ascii=False, indent=2),
            },
        )
        expand_response = call_openai(client, model, expand_payload)
        expand_json = extract_json(expand_response) or {}
        expert_commonsense = _coerce_commonsense(expand_json.get("expert_commonsense"))

    if not _commonsense_quality_ok(expert_commonsense):
        expert_commonsense = _apply_fallback(expert_commonsense)

    return expert_commonsense


def _coerce_commonsense(raw_commonsense: Any) -> Dict[str, Any]:
    commonsense = raw_commonsense if isinstance(raw_commonsense, dict) else {}
    result: Dict[str, Any] = {}
    for key in ["A", "B", "C"]:
        profile = commonsense.get(key) if isinstance(commonsense, dict) else None
        result[key] = _coerce_commonsense_profile(profile)
    return result


def _coerce_commonsense_profile(raw_profile: Any) -> Dict[str, Any]:
    profile = raw_profile if isinstance(raw_profile, dict) else {}
    return {
        "principles": normalize_commonsense_list(profile.get("principles")),
        "heuristics": normalize_commonsense_list(profile.get("heuristics")),
        "red_flags": normalize_commonsense_list(profile.get("red_flags")),
        "evidence_preferences": normalize_commonsense_list(profile.get("evidence_preferences")),
        "limitations": normalize_commonsense_list(profile.get("limitations")),
    }


def _commonsense_quality_ok(profiles: Dict[str, Any]) -> bool:
    for key in ["A", "B", "C"]:
        profile = profiles.get(key) or {}
        if len(profile.get("principles") or []) < 6:
            return False
        if len(profile.get("heuristics") or []) < 3:
            return False
        if len(profile.get("red_flags") or []) < 3:
            return False
        if len(profile.get("evidence_preferences") or []) < 2:
            return False
        if len(profile.get("limitations") or []) < 2:
            return False
    return True


def _apply_fallback(profiles: Dict[str, Any]) -> Dict[str, Any]:
    fallback = _fallback_commonsense()
    merged: Dict[str, Any] = {}
    for key in ["A", "B", "C"]:
        merged[key] = _merge_commonsense_with_fallback(profiles.get(key) or {}, fallback[key])
    return merged


def _merge_commonsense_with_fallback(profile: Dict[str, Any], fallback: Dict[str, Any]) -> Dict[str, Any]:
    def _ensure_list(key: str, minimum: int) -> list[str]:
        items = normalize_commonsense_list(profile.get(key))
        if len(items) < minimum:
            for entry in fallback.get(key, []):
                if entry not in items:
                    items.append(entry)
                if len(items) >= minimum:
                    break
        return items

    return {
        "principles": _ensure_list("principles", 6),
        "heuristics": _ensure_list("heuristics", 3),
        "red_flags": _ensure_list("red_flags", 3),
        "evidence_preferences": _ensure_list("evidence_preferences", 2),
        "limitations": _ensure_list("limitations", 2),
    }


def _fallback_commonsense() -> Dict[str, Any]:
    return {
        "A": {
            "principles": [
                "Settlement criteria must be traceable to explicit rule text.",
                "Time boundaries must be feasible for the event to be observed.",
                "A measurable event requires a well-defined data source.",
                "Ambiguous terms should default to conservative interpretation.",
                "Conflicting clauses require a clear precedence rule.",
                "Evidence must match the rule-defined measurement type.",
            ],
            "heuristics": [
                "Treat undefined thresholds as non-binding.",
                "Prefer primary sources explicitly named in rules.",
                "Flag any criterion that could flip the outcome.",
            ],
            "red_flags": [
                "Rules that mix incompatible measurement standards.",
                "Deadlines that precede the availability of data.",
                "Sources that cannot verify the stated metric.",
            ],
            "evidence_preferences": [
                "Official or primary records named in the rules.",
                "Time-stamped data aligned with the cutoff window.",
            ],
            "limitations": [
                "No external facts beyond the input.",
                "Cannot infer missing definitions or sources.",
            ],
        },
        "B": {
            "principles": [
                "Every conclusion must map to a specific rule clause.",
                "Claims without textual support are unreliable.",
                "Consistency between rules and conclusions is mandatory.",
                "Logical leaps should be treated as uncertainty.",
                "Dispute resolution needs explicit prioritization.",
                "Evidence must match the rule-defined category.",
            ],
            "heuristics": [
                "Downgrade conclusions lacking citations.",
                "Identify hidden assumptions in reasoning.",
                "Require explicit conflict resolution rules.",
            ],
            "red_flags": [
                "Reasons that rely on unstated facts.",
                "Ignoring conflicting clauses in the rules.",
                "Overstating certainty without evidence.",
            ],
            "evidence_preferences": [
                "Direct rule citations or indices.",
                "Clear linkage between claim and rule text.",
            ],
            "limitations": [
                "Does not validate external factual claims.",
                "Cannot resolve missing or contradictory rules.",
            ],
        },
        "C": {
            "principles": [
                "Final verdict must follow the decision table.",
                "Conflicts require an explicit reconciliation step.",
                "Warnings should not change PASS/FAIL outcomes.",
                "Patch suggestions must be minimal and executable.",
                "Reasoning should cite both A and B inputs.",
                "Outcome must remain consistent with rule text.",
            ],
            "heuristics": [
                "If evidence is unclear, output a warning.",
                "Prefer fixes that remove ambiguity without scope changes.",
                "Document any override with a clear justification.",
            ],
            "red_flags": [
                "Contradictory expert inputs without resolution.",
                "Patches that introduce new unverified sources.",
                "Ambiguous verdict language.",
            ],
            "evidence_preferences": [
                "Aggregated findings from A and B.",
                "Explicit conflict descriptions from the rules.",
            ],
            "limitations": [
                "Cannot introduce external evidence.",
                "Does not re-evaluate domain facts from scratch.",
            ],
        },
    }
