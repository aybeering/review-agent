from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from openai import OpenAI


CONTEXT_DIR = Path(__file__).resolve().parent.parent / "context"
OUTPUT_LANGUAGE = "en"

RULE_CATEGORIES = [
    "object_anchor",
    "event_predicate",
    "time_boundary",
    "evidence_boundary",
    "conflict_fail_closed",
    "Other",
]

ERROR_TYPES = [
    "factual_impossibility",
    "logical_contradiction",
    "definition_mismatch",
    "domain_invariant_violation",
    "time_boundary_conflict",
    "evidence_boundary_conflict",
]

RULE_KEYWORDS = {
    "object_anchor": ["entity", "issuer", "subject", "team", "candidate", "company", "organization"],
    "event_predicate": ["occur", "happen", "complete", "launch", "release", "win", "cancel"],
    "time_boundary": ["deadline", "before", "after", "utc", "timezone", "enddate"],
    "evidence_boundary": ["evidence", "source", "official", "primary", "secondary", "screenshot", "report"],
    "conflict_fail_closed": ["conflict", "priority", "cannot verify", "fail", "default", "no"],
}

DOMAIN_KEYWORDS = {
    "Sports": ["match", "tournament", "league", "score", "team", "season"],
    "Product/Technology": ["product", "launch", "release", "beta", "feature", "device", "software"],
    "Finance/Economy": ["stock", "index", "exchange", "trading", "ipo", "inflation", "bond"],
    "Politics": ["election", "candidate", "government", "policy", "president", "parliament"],
    "Entertainment": ["film", "movie", "series", "album", "concert", "premiere"],
    "Legal": ["court", "judgment", "lawsuit", "appeal", "ruling", "verdict"],
}


def ensure_api_key() -> None:
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY is not set.")


def get_model(state: Dict[str, Any]) -> str:
    model = state.get("llm_model") or os.getenv("OPENAI_MODEL")
    if not model:
        raise RuntimeError("llm_model not provided and OPENAI_MODEL not set.")
    return model


def get_client() -> OpenAI:
    ensure_api_key()
    base_url = os.getenv("OPENAI_BASE_URL")
    if base_url:
        return OpenAI(base_url=base_url)
    return OpenAI()


def load_prompt(name: str) -> str:
    path = CONTEXT_DIR / name
    return path.read_text(encoding="utf-8")


def render_template(template: str, variables: Dict[str, Any]) -> str:
    rendered = template
    for key, value in variables.items():
        rendered = rendered.replace("{{" + key + "}}", str(value))
    return rendered


def call_openai(client: OpenAI, model: str, prompt: str) -> str:
    response = client.responses.create(model=model, input=prompt)
    if hasattr(response, "output_text") and response.output_text:
        return response.output_text
    # Fallback to best-effort extraction.
    try:
        output = response.output
        if output and output[0].content:
            return output[0].content[0].text
    except Exception:
        pass
    return ""


def extract_json(text: Any) -> Optional[Any]:
    if text is None:
        return None
    if isinstance(text, (dict, list)):
        return text
    if not isinstance(text, str):
        return None

    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z]*", "", cleaned)
        cleaned = cleaned.strip().rstrip("`")
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            return None
    return None


def coerce_bool(value: Any) -> Optional[bool]:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"true", "yes", "y", "1"}:
            return True
        if lowered in {"false", "no", "n", "0"}:
            return False
    return None


def coerce_list(value: Any) -> List[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def extract_final_spec(state: Dict[str, Any]) -> Dict[str, Any]:
    if "final_spec_json" in state:
        raw = state.get("final_spec_json")
        if isinstance(raw, dict):
            return raw
        parsed = extract_json(raw)
        if isinstance(parsed, dict):
            return parsed
        return {}

    keys = ["title", "rules", "EndDate", "time_mappings", "tags", "possibility"]
    return {key: state.get(key) for key in keys if key in state}


def normalize_rules(rules: Any) -> List[str]:
    if rules is None:
        return []
    if isinstance(rules, list):
        return [str(rule).strip() for rule in rules if str(rule).strip()]
    if isinstance(rules, str):
        return [line.strip() for line in rules.split("\n") if line.strip()]
    return [str(rules).strip()]


def format_rules(rules: List[str]) -> str:
    if not rules:
        return "(no rules provided)"
    return "\n".join([f"{idx + 1}. {rule}" for idx, rule in enumerate(rules)])


def format_context(state: Dict[str, Any]) -> str:
    parts = []
    for key in ["revised_topic", "search_context", "supplementary", "hypothesis_context", "current_time"]:
        value = state.get(key)
        if value:
            parts.append(f"{key}: {value}")
    return "\n".join(parts) if parts else "(no extra context)"


def heuristic_rule_classes(rules: List[str]) -> List[Dict[str, Any]]:
    classes = []
    for idx, rule in enumerate(rules):
        lowered = rule.lower()
        scores = {
            category: sum(1 for kw in keywords if kw in lowered)
            for category, keywords in RULE_KEYWORDS.items()
        }
        best_category = max(scores, key=scores.get) if scores else "Other"
        if scores.get(best_category, 0) == 0:
            best_category = "Other"
        classes.append({
            "index": idx,
            "category": best_category,
            "label": best_category,
        })
    return classes


def clamp_confidence(value: Any) -> float:
    try:
        num = float(value)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, min(1.0, num))


def normalize_reasons(reasons: Any, min_count: int = 3, max_count: int = 5) -> List[str]:
    items = [str(item).strip() for item in coerce_list(reasons) if str(item).strip()]
    if len(items) < min_count:
        items.extend(["Insufficient explicit evidence was provided."] * (min_count - len(items)))
    return items[:max_count]


def normalize_error_types(types: Any) -> List[str]:
    items = [str(item).strip() for item in coerce_list(types) if str(item).strip()]
    normalized = []
    for item in items:
        if item in ERROR_TYPES:
            normalized.append(item)
    return normalized


def sentence_count(text: str) -> int:
    if not text:
        return 0
    parts = [part.strip() for part in re.split(r"[.!?]+", text) if part.strip()]
    return len(parts)


def normalize_profile_list(value: Any) -> List[str]:
    items = [str(item).strip() for item in coerce_list(value) if str(item).strip()]
    return items


def format_expert_profile(expert_profiles: Any, expert_key: str) -> str:
    profile = {}
    if isinstance(expert_profiles, dict):
        profile = expert_profiles.get(expert_key, {}) or {}
    if not isinstance(profile, dict):
        profile = {}

    def _join_list(items: Any) -> str:
        values = normalize_profile_list(items)
        if not values:
            return "N/A"
        return "\n".join([f"- {item}" for item in values])

    background = str(profile.get("background") or "N/A").strip()
    responsibilities = _join_list(profile.get("responsibilities"))
    heuristics = _join_list(profile.get("heuristics"))
    red_flags = _join_list(profile.get("red_flags"))
    expertise_scope = _join_list(profile.get("expertise_scope"))
    evidence_preferences = _join_list(profile.get("evidence_preferences"))
    limitations = _join_list(profile.get("limitations"))

    return (
        f"Background:\n{background}\n\n"
        f"Responsibilities:\n{responsibilities}\n\n"
        f"Expertise scope:\n{expertise_scope}\n\n"
        f"Heuristics:\n{heuristics}\n\n"
        f"Red flags:\n{red_flags}\n\n"
        f"Evidence preferences:\n{evidence_preferences}\n\n"
        f"Limitations:\n{limitations}"
    )
