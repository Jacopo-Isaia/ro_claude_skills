"""Sequencing jobs on machines (job shop / flow shop / single machine) with CP-SAT."""
from ortools.sat.python import cp_model


def schedule(jobs, objective="makespan", setup=None, downtime=None, time_limit=30):
    """
    jobs: {name: {'steps': [(machine, duration) or ([alternative machines], duration)],
                  'due': t (optional), 'weight': 1, 'release': 0, 'family': f (optional)}}
    Integer durations, all in the same unit.
    objective: 'makespan' | 'tardiness' (weighted sum of delays) | 'late_jobs'
    setup:     {(family_a, family_b): duration} between consecutive jobs on the same machine
    downtime:  {machine: [(start, end)]} maintenance windows
    """
    mod = cp_model.CpModel()
    downtime, setup = downtime or {}, setup or {}
    H = (max([d.get("release", 0) for d in jobs.values()] or [0])
         + sum(f[1] for d in jobs.values() for f in d["steps"])
         + sum(b - a for l in downtime.values() for a, b in l)
         + max([b for l in downtime.values() for _, b in l] or [0])
         + max(setup.values(), default=0) * sum(len(d["steps"]) for d in jobs.values()))
    on_machine, steps, end = {}, {}, {}
    for n, d in jobs.items():
        prev = d.get("release", 0)
        for k, (ms, dur) in enumerate(d["steps"]):
            ms = [ms] if isinstance(ms, (str, int)) else list(ms)
            s, e = mod.new_int_var(0, H, f"s{n}{k}"), mod.new_int_var(0, H, f"e{n}{k}")
            mod.add(e == s + dur)
            mod.add(s >= prev)
            choice = {}
            for q in ms:
                b = mod.new_bool_var(f"{n}{k}{q}")
                iv = mod.new_optional_interval_var(s, dur, e, b, f"i{n}{k}{q}")
                on_machine.setdefault(q, []).append((n, s, e, b, iv))
                choice[q] = b
            mod.add_exactly_one(choice.values())
            steps[n, k] = (s, e, choice)
            prev = e
        end[n] = prev
    for q, l in on_machine.items():
        blocks = [mod.new_fixed_size_interval_var(a, b - a, f"down{q}{a}") for a, b in downtime.get(q, [])]
        mod.add_no_overlap([i[4] for i in l] + blocks)
        if setup:
            for a in range(len(l)):
                for c in range(a + 1, len(l)):
                    A, B = l[a], l[c]
                    fa, fb = jobs[A[0]].get("family"), jobs[B[0]].get("family")
                    first = mod.new_bool_var("")
                    mod.add(B[1] >= A[2] + setup.get((fa, fb), 0)).only_enforce_if(first, A[3], B[3])
                    mod.add(A[1] >= B[2] + setup.get((fb, fa), 0)).only_enforce_if(~first, A[3], B[3])
    mk = mod.new_int_var(0, H, "makespan")
    mod.add_max_equality(mk, list(end.values()))
    delay = {}
    for n, d in jobs.items():
        if d.get("due") is not None:
            delay[n] = mod.new_int_var(0, H, f"delay{n}")
            mod.add(delay[n] >= end[n] - d["due"])
    if objective == "makespan":
        mod.minimize(mk)
    elif not delay:
        raise ValueError("due dates are required")
    elif objective == "tardiness":
        mod.minimize(sum(jobs[n].get("weight", 1) * v for n, v in delay.items()))
    elif objective == "late_jobs":
        late = []
        for n in delay:
            b = mod.new_bool_var(f"late{n}")
            mod.add(end[n] <= jobs[n]["due"]).only_enforce_if(~b)
            late.append(jobs[n].get("weight", 1) * b)
        mod.minimize(sum(late))
    else:
        raise ValueError(f"unknown objective: {objective}")
    sol = cp_model.CpSolver()
    sol.parameters.max_time_in_seconds = time_limit
    st = sol.solve(mod)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {"status": sol.status_name(st).lower()}
    rows = [{"job": n, "step": k + 1, "machine": next(q for q, b in c.items() if sol.value(b)),
             "start": sol.value(s), "end": sol.value(e)} for (n, k), (s, e, c) in steps.items()]
    return {"status": "optimal" if st == cp_model.OPTIMAL else "feasible",
            "value": sol.objective_value, "bound": sol.best_objective_bound,
            "makespan": max(sol.value(f) for f in end.values()),
            "delays": {n: max(0, sol.value(end[n]) - jobs[n]["due"]) for n in delay},
            "schedule": sorted(rows, key=lambda r: (str(r["machine"]), r["start"]))}


FT06 = ["2 1 0 3 1 6 3 7 5 3 4 6", "1 8 2 5 4 10 5 10 0 10 3 4", "2 5 3 4 5 8 0 9 1 1 4 7",
        "1 5 0 5 2 5 3 3 4 8 5 9", "2 9 1 3 4 5 5 4 0 3 3 1", "1 3 3 3 5 9 0 10 4 4 2 1"]


def ft06():
    """Classic 6x6 benchmark instance (Fisher and Thompson), known optimum 55."""
    jobs = {}
    for i, r in enumerate(FT06):
        v = list(map(int, r.split()))
        jobs[f"J{i+1}"] = {"steps": list(zip(v[::2], v[1::2]))}
    return jobs


if __name__ == "__main__":
    e = schedule(ft06())
    print(e["status"], e["makespan"])
