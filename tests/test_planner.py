"""Run: python tests/test_planner.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pipeline"))
import planner  # noqa: E402


def test_tank_only_needs_every_litre():
    assert np.allclose(planner.tank_needed(np.zeros(20), 150, 7), 1050)


def test_strong_machine_needs_one_day():
    assert np.allclose(planner.tank_needed(np.full(20, 200.0), 150, 7), 150)


def test_fast_rule_agrees_with_simulation():
    rng = np.random.default_rng(1)
    for _ in range(300):
        days = int(rng.integers(1, 31))
        made = rng.uniform(0, 300, size=days + 15)
        need = planner.tank_needed(made, 150, days)
        for start, tank in enumerate(need):
            window = made[start:start + days]
            assert planner.simulate(window, 150, tank) is None
            assert planner.simulate(window, 150, tank - 0.5) is not None


def test_machines_needed_is_the_smallest_number():
    made = np.random.default_rng(2).uniform(20, 120, size=400)
    count = planner.machines_needed(made, 150, 450, 60)
    assert not planner.runs_dry(made * count, 150, 60, 450).any()
    assert planner.runs_dry(made * (count - 1), 150, 60, 450).any()


def test_no_number_of_machines_helps_without_yield():
    assert planner.machines_needed(np.zeros(100), 150, 450, 60) is None


def test_first_dry_day_agrees_with_simulation():
    made = np.random.default_rng(4).uniform(0, 260, size=300)
    result = planner.first_dry_day(made, 150, 30, 450)
    for start, day in enumerate(result):
        seen = planner.simulate(made[start:start + 30], 150, 450)
        assert day == (0 if seen is None else seen + 1)


def test_brochure_count_rounds_up():
    assert planner.brochure_machines(150, 150) == 1
    assert planner.brochure_machines(151, 150) == 2


if __name__ == "__main__":
    tests = [(name, fn) for name, fn in list(globals().items()) if name.startswith("test_")]
    for name, fn in tests:
        fn()
        print("pass", name)
    print(len(tests), "tests passed")
