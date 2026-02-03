from __future__ import annotations

from typing import Any, Dict

from langgraph.graph import END, StateGraph

from .state import AuditState
from .node.professor_generator import professor_generator
from .node.rule_classifier import rule_classifier
from .node.professor_a import professor_a
from .node.professor_b import professor_b
from .node.professor_c import professor_c


def build_graph() -> StateGraph:
    graph = StateGraph(AuditState)

    graph.add_node("professor_generator", professor_generator)
    graph.add_node("rule_classifier", rule_classifier)
    graph.add_node("professor_a", professor_a)
    graph.add_node("professor_b", professor_b)
    graph.add_node("professor_c", professor_c)

    graph.set_entry_point("professor_generator")
    graph.add_edge("professor_generator", "rule_classifier")
    graph.add_edge("rule_classifier", "professor_a")
    graph.add_edge("professor_a", "professor_b")
    graph.add_edge("professor_b", "professor_c")
    graph.add_edge("professor_c", END)

    return graph.compile()


def run(input_data: Dict[str, Any]) -> Dict[str, Any]:
    graph = build_graph()
    return graph.invoke(input_data)
