"""Comparing options: scenarios, regret, sensitivity (tornado), conflicting objectives."""
import engine as en


def compare_scenarios(outcomes, probabilities=None):
    """
    outcomes: {option: {scenario: result}} with values to MAXIMISE (use a minus sign for costs)
    Returns expected value, worst case, maximum regret and the choice under each criterion.
    """
    sc = list(next(iter(outcomes.values())))
    if any(set(v) != set(sc) for v in outcomes.values()):
        raise ValueError("every option needs the same scenarios")
    if probabilities and abs(sum(probabilities.values()) - 1) > 1e-6:
        raise ValueError("probabilities must sum to 1")
    best = {s: max(v[s] for v in outcomes.values()) for s in sc}
    table = {a: {"expected": sum(probabilities[s] * v[s] for s in sc) if probabilities else None,
                 "worst": min(v.values()), "best": max(v.values()),
                 "max_regret": max(best[s] - v[s] for s in sc)} for a, v in outcomes.items()}
    choice = {"cautious (best worst case)": max(table, key=lambda a: table[a]["worst"]),
              "minimum regret": min(table, key=lambda a: table[a]["max_regret"])}
    out = {"table": table, "choice": choice}
    if probabilities:
        choice["expected value"] = max(table, key=lambda a: table[a]["expected"])
        # the most it could be worth paying to know the scenario in advance
        out["value_of_perfect_information"] = sum(probabilities[s] * best[s] for s in sc) - \
            max(t["expected"] for t in table.values())
    out["dominated"] = sorted({a for a in outcomes for b in outcomes if a != b
                               and all(outcomes[b][s] >= outcomes[a][s] for s in sc)
                               and any(outcomes[b][s] > outcomes[a][s] for s in sc)})
    return out


def tornado(function, base, ranges):
    """Vary one parameter at a time. ranges = {parameter: (low, high)}; sorted by impact.

    Does not see interactions between parameters: use combined scenarios for those.
    """
    z0 = function(**base)
    rows = []
    for p, (lo, hi) in ranges.items():
        a, b = function(**{**base, p: lo}), function(**{**base, p: hi})
        rows.append({"parameter": p, "low": a, "high": b, "swing": abs(b - a),
                     "changes_sign": min(a, b, z0) < 0 < max(a, b, z0)})
    return {"base": z0, "rows": sorted(rows, key=lambda r: -r["swing"])}


def pareto(build, points=8, time_limit=60):
    """
    Efficient trade-offs between two objectives to MAXIMISE, epsilon-constraint method.
    build() -> (h, z1, z2, read): a fresh model, two expressions, a function reading the solution.
    Also finds points a weighted sum can never reach when there are yes/no choices.
    """
    def lexicographic(first, min_z2=None):
        h, z1, z2, read = build()
        if min_z2 is not None:
            h.addConstr(z2 >= min_z2, name="epsilon")
        a, b = (z1, z2) if first == 1 else (z2, z1)
        e = en.solve(h, a, "max", time_limit, 1e-6)
        if e["value"] is None:
            return None
        h.addConstr(a >= e["value"] - 1e-6 * max(1, abs(e["value"])), name="fix_first")
        if en.solve(h, b, "max", time_limit, 1e-6)["value"] is None:
            return None
        return {"z1": round(h.val(z1), 6), "z2": round(h.val(z2), 6), "solution": read()}

    A, B = lexicographic(1), lexicographic(2)
    if A is None or B is None:
        return []
    out = [A]
    steps = [lexicographic(1, A["z2"] + (B["z2"] - A["z2"]) * k / (points - 1)) for k in range(1, points - 1)]
    for r in steps + [B]:
        if r and all((r["z1"], r["z2"]) != (o["z1"], o["z2"]) for o in out):
            out.append(r)
    return out


if __name__ == "__main__":
    print(compare_scenarios({"Build": {"high": 200, "low": -60}, "Lease": {"high": 120, "low": 10},
                             "Wait": {"high": 40, "low": 5}}, {"high": .5, "low": .5}))
    print(tornado(lambda price, volume, cost: (price - cost) * volume - 400,
                  dict(price=10, volume=100, cost=5), dict(price=(9, 11), volume=(70, 120), cost=(4.5, 6))))
    value, esg, cost = [10, 8, 6, 4], [1, 3, 5, 6], [5, 4, 3, 3]

    def build():
        h = en.new_model()
        x = [h.addBinary(name=f"p{i}") for i in range(4)]
        h.addConstr(en.total(c * v for c, v in zip(cost, x)) <= 8, name="budget")
        return h, en.total(a * v for a, v in zip(value, x)), en.total(a * v for a, v in zip(esg, x)), \
            lambda: [i for i, v in enumerate(x) if h.val(v) > .5]
    print(pareto(build))
