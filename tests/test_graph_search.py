import math

from ril_biscope.core import Direction, Label
from ril_biscope.functions import PathFunctionPair
from ril_biscope.graph import LowerBoundGraphBuilder
from ril_biscope.query import IntervalCPOQuery
from ril_biscope.search import (
    DeterministicBiSCOPE,
    FeasibilityChecker,
    PathRetrievalEngine,
    SharedFrontierState,
    compute_forward_heuristic_to_destination,
)
from tests.conftest import make_toy_graph


def test_graph_lower_bound_and_dijkstra():
    graph = make_toy_graph()
    lower = LowerBoundGraphBuilder().build(graph)
    heuristic = compute_forward_heuristic_to_destination(lower, "C")
    assert heuristic["C"] == 0
    assert heuristic["B"] == 10
    assert heuristic["A"] == 20
    assert math.isinf(heuristic.get("Z", math.inf))


def test_label_trace_and_loop_detection():
    pair = PathFunctionPair.initial(0, 10)
    label = Label.initial(label_id="L0", node_id="A", direction=Direction.FORWARD, path_function_pair=pair)
    child = label.extend_trace("B", label_id="L1")
    assert child.reconstruct_node_sequence() == ("A", "B")
    assert child.contains_node("A")


def test_feasibility_prunes_duplicate_trace():
    pair = PathFunctionPair.initial(0, 10)
    label = Label("L", "A", Direction.FORWARD, pair, ("A", "B", "A"))
    query = IntervalCPOQuery("A", "C", 0, 10, 20, 10, runtime_cap_seconds=1)
    result = FeasibilityChecker().check_forward(label, query)
    assert not result.feasible
    assert result.prune_reason.value == "LOOP"


def test_deterministic_biscope_returns_feasible_toy_path():
    graph = make_toy_graph()
    query = IntervalCPOQuery("A", "C", 0, 10, 20, 50, runtime_cap_seconds=2, query_id="toy")
    result = DeterministicBiSCOPE(graph).run(query)
    assert result.feasible
    assert result.path[0] == "A"
    assert result.path[-1] == "C"
    assert result.arrival_time <= result.departure_time + query.budget
    assert result.score >= 2


def test_path_retrieval_joins_traces():
    query = IntervalCPOQuery("A", "C", 0, 10, 20, 50, runtime_cap_seconds=1)
    pair = PathFunctionPair.initial(0, 10)
    forward = Label.initial(label_id="F", node_id="A", direction=Direction.FORWARD, path_function_pair=pair)
    backward = Label.initial(label_id="B", node_id="A", direction=Direction.BACKWARD, path_function_pair=pair)
    state = SharedFrontierState()
    state.add_forward_label("A", forward)
    state.add_backward_label("A", backward)
    result = PathRetrievalEngine().retrieve(state, query)
    assert result.feasible
    assert result.path == ["A"]
