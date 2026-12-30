"""Staff rostering with OR-Tools CP-SAT: coverage, rest, requests, fairness."""
from ortools.sat.python import cp_model


def roster(people, days, shifts, requirement, min_rest_hours=11, max_consecutive=6,
           max_shifts=None, min_shifts=None, unavailable=(), preferences=None, skills=None,
           holidays=(), shortage_penalty=1000, fairness_penalty=5, time_limit=30):
    """
    people:      list of names;  days: number of days (indexed from 0)
    shifts:      {shift: (start_hour, end_hour)}; write nights as (22, 30) = until 6 am the next day
    requirement: {(day, shift): headcount} or {(day, shift, skill): headcount}
    skills:      {person: set of skills}
    unavailable: set of (person, day) or (person, day, shift) - hard constraint
    preferences: {(person, day, shift): points}; positive = wanted, negative = unwanted
    max_shifts/min_shifts: per person over the horizon (integer or {person: integer})
    Coverage is a soft constraint: when staff is short, the result shows WHERE.
    NB: 11 hours and 6 days are starting values; check the law and contract that apply.
    """
    mod = cp_model.CpModel()
    G, S = range(days), list(shifts)
    x = {(p, g, s): mod.new_bool_var(f"{p}_{g}_{s}") for p in people for g in G for s in S}
    ob = []
    lim = lambda v, p: v.get(p) if isinstance(v, dict) else v
    for p in people:
        for g in G:
            mod.add_at_most_one(x[p, g, s] for s in S)
            if g + 1 < days:
                for a in S:
                    for b in S:
                        if 24 + shifts[b][0] - shifts[a][1] < min_rest_hours:
                            mod.add_bool_or(~x[p, g, a], ~x[p, g+1, b])
        for g in range(days - max_consecutive):
            mod.add(sum(x[p, k, s] for k in range(g, g + max_consecutive + 1) for s in S) <= max_consecutive)
        tot = sum(x[p, g, s] for g in G for s in S)
        if lim(max_shifts, p) is not None:
            mod.add(tot <= lim(max_shifts, p))
        if lim(min_shifts, p) is not None:
            mod.add(tot >= lim(min_shifts, p))
    for u in unavailable:
        for s in (S if len(u) == 2 else [u[2]]):
            mod.add(x[u[0], u[1], s] == 0)
    short = {}
    for key, n in requirement.items():
        g, s = key[:2]
        who = [p for p in people if len(key) == 2 or key[2] in (skills or {}).get(p, ())]
        short[key] = mod.new_int_var(0, n, f"short_{key}")
        mod.add(sum(x[p, g, s] for p in who) + short[key] >= n)
        ob.append(shortage_penalty * short[key])
    for (p, g, s), points in (preferences or {}).items():
        ob.append(-int(points) * x[p, g, s])

    def fairness(days_, name):
        hi, lo = mod.new_int_var(0, days, "hi" + name), mod.new_int_var(0, days, "lo" + name)
        for p in people:
            t = sum(x[p, g, s] for g in days_ for s in S)
            mod.add(t <= hi)
            mod.add(t >= lo)
        ob.append(fairness_penalty * (hi - lo))
    fairness(G, "all")
    if holidays:
        fairness(holidays, "hol")
    ob += list(x.values())                 # avoids pointless shifts beyond the requirement
    mod.minimize(sum(ob))
    sol = cp_model.CpSolver()
    sol.parameters.max_time_in_seconds = time_limit
    st = sol.solve(mod)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {"status": sol.status_name(st).lower(),
                "note": "conflict between min_shifts, unavailability and rest rules: coverage is already soft"}
    return {"status": "optimal" if st == cp_model.OPTIMAL else "feasible",
            "value": sol.objective_value, "bound": sol.best_objective_bound,
            "roster": {p: [next((s for s in S if sol.value(x[p, g, s])), "-") for g in G] for p in people},
            "shortages": {k: sol.value(v) for k, v in short.items() if sol.value(v)},
            "workload": {p: sum(sol.value(x[p, g, s]) for g in G for s in S) for p in people}}


if __name__ == "__main__":
    P = ["Anna", "Ben", "Carla", "David", "Elena", "Frank"]
    need = {(g, s): 1 for g in range(7) for s in "MAN"}          # Morning, Afternoon, Night
    need.update({(g, "M"): 2 for g in range(5)})
    e = roster(P, 7, {"M": (6, 14), "A": (14, 22), "N": (22, 30)}, need, max_shifts=5,
               unavailable={("Anna", 0), ("Ben", 3, "N")}, holidays=[5, 6], time_limit=10)
    print(e["status"], e["shortages"], e["workload"])
    for p, r in e["roster"].items():
        print(f"{p:6}", " ".join(r))
