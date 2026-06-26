from ril_biscope.graph import LowerBoundGraphBuilder
from ril_biscope.query import IntervalCPOQuery
from ril_biscope.rl import RILBiSCOPEEnv
from ril_biscope.rl.mask import SafeActionMask
from ril_biscope.rl.policies import HeuristicPolicy, RandomFeasiblePolicy
from ril_biscope.search.rl_guided import RILBiSCOPERunner
from ril_biscope.training.replay_buffer import ReplayBuffer, Transition
from tests.conftest import make_toy_graph


def test_safe_mask_blocks_invalid_action():
    mask = SafeActionMask((True, False), (0,))
    mask.assert_valid(0)
    try:
        mask.assert_valid(1)
        assert False
    except ValueError:
        assert True


def test_policies_obey_mask():
    graph = make_toy_graph()
    query = IntervalCPOQuery("A", "C", 0, 10, 20, 50, runtime_cap_seconds=1)
    env = RILBiSCOPEEnv(graph, lower_bound_graph=LowerBoundGraphBuilder().build(graph), max_steps=10)
    observation = env.reset(query)
    assert HeuristicPolicy().select_action(observation.states, observation.mask, observation.candidates) in [c.action_id for c in observation.candidates]
    assert RandomFeasiblePolicy(seed=1).select_action(observation.states, observation.mask, observation.candidates) in [c.action_id for c in observation.candidates]


def test_rl_guided_runner_returns_feasible_or_clean_no_solution():
    graph = make_toy_graph()
    query = IntervalCPOQuery("A", "C", 0, 10, 20, 50, runtime_cap_seconds=2)
    result = RILBiSCOPERunner(graph, HeuristicPolicy()).run(query)
    assert result.feasible
    assert result.path[0] == "A"


def test_replay_buffer_round_trip(tmp_path):
    buffer = ReplayBuffer()
    buffer.append(
        Transition(
            query_id="q",
            episode_id="e",
            step_id=0,
            state_vector=[1.0],
            action_id=0,
            action_mask=[True],
            reward=1.0,
            next_state_vector=[2.0],
            done=True,
            best_score_before_step=0.0,
            best_score_after_step=1.0,
        )
    )
    path = tmp_path / "buffer.jsonl.gz"
    buffer.save(str(path))
    loaded = ReplayBuffer.load(str(path))
    assert len(loaded) == 1
    assert next(iter(loaded)).action_mask == [True]
