"""LangGraph state graph definition wiring prioritizer -> critic -> refiner/breakdown."""
from langgraph.graph import END, StateGraph

from core.nodes.breakdown import breakdown_node
from core.nodes.critic import critic_node
from core.nodes.prioritizer import prioritizer_node
from core.nodes.refiner import refiner_node
from core.router import route_after_critic
from core.state import GraphState


def build_graph():
    graph = StateGraph(GraphState)

    graph.add_node("prioritizer", prioritizer_node)
    graph.add_node("critic", critic_node)
    graph.add_node("refiner", refiner_node)
    graph.add_node("breakdown", breakdown_node)

    graph.set_entry_point("prioritizer")
    graph.add_edge("prioritizer", "critic")
    graph.add_conditional_edges(
        "critic",
        route_after_critic,
        {"refiner": "refiner", "breakdown": "breakdown"},
    )
    graph.add_edge("refiner", "critic")
    graph.add_edge("breakdown", END)

    return graph.compile()


compiled_graph = build_graph()
