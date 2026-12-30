"""Distribution network: minimum-cost shipping and choice of which sites to open."""
import engine as en


def network(sites, customers, costs, single_source=False, shortage_cost=None, max_open=None,
            time_limit=60, gap=0.001):
    """
    sites:     {name: {'capacity': q, 'fixed_cost': f (default 0), 'open': True|False|None}}
               open=None -> the model decides (only if fixed_cost > 0 or max_open is given)
    customers: {name: demand}
    costs:     {(site, customer): unit cost}; a missing pair means the lane cannot be used
    single_source: each customer is served by one site only
    shortage_cost: cost per undelivered unit; None = all demand must be served
    """
    h = en.new_model()
    x, z, y, ob = {}, {}, {}, []
    free = {i: o.get("open") is None and (o.get("fixed_cost", 0) > 0 or max_open is not None)
            for i, o in sites.items()}
    for i, o in sites.items():
        if free[i]:
            y[i] = h.addBinary(name=f"open_{i}")
            ob.append(o.get("fixed_cost", 0) * y[i])
    committed = [i for i, o in sites.items() if not free[i] and o.get("open") is not False]
    fixed = sum(sites[i].get("fixed_cost", 0) for i in committed)
    for (i, j), c in costs.items():
        if i not in sites or j not in customers:
            raise ValueError(f"lane {(i, j)}: unknown site or customer")
        if sites[i].get("open") is False:
            continue
        D = customers[j]
        if single_source:
            b = h.addBinary(name=f"serves_{i}_{j}")
            x[i, j] = D * b
            if i in y:
                h.addConstr(b <= y[i], name=f"link_{i}_{j}")
        else:
            x[i, j] = 1.0 * h.addVariable(ub=D, name=f"flow_{i}_{j}")
            if i in y:   # one link per lane: far tighter relaxation than the capacity link alone
                h.addConstr(x[i, j] <= D * y[i], name=f"link_{i}_{j}")
        ob.append(c * x[i, j])
    for j, D in customers.items():
        arrivals = [x[k] for k in x if k[1] == j]
        if shortage_cost is not None:
            z[j] = h.addVariable(ub=D, name=f"shortage_{j}")
            ob.append(shortage_cost * z[j])
            arrivals.append(1.0 * z[j])
        if not arrivals:
            return {"status": "infeasible", "value": None, "conflict": f"customer {j} has no lanes"}
        h.addConstr(en.total(arrivals) == D, name=f"demand_{j}")
    for i, o in sites.items():
        shipped = [x[k] for k in x if k[0] == i]
        if shipped:
            if i in y:
                h.addConstr(en.total(shipped) - o["capacity"] * y[i] <= 0, name=f"capacity_{i}")
            else:
                h.addConstr(en.total(shipped) <= o["capacity"], name=f"capacity_{i}")
    if max_open is not None and y:
        h.addConstr(en.total(1.0 * b for b in y.values()) <= max_open - len(committed), name="max_open")
    e = en.solve(h, en.total(ob) + fixed, "min", time_limit, gap)
    e["model"] = h
    if e["value"] is None:
        if e["status"] == "infeasible":
            e["conflict"] = en.diagnose(h)
        return e
    e["open"] = [i for i in sites if i in committed or (i in y and h.val(y[i]) > .5)]
    e["flows"] = [{"from": i, "to": j, "quantity": round(h.val(f), 4), "cost": round(h.val(f) * costs[i, j], 4)}
                  for (i, j), f in x.items() if h.val(f) > 1e-6]
    e["shortages"] = {j: round(h.val(v), 4) for j, v in z.items() if h.val(v) > 1e-6}
    return e


if __name__ == "__main__":
    c = {("A", 1): 6, ("A", 2): 8, ("A", 3): 3, ("A", 4): 4, ("B", 1): 2, ("B", 2): 3, ("B", 3): 1,
         ("B", 4): 3, ("C", 1): 2, ("C", 2): 4, ("C", 3): 6, ("C", 4): 5}
    demand = {1: 10, 2: 60, 3: 30, 4: 40}
    e = network({"A": {"capacity": 50}, "B": {"capacity": 70}, "C": {"capacity": 20}}, demand, c)
    print(e["status"], e["value"], e["flows"])
    e = network({"A": {"capacity": 90, "fixed_cost": 100}, "B": {"capacity": 140, "fixed_cost": 150},
                 "C": {"capacity": 60, "fixed_cost": 60}}, demand, c)
    print(e["status"], e["value"], e["open"])
