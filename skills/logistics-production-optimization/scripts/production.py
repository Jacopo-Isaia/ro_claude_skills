"""Multi-product, multi-period production plan: inventory, overtime, setups, backlog."""
import engine as en


def production_plan(products, periods, capacity, overtime_max=None, hour_cost=0.0,
                    overtime_hour_cost=0.0, storage_max=None, time_limit=60, gap=0.001):
    """
    products: {name: {
        'demand': [per period],            required
        'hours': hours per unit,           required
        'cost': variable cost excluding labour,        default 0
        'holding_cost': per unit and period,           default 0
        'initial_stock', 'min_final_stock':            default 0
        'setup_cost', 'setup_hours', 'min_lot':        default 0
        'backlog_cost': per unit and period; None = late delivery not allowed }}
    capacity: [regular hours per period]; overtime_max: [hours per period]
    Backlog left in the last period is allowed (and penalised).
    """
    T = range(periods)
    overtime_max = overtime_max or [0.0] * periods
    if overtime_hour_cost < hour_cost and any(overtime_max):
        raise ValueError("overtime must cost at least as much as a regular hour")
    for p, d in products.items():
        if len(d["demand"]) != periods:
            raise ValueError(f"{p}: {periods} demand values required")
    h = en.new_model()
    q, s, b, y, costs = {}, {}, {}, {}, []
    hours = {t: [] for t in T}
    for p, d in products.items():
        g = d.get
        has_setup = g("setup_cost", 0) or g("setup_hours", 0) or g("min_lot", 0)
        for t in T:
            q[p, t] = h.addVariable(name=f"make_{p}_{t+1}")
            s[p, t] = h.addVariable(name=f"stock_{p}_{t+1}",
                                    lb=g("min_final_stock", 0) if t == periods - 1 else 0)
            costs += [g("cost", 0) * q[p, t], g("holding_cost", 0) * s[p, t]]
            hours[t].append(d["hours"] * q[p, t])
            if g("backlog_cost") is not None:
                b[p, t] = h.addVariable(name=f"backlog_{p}_{t+1}")
                costs.append(g("backlog_cost") * b[p, t])
            if has_setup:
                y[p, t] = h.addBinary(name=f"setup_{p}_{t+1}")
                # Tight big-M: what the period can physically produce
                M = (capacity[t] + overtime_max[t]) / d["hours"] if d["hours"] else \
                    sum(d["demand"]) + g("min_final_stock", 0)
                M = max(M, g("min_lot", 0))
                h.addConstr(q[p, t] <= M * y[p, t], name=f"activate_{p}_{t+1}")
                if g("min_lot", 0):
                    h.addConstr(q[p, t] >= g("min_lot") * y[p, t], name=f"min_lot_{p}_{t+1}")
                costs.append(g("setup_cost", 0) * y[p, t])
                hours[t].append(g("setup_hours", 0) * y[p, t])
        for t in T:
            inflow = q[p, t] + (s[p, t-1] if t else 0)
            outflow = 1.0 * s[p, t]
            if (p, t) in b:
                inflow = inflow + b[p, t]
                if t:
                    outflow = outflow + b[p, t-1]
            rhs = d["demand"][t] - (g("initial_stock", 0) if t == 0 else 0)
            h.addConstr(inflow - outflow == rhs, name=f"balance_{p}_{t+1}")
    ot = {}
    for t in T:
        ot[t] = h.addVariable(ub=overtime_max[t], name=f"overtime_{t+1}")
        h.addConstr(en.total(hours[t]) - ot[t] <= capacity[t], name=f"hours_{t+1}")
        # all hours at the regular rate + premium on overtime hours
        costs += [hour_cost * o for o in hours[t]]
        costs.append((overtime_hour_cost - hour_cost) * ot[t])
        if storage_max is not None:
            h.addConstr(en.total(1.0 * s[p, t] for p in products) <= storage_max, name=f"storage_{t+1}")
    e = en.solve(h, en.total(costs), "min", time_limit, gap)
    e["model"] = h
    if e["value"] is None:
        if e["status"] == "infeasible":
            e["conflict"] = en.diagnose(h)
        return e
    v = lambda a: round(h.val(a), 4)
    e["plan"] = [{"product": p, "period": t+1, "demand": products[p]["demand"][t],
                  "make": v(q[p, t]), "stock": v(s[p, t]),
                  "backlog": v(b[p, t]) if (p, t) in b else 0.0,
                  "setup": round(h.val(y[p, t])) if (p, t) in y else None}
                 for p in products for t in T]
    e["hours"] = [{"period": t+1, "used": round(sum(h.val(o) for o in hours[t]), 4),
                   "available": capacity[t], "overtime": v(ot[t])} for t in T]
    return e


if __name__ == "__main__":
    # Four months, 4 hours per unit, overtime up to 50%: expected 572,000
    e = production_plan({"A": {"demand": [1500, 200, 1900, 1100], "hours": 4}}, 4,
                        [7000, 5000, 5000, 1000], [3500, 2500, 2500, 500],
                        hour_cost=30, overtime_hour_cost=40, storage_max=10000)
    print(e["status"], e["value"])
    for r in e["plan"] + e["hours"]:
        print(r)
