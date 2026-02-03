from __future__ import annotations

from typing import Any, Dict, List, Optional, TypedDict


class AuditState(TypedDict, total=False):
    # Input fields
    final_spec_json: Any
    title: str
    rules: Any
    EndDate: str
    time_mappings: Dict[str, Any]
    tags: List[str]
    possibility: str
    revised_topic: str
    search_context: str
    supplementary: str
    hypothesis_context: str
    current_time: str
    llm_model: str

    # Intermediate fields
    domain: str
    domain_confidence: float
    expert_profiles: Dict[str, Any]
    rule_classes: List[Dict[str, Any]]
    A_ok: bool
    A_reason: List[str]
    B_ok: bool
    B_reason: List[str]

    # Output fields
    final_has_commonsense_error: bool
    error_types: List[str]
    patch_suggestions: List[str]
    citations: List[str]
    report: str
