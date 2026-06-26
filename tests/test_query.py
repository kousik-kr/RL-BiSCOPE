import pytest

from ril_biscope.query import IntervalCPOQuery


def test_query_budget_computed_and_json_round_trip():
    query = IntervalCPOQuery("s", "d", 0, 10, fastest_path_travel_time=5, overhead=2, runtime_cap_seconds=1)
    assert query.budget == 7
    assert IntervalCPOQuery.from_json(query.to_json()) == query


@pytest.mark.parametrize(
    "kwargs",
    [
        {"t_dep_start": 2, "t_dep_end": 1},
        {"fastest_path_travel_time": -1},
        {"overhead": -1},
        {"budget": 1, "fastest_path_travel_time": 2},
        {"runtime_cap_seconds": 0},
    ],
)
def test_query_invalid(kwargs):
    payload = dict(source_id="s", destination_id="d", t_dep_start=0, t_dep_end=1, fastest_path_travel_time=1, overhead=1, runtime_cap_seconds=1)
    payload.update(kwargs)
    with pytest.raises(ValueError):
        IntervalCPOQuery(**payload)
