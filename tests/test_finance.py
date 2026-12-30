"""Known optima, brute-force comparisons and edge cases for the finance & consulting skill."""
import itertools
import random
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.optimize import minimize

sys.path.insert(0, str(Path(__file__).parents[1] / "skills/finance-consulting-optimization/scripts"))
from decisions import compare_scenarios   # noqa: E402
from portfolio import min_cvar, min_variance  # noqa: E402
from projects import npv, select          # noqa: E402
from staffing import staffing             # noqa: E402
from treasury import cash_plan            # noqa: E402


def test_npv():
    assert npv([-100, 60, 60], .1) == pytest.approx(4.1322, abs=1e-4)


def test_project_selection_against_enumeration():
    rng = random.Random(1)
    names = [f"p{i}" for i in range(8)]
    limits, req, exc = {"b": 45, "c": 18}, [("p0", "p1"), ("p3", "p2")], [{"p4", "p5", "p6"}]
    for _ in range(40):
        P = {n: {"value": rng.randint(-5, 40), "use": {"b": rng.randint(1, 20), "c": rng.randint(0, 9)}} for n in names}
        best = 0
        for bits in itertools.product([0, 1], repeat=8):
            S = {n for n, v in zip(names, bits) if v}
            if (all(sum(P[n]["use"][r] for n in S) <= limits[r] for r in limits)
                    and all(a not in S or b in S for a, b in req) and all(len(S & g) <= 1 for g in exc)):
                best = max(best, sum(P[n]["value"] for n in S))
        assert select(P, limits, requires=req, exclusive=exc)["value"] == pytest.approx(best)


def test_budget_carry_over_and_infeasibility():
    P = {"a": {"value": 5, "use": {"y1": 5}}, "c": {"value": 9, "use": {"y2": 15}}}
    assert select(P, {"y1": 10, "y2": 10}, carry_over=[("y1", "y2")])["value"] == pytest.approx(14)
    P = {n: {"value": 5, "use": {"b": 10}} for n in "ac"}
    assert select(P, {"b": 15}, mandatory=["a", "c"])["conflict"] == [("b", 5.0, "increase")]


def test_min_variance_closed_form():
    assert min_variance([.05, .08], [[.01, 0], [0, .04]])["weights"] == pytest.approx([.8, .2], abs=1e-4)


def test_min_variance_against_scipy():
    rng = np.random.default_rng(0)
    for _ in range(10):
        A = rng.normal(size=(12, 6)) * .05
        S, mu = A.T @ A, rng.uniform(.02, .1, 6)
        target = float(np.quantile(mu, .6))
        r = min_variance(mu, S, min_return=target, max_weight=.5)
        q = minimize(lambda w: 1e3 * w @ S @ w, np.ones(6) / 6, bounds=[(0, .5)] * 6,
                     constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1},
                                  {"type": "ineq", "fun": lambda w: mu @ w - target}],
                     options={"ftol": 1e-14, "maxiter": 500})
        assert r["volatility"] == pytest.approx(np.sqrt(q.x @ S @ q.x), abs=1e-4)


def test_cvar_equals_mean_of_tail():
    R = np.random.default_rng(0).normal(.005, .04, (300, 5))
    r = min_cvar(R, .9)
    assert r["CVaR"] == pytest.approx(np.sort(-(R @ r["weights"]))[::-1][:30].mean(), abs=1e-6)


def test_cash_plan_textbook_case():
    r = cash_plan([-150, -100, 200, -200, 50, 300], credit_line={"limit": 100, "rate": .01},
                  investments=[{"name": "deposit", "term": 1, "rate": .003}],
                  loans=[{"name": "paper", "term": 3, "rate": .02, "periods": [1, 2, 3]}])
    assert r["value"] == pytest.approx(92.497, abs=1e-3)


def test_cash_plan_reports_the_gap():
    r = cash_plan([-150, 50], credit_line={"limit": 100, "rate": .01})
    assert r["conflict"] == [("balance_1", 50.0, "decrease")]


def test_staffing_gap():
    people = {"A": {"cost": 50, "hours": [100], "skills": {"x"}}}
    projects = {"P": {"rate": 100, "hours": {"x": [150]}}}
    assert staffing(people, projects, 1)["status"] == "infeasible"
    assert staffing(people, projects, 1, gap_cost=20)["value"] == pytest.approx(4000)


def test_scenario_criteria():
    r = compare_scenarios({"Build": {"hi": 200, "lo": -60}, "Lease": {"hi": 120, "lo": 10},
                           "Wait": {"hi": 40, "lo": 5}}, {"hi": .5, "lo": .5})
    assert r["choice"] == {"cautious (best worst case)": "Lease", "minimum regret": "Build", "expected value": "Build"}
    assert r["dominated"] == ["Wait"] and r["value_of_perfect_information"] == pytest.approx(35)
