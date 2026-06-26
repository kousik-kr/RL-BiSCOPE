import pytest

from ril_biscope.functions import (
    PathFunctionPair,
    PiecewiseConstantFunction,
    PiecewiseLinearFunction,
    SplitFunctionOptimizer,
)
from ril_biscope.graph import TDEdge


def test_piecewise_linear_evaluate_restrict_compose():
    function = PiecewiseLinearFunction([(0, 10), (10, 30), (20, 40)])
    assert function.evaluate(5) == 20
    assert function.evaluate(10) == 30
    restricted = function.restrict_interval(5, 15)
    assert restricted.get_breakpoints()[0] == (5.0, 20.0)
    other = PiecewiseLinearFunction([(0, 5), (20, 25)])
    composed = function.compose(other)
    assert composed.evaluate(0) == 20
    assert composed.evaluate(10) == 35


def test_piecewise_linear_rejects_decreasing_arrival():
    with pytest.raises(ValueError):
        PiecewiseLinearFunction([(0, 10), (1, 9)])


def test_piecewise_constant_boundaries_restrict_add_round_trip():
    score = PiecewiseConstantFunction([(0, 5, 1), (5, 10, 2)], default_value=0, domain=(0, 10))
    assert score.evaluate(0) == 1
    assert score.evaluate(5) == 2
    assert score.evaluate(10) == 2
    restricted = score.restrict_interval(2, 7)
    assert restricted.evaluate(3) == 1
    assert restricted.evaluate(6) == 2
    added = score.add(PiecewiseConstantFunction.constant(3, 0, 10))
    assert added.evaluate(1) == 4
    assert added.evaluate(6) == 5
    assert PiecewiseConstantFunction.from_dict(score.to_dict()).to_dict() == score.to_dict()


def test_path_pair_extension_uses_edge_entry_time_for_score():
    pair = PathFunctionPair.initial(0, 10)
    first = TDEdge(
        "e1",
        "s",
        "u",
        PiecewiseLinearFunction([(0, 10), (10, 20)]),
        PiecewiseConstantFunction.constant(1, 0, 100),
    )
    second_score = PiecewiseConstantFunction([(0, 10, 2), (10, 100, 5)], default_value=0, domain=(0, 100))
    second = TDEdge(
        "e2",
        "u",
        "d",
        PiecewiseLinearFunction([(0, 10), (100, 110)]),
        second_score,
    )
    extended = pair.extend_with_edge(first).extend_with_edge(second)
    assert extended.evaluate_arrival(0) == 20
    assert extended.evaluate_score(0) == 6


def test_split_function_removes_infeasible_middle():
    pair = PathFunctionPair(
        PiecewiseLinearFunction([(0, 0), (5, 15), (10, 16), (15, 19)]),
        PiecewiseConstantFunction.constant(0, 0, 15),
        0,
        15,
    )
    segments = SplitFunctionOptimizer().split(pair, "x", budget=5, remaining_lower_bound=0)
    assert len(segments) == 2
    assert segments[0].domain_start == pytest.approx(0)
    assert segments[0].domain_end == pytest.approx(2.5)
    assert segments[1].domain_start == pytest.approx(12.5)
    assert segments[1].domain_end == pytest.approx(15)
