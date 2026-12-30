"""Known optima, brute-force comparisons and edge cases for the logistics & production skill."""
import itertools
import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "skills/logistics-production-optimization/scripts"))
import engine as en                       # noqa: E402
from cutting import cutting               # noqa: E402
from network import network               # noqa: E402
from production import production_plan    # noqa: E402
from routing import routes                # noqa: E402
from scheduling import ft06, schedule     # noqa: E402
from shifts import roster                 # noqa: E402


def test_lp_optimum_and_shadow_prices():
    h = en.new_model()
    x, y = h.addVariable(name="x"), h.addVariable(name="y")
    h.addConstr(x <= 4, name="a")
    h.addConstr(2*y <= 12, name="b")
    h.addConstr(3*x + 2*y <= 18, name="c")
    assert en.solve(h, 3*x + 5*y, "max")["value"] == pytest.approx(36)
    assert [p["price"] for p in en.shadow_prices(h)] == pytest.approx([0, 1.5, 1])


def test_integer_model():
    h = en.new_model()
    a, b = h.addIntegral(name="a"), h.addIntegral(name="b")
    h.addConstr(a + b <= 10, name="cpu")
    h.addConstr(a + 2*b <= 15.5, name="ram")
    h.addConstr(4*a + 3*b <= 25, name="hours")
    assert en.solve(h, 750*a + 1000*b, "max")["value"] == pytest.approx(7750)
    assert en.diagnose(h) == []


def test_unbounded_is_reported():
    h = en.new_model()
    x = h.addVariable(name="x")
    h.addConstr(x >= 1, name="floor")
    assert en.solve(h, 1.0*x, "max")["status"] == "unbounded"


def test_cutting_stock_known_optimum():
    r = cutting(100, {45: 97, 36: 610, 31: 395, 14: 211})
    assert r["bars"] == r["lower_bound"] == 453


def test_job_shop_ft06_known_optimum():
    r = schedule(ft06())
    assert r["status"] == "optimal" and r["makespan"] == 55


def test_scheduling_with_setups_alternatives_and_downtime():
    jobs = {"a": {"steps": [("M", 3)], "due": 3, "family": "r"},
            "b": {"steps": [("M", 2)], "due": 4, "family": "g", "weight": 3},
            "c": {"steps": [(["M", "N"], 4)], "due": 4, "family": "r"}}
    kw = dict(setup={("r", "g"): 2, ("g", "r"): 1}, downtime={"N": [(0, 2)]})
    assert schedule(jobs, "makespan", **kw)["value"] == 6
    assert schedule(jobs, "tardiness", **kw)["value"] == 5
    assert schedule(jobs, "late_jobs", **kw)["value"] == 2


@pytest.mark.parametrize("single_source", [False, True])
def test_network_against_enumeration(single_source):
    rng = random.Random(3)
    for _ in range(20):
        sites = {i: {"capacity": rng.randint(20, 60), "fixed_cost": rng.randint(20, 120)} for i in "ABC"}
        cust = {j: rng.randint(5, 20) for j in range(4)}
        c = {(i, j): rng.randint(1, 9) for i in sites for j in cust}
        found = network(sites, cust, c, single_source, gap=0)["value"]
        options = []
        for k in range(1, 4):
            for S in itertools.combinations("ABC", k):
                r = network({i: {"capacity": sites[i]["capacity"]} for i in S}, cust,
                            {q: v for q, v in c.items() if q[0] in S}, single_source, gap=0)
                if r["value"] is not None:
                    options.append(r["value"] + sum(sites[i]["fixed_cost"] for i in S))
        assert (found is None and not options) or found == pytest.approx(min(options))


def test_network_shortage():
    assert network({"A": {"capacity": 10}}, {1: 15}, {("A", 1): 2})["conflict"] == [("demand_1", 5.0, "decrease")]
    r = network({"A": {"capacity": 10}}, {1: 15}, {("A", 1): 2}, shortage_cost=50)
    assert r["value"] == pytest.approx(270) and r["shortages"] == {1: 5}


def test_lot_sizing_against_enumeration():
    rng = random.Random(3)
    for _ in range(20):
        d = [rng.randint(0, 60) for _ in range(5)]
        K, hold = rng.randint(20, 150), rng.randint(1, 3)
        r = production_plan({"A": {"demand": d, "hours": 1, "setup_cost": K, "holding_cost": hold}}, 5, [1000]*5, gap=0)
        best = float("inf")
        for y in itertools.product([0, 1], repeat=5):
            z, last = 0, None
            for t in range(5):
                if y[t]:
                    last, z = t, z + K
                if d[t]:
                    z += float("inf") if last is None else hold * (t - last) * d[t]
            best = min(best, z)
        assert r["value"] == pytest.approx(best)


def test_production_overtime_backlog_and_infeasibility():
    r = production_plan({"A": {"demand": [1500, 200, 1900, 1100], "hours": 4}}, 4, [7000, 5000, 5000, 1000],
                        [3500, 2500, 2500, 500], hour_cost=30, overtime_hour_cost=40)
    assert r["value"] == pytest.approx(572000)
    r = production_plan({"A": {"demand": [30, 10], "hours": 1, "backlog_cost": 7}}, 2, [20, 20])
    assert r["value"] == pytest.approx(70)
    r = production_plan({"A": {"demand": [10, 50], "hours": 1}}, 2, [20, 20])
    assert r["status"] == "infeasible" and r["conflict"]


def test_roster_respects_rest_and_shows_shortages():
    shifts = {"M": (6, 14), "N": (22, 30)}
    r = roster(["a", "b"], 3, shifts, {(g, s): 1 for g in range(3) for s in "MN"}, max_shifts=2, time_limit=5)
    assert sum(r["shortages"].values()) == 2
    for days in r["roster"].values():
        assert ("N", "M") not in list(zip(days, days[1:]))


def test_routing_capacity_and_skips():
    D = [[0 if i == j else 10 for j in range(4)] for i in range(4)]
    assert routes(D, [0, 5, 5, 5], [10], seconds=1)["status"] == "no_solution"
    r = routes(D, [0, 5, 5, 5], [10], skip_penalty=500, seconds=1)
    assert len(r["skipped"]) == 1 and r["travel_cost"] == 30
