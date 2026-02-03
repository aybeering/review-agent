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
    normalize_profile_list,
    normalize_rules,
    render_template,
    sentence_count,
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

    expert_profiles = _generate_profiles(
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
        "expert_profiles": expert_profiles,
    }


def _generate_profiles(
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
    expert_profiles = _coerce_profiles(profiles_json.get("expert_profiles"))

    if not _profiles_quality_ok(expert_profiles):
        expand_prompt = load_prompt("professor_generator_profiles_expand.md")
        expand_payload = render_template(
            expand_prompt,
            {
                "domain": domain,
                "title": title,
                "rules": format_rules(rules),
                "context": context_text,
                "previous_profiles": json.dumps(expert_profiles, ensure_ascii=False, indent=2),
            },
        )
        expand_response = call_openai(client, model, expand_payload)
        expand_json = extract_json(expand_response) or {}
        expert_profiles = _coerce_profiles(expand_json.get("expert_profiles"))

    if not _profiles_quality_ok(expert_profiles):
        expert_profiles = _apply_fallback(expert_profiles)

    return expert_profiles


def _coerce_profiles(raw_profiles: Any) -> Dict[str, Any]:
    profiles = raw_profiles if isinstance(raw_profiles, dict) else {}
    result: Dict[str, Any] = {}
    for key in ["A", "B", "C"]:
        profile = profiles.get(key) if isinstance(profiles, dict) else None
        result[key] = _coerce_profile(profile)
    return result


def _coerce_profile(raw_profile: Any) -> Dict[str, Any]:
    profile = raw_profile if isinstance(raw_profile, dict) else {}
    return {
        "background": str(profile.get("background") or "").strip(),
        "responsibilities": normalize_profile_list(profile.get("responsibilities")),
        "expertise_scope": normalize_profile_list(profile.get("expertise_scope")),
        "heuristics": normalize_profile_list(profile.get("heuristics")),
        "red_flags": normalize_profile_list(profile.get("red_flags")),
        "evidence_preferences": normalize_profile_list(profile.get("evidence_preferences")),
        "limitations": normalize_profile_list(profile.get("limitations")),
    }


def _profiles_quality_ok(profiles: Dict[str, Any]) -> bool:
    for key in ["A", "B", "C"]:
        profile = profiles.get(key) or {}
        if sentence_count(str(profile.get("background") or "")) < 3:
            return False
        if len(profile.get("responsibilities") or []) < 4:
            return False
        if len(profile.get("expertise_scope") or []) < 2:
            return False
        if len(profile.get("heuristics") or []) < 2:
            return False
        if len(profile.get("red_flags") or []) < 2:
            return False
        if len(profile.get("evidence_preferences") or []) < 2:
            return False
        if len(profile.get("limitations") or []) < 2:
            return False
    return True


def _apply_fallback(profiles: Dict[str, Any]) -> Dict[str, Any]:
    fallback = _fallback_profiles()
    merged: Dict[str, Any] = {}
    for key in ["A", "B", "C"]:
        merged[key] = _merge_profile_with_fallback(profiles.get(key) or {}, fallback[key])
    return merged


def _merge_profile_with_fallback(profile: Dict[str, Any], fallback: Dict[str, Any]) -> Dict[str, Any]:
    background = str(profile.get("background") or "").strip()
    if sentence_count(background) < 3:
        background = f"{background} {fallback['background']}".strip() if background else fallback["background"]

    def _ensure_list(key: str, minimum: int) -> list[str]:
        items = normalize_profile_list(profile.get(key))
        if len(items) < minimum:
            for entry in fallback.get(key, []):
                if entry not in items:
                    items.append(entry)
                if len(items) >= minimum:
                    break
        return items

    return {
        "background": background,
        "responsibilities": _ensure_list("responsibilities", 4),
        "expertise_scope": _ensure_list("expertise_scope", 2),
        "heuristics": _ensure_list("heuristics", 2),
        "red_flags": _ensure_list("red_flags", 2),
        "evidence_preferences": _ensure_list("evidence_preferences", 2),
        "limitations": _ensure_list("limitations", 2),
    }


def _fallback_profiles() -> Dict[str, Any]:
    return {
        "A": {
            "background": (
                "A domain specialist experienced in interpreting market rules and domain conventions. "
                "Trained to spot commonsense violations and ambiguous settlement criteria. "
                "Prefers conservative readings that avoid over-claiming outcomes."
            ),
            "responsibilities": [
                "Identify domain-specific commonsense errors in the rules.",
                "Cross-check definitions against the stated event predicate.",
                "Flag contradictions between evidence standards and outcomes.",
                "Note missing boundary conditions that could flip settlement.",
                "Summarize risks using only provided text.",
            ],
            "expertise_scope": [
                "Domain terminology and common invariants",
                "Interpreting rule language for settlement",
            ],
            "heuristics": [
                "Treat ambiguous terms as insufficient for settlement",
                "Prefer explicit source hierarchy over implied authority",
            ],
            "red_flags": [
                "Conflicting requirements in the same rule",
                "Undefined terms that determine Yes/No outcomes",
            ],
            "evidence_preferences": [
                "Primary or official records stated in the rules",
                "Time-stamped data consistent with the cutoff",
            ],
            "limitations": [
                "No external facts beyond the input",
                "Cannot infer missing definitions",
            ],
        },
        "B": {
            "background": (
                "A methodology reviewer who assesses logical rigor and evidence quality. "
                "Focuses on whether Expert A's reasoning is supported by the rule text. "
                "Maintains a skeptical stance toward assumptions."
            ),
            "responsibilities": [
                "Check if A's reasons are directly supported by the rules.",
                "Identify leaps of logic or unstated assumptions.",
                "Confirm whether conclusions match the decision criteria.",
                "Highlight gaps in evidence or missing citations.",
                "Summarize the reliability of A's argumentation.",
            ],
            "expertise_scope": [
                "Reasoning quality and logical consistency",
                "Evidence sufficiency within written rules",
            ],
            "heuristics": [
                "Require explicit textual support for each claim",
                "Downgrade conclusions that rely on inferred facts",
            ],
            "red_flags": [
                "Conclusions unsupported by the provided rules",
                "Overgeneralization from limited evidence",
            ],
            "evidence_preferences": [
                "Quoted rule clauses or citations to rule indices",
                "Clear link between claim and rule text",
            ],
            "limitations": [
                "Does not validate domain facts externally",
                "Cannot resolve missing or contradictory rules",
            ],
        },
        "C": {
            "background": (
                "An arbitration summarizer focused on consistent final decisions. "
                "Applies the decision table and balances conflicting expert inputs. "
                "Prioritizes clear, actionable warnings."
            ),
            "responsibilities": [
                "Apply the decision table to A/B outputs.",
                "Resolve conflicts by checking error type evidence.",
                "Summarize final commonsense error verdict.",
                "Provide concise patch suggestions to fix issues.",
                "Ensure warnings remain non-blocking.",
            ],
            "expertise_scope": [
                "Decision table arbitration",
                "Risk communication and remediation",
            ],
            "heuristics": [
                "If evidence is unclear, label as warning not failure",
                "Prefer minimal patches that close dispute paths",
            ],
            "red_flags": [
                "Conflicting expert judgments without reconciliation",
                "Patch suggestions that change scope significantly",
            ],
            "evidence_preferences": [
                "Aggregated findings from A and B",
                "Explicit conflict descriptions",
            ],
            "limitations": [
                "Does not re-interpret domain rules from scratch",
                "Cannot introduce external evidence",
            ],
        },
    }
