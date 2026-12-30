"""Project/investment selection with multi-year budgets, dependencies and exclusions."""
import engine as en


def npv(flows, rate):
    """Net present value; flows[0] is today (not discounted)."""
    return sum(f / (1 + rate) ** t for t, f in enumerate(flows))


def select(projects, resources, requires=(), exclusive=(), group_min=None, mandatory=(),
           carry_over=None, time_limit=60):
    """
    projects:  {name: {'value': NPV, 'use': {resource: amount}, 'divisible': False}}
    resources: {resource: available}, e.g. {'budget_2027': 500, 'budget_2028': 300, 'fte': 12}
    requires:  [(a, b)]  a can be done only if b is done
    exclusive: [{a, b, c}]  at most one
    group_min: {group_name: ({projects}, minimum)}
    carry_over: [(r1, r2)] what is left of r1 moves to r2 (e.g. budget from one year to the next)
    NOTE: 'value' must already include the outlays (net NPV); 'use' only drives the limits.
    """
    unknown = {r for p in projects.values() for r in p["use"]} - set(resources)
    if unknown:
        raise ValueError(f"resources without an available amount: {unknown}")
    h = en.new_model()
    x = {p: (h.addVariable(ub=1, name=p) if d.get("divisible") else h.addBinary(name=p))
         for p, d in projects.items()}
    carried = {k: h.addVariable(name=f"carry_{k[0]}_{k[1]}") for k in (carry_over or [])}
    for r, available in resources.items():
        uses = [d["use"][r] * x[p] for p, d in projects.items() if d["use"].get(r)]
        uses += [1.0 * v for (a, b), v in carried.items() if a == r]
        uses += [-1.0 * v for (a, b), v in carried.items() if b == r]
        if uses:
            h.addConstr(en.total(uses) <= available, name=r)
    for a, b in requires:
        h.addConstr(x[a] <= x[b], name=f"{a}_requires_{b}")
    for g in exclusive:
        g = sorted(g)
        if any(projects[p].get("divisible") for p in g):
            raise ValueError("exclusive projects cannot be divisible")
        h.addConstr(en.total(1.0 * x[p] for p in g) <= 1, name="exclusive_" + "_".join(g))
    for n, (g, k) in (group_min or {}).items():
        h.addConstr(en.total(1.0 * x[p] for p in g) >= k, name=f"minimum_{n}")
    for p in mandatory:
        h.addConstr(1.0 * x[p] >= 1, name=f"mandatory_{p}")
    e = en.solve(h, en.total(d["value"] * x[p] for p, d in projects.items()), "max", time_limit, 0.0)
    e["model"] = h
    if e["value"] is None:
        if e["status"] == "infeasible":
            e["conflict"] = en.diagnose(h)
        return e
    e["selected"] = {p: round(h.val(v), 4) for p, v in x.items() if h.val(v) > 1e-6}
    e["rejected"] = [p for p in x if p not in e["selected"]]
    e["use"] = {r: {"used": round(sum(projects[p]["use"].get(r, 0) * q for p, q in e["selected"].items()), 4),
                    "available": available} for r, available in resources.items()}
    return e


def resource_value(projects, resources, resource, increments, **kw):
    """What more (or less) of a resource is worth: full re-solve, valid with yes/no choices."""
    return en.what_if(lambda d: select(projects, {**resources, resource: resources[resource] + d}, **kw), increments)


if __name__ == "__main__":
    P = {"CRM": {"value": 120, "use": {"y27": 60, "y28": 20, "fte": 3}},
         "ERP": {"value": 260, "use": {"y27": 110, "y28": 90, "fte": 6}},
         "BI": {"value": 90, "use": {"y27": 30, "y28": 10, "fte": 2}},
         "Export": {"value": 150, "use": {"y27": 40, "y28": 70, "fte": 3}},
         "Lean": {"value": 70, "use": {"y27": 20, "y28": 10, "fte": 2}}}
    R = {"y27": 180, "y28": 130, "fte": 11}
    e = select(P, R, requires=[("BI", "ERP")])
    print(e["status"], e["value"], e["selected"], e["use"])
    print(resource_value(P, R, "y27", [0, 20, 40, 60], requires=[("BI", "ERP")]))
