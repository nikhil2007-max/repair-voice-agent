"""LangGraph wiring. Nodes and routing rules live in agents.py."""
from langgraph.graph import END, START, StateGraph

from .agents import EDGES, NODES, ROUTES, State


def build_graph():
    graph = StateGraph(State)
    for name, fn in NODES.items():
        graph.add_node(name, fn)
    graph.add_edge(START, "call")
    for source, (router, targets) in ROUTES.items():
        graph.add_conditional_edges(source, router, targets)
    for source, target in EDGES.items():
        graph.add_edge(source, target)
    graph.add_edge("decide", END)
    return graph.compile()
