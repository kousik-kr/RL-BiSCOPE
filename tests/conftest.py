from __future__ import annotations

from ril_biscope.functions import PiecewiseConstantFunction, PiecewiseLinearFunction
from ril_biscope.graph import TDEdge, TDGraph, TDNode


def make_constant_edge(edge_id, source, target, travel_time, score, domain=(0.0, 1000.0)):
    start, end = domain
    return TDEdge(
        edge_id=edge_id,
        source_id=source,
        target_id=target,
        arrival_function=PiecewiseLinearFunction([(start, start + travel_time), (end, end + travel_time)]),
        score_function=PiecewiseConstantFunction.constant(score, start, end),
    )


def make_toy_graph():
    graph = TDGraph()
    for node_id in ("A", "B", "C"):
        graph.add_node(TDNode(node_id))
    graph.add_edge(make_constant_edge("AB", "A", "B", 10.0, 1.0))
    graph.add_edge(make_constant_edge("BC", "B", "C", 10.0, 5.0))
    graph.add_edge(make_constant_edge("AC", "A", "C", 25.0, 2.0))
    return graph
