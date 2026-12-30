"""Assigning consultants to projects: skills, hours per period, continuity, margin."""
import engine as en


def staffing(people, projects, periods, gap_cost=None, max_projects=2, max_people=None, time_limit=60):
    """
    people:   {name: {'cost': hourly, 'hours': [available per period], 'skills': {..}}}
    projects: {name: {'rate': hourly, 'hours': {skill: [required per period]}}}
    gap_cost: cost per uncovered hour (e.g. subcontracting, net of revenue); None = full coverage required
    max_projects: different projects per person over the horizon (avoids fragmentation)
    Revenue counts only for hours covered internally.
    """
    h = en.new_model()
    x, y, z, ob = {}, {}, {}, []
    for p, a in people.items():
        for j, b in projects.items():
            usable = [k for k in b["hours"] if k in a["skills"]]
            if not usable:
                continue
            y[p, j] = h.addBinary(name=f"{p}_on_{j}")
            for k in usable:
                for t in range(periods):
                    M = min(a["hours"][t], b["hours"][k][t])
                    if M > 0:
                        x[p, j, k, t] = h.addVariable(ub=M, name=f"hours_{p}_{j}_{k}_{t+1}")
                        h.addConstr(x[p, j, k, t] <= M * y[p, j], name=f"link_{p}_{j}_{k}_{t+1}")
                        ob.append((b["rate"] - a["cost"]) * x[p, j, k, t])
        for t in range(periods):
            v = [1.0 * x[q] for q in x if q[0] == p and q[3] == t]
            if v:
                h.addConstr(en.total(v) <= a["hours"][t], name=f"availability_{p}_{t+1}")
        v = [1.0 * y[q] for q in y if q[0] == p]
        if v:
            h.addConstr(en.total(v) <= max_projects, name=f"max_projects_{p}")
    for j, b in projects.items():
        v = [1.0 * y[q] for q in y if q[1] == j]
        if max_people and v:
            h.addConstr(en.total(v) <= max_people, name=f"max_people_{j}")
        for k, hours in b["hours"].items():
            for t in range(periods):
                z[j, k, t] = h.addVariable(ub=hours[t] if gap_cost is not None else 0, name=f"gap_{j}_{k}_{t+1}")
                h.addConstr(en.total([1.0 * z[j, k, t]] + [1.0 * x[q] for q in x if q[1:] == (j, k, t)]) == hours[t],
                            name=f"coverage_{j}_{k}_{t+1}")
                ob.append(-(gap_cost or 0) * z[j, k, t])
    e = en.solve(h, en.total(ob), "max", time_limit)
    if e["value"] is None:
        if e["status"] == "infeasible":
            e["conflict"] = en.diagnose(h)
        return e
    e["assignments"] = [{"person": p, "project": j, "skill": k, "period": t+1, "hours": round(h.val(v), 2)}
                        for (p, j, k, t), v in x.items() if h.val(v) > 1e-6]
    e["gaps"] = {(j, k, t+1): round(h.val(v), 2) for (j, k, t), v in z.items() if h.val(v) > 1e-6}
    e["utilisation"] = {p: round(sum(r["hours"] for r in e["assignments"] if r["person"] == p)
                                 / (sum(a["hours"]) or 1), 3) for p, a in people.items()}
    return e


if __name__ == "__main__":
    e = staffing({"Anna": {"cost": 60, "hours": [160, 160], "skills": {"data", "pm"}},
                  "Luke": {"cost": 45, "hours": [160, 120], "skills": {"data"}},
                  "Sara": {"cost": 80, "hours": [100, 160], "skills": {"pm", "finance"}}},
                 {"Bank": {"rate": 120, "hours": {"data": [150, 100], "finance": [80, 80]}},
                  "Retail": {"rate": 95, "hours": {"data": [80, 120], "pm": [40, 40]}}}, 2, gap_cost=90)
    print(e["status"], e["value"], e["gaps"], e["utilisation"])
