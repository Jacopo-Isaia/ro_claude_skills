"""Cash planning: credit lines, term loans, short-term investments."""
import engine as en


def cash_plan(flows, opening_cash=0.0, min_cash=0.0, credit_line=None, investments=(), loans=(), time_limit=60):
    """
    flows: [net operating flow per period] (receipts - payments)
    credit_line: {'limit': L, 'rate': i per period}; revolving, interest paid the following period
    investments/loans: [{'name', 'term': periods, 'rate': total over the term,
                         'min': 0, 'max': None, 'periods': [allowed, from 1] (optional)}]
    Principal and interest are paid at maturity. Investments maturing beyond the horizon are not offered.
    Loans maturing beyond the horizon: outstanding debt (with interest) is deducted from the final value.
    Objective: maximum closing cash net of debt.
    """
    T = len(flows)
    h = en.new_model()
    c = [h.addVariable(lb=min_cash, name=f"cash_{t+1}") for t in range(T)]
    f = [h.addVariable(ub=(credit_line or {}).get("limit", 0), name=f"credit_{t+1}") for t in range(T)]
    rate = (credit_line or {}).get("rate", 0)
    moves = {t: [] for t in range(T)}
    beyond, deals = [], []
    for kind, items in (("investment", investments), ("loan", loans)):
        s = 1.0 if kind == "loan" else -1.0
        for o in items:
            for t in range(T):
                if o.get("periods") and t + 1 not in o["periods"]:
                    continue
                end = t + o["term"]
                if kind == "investment" and end >= T:
                    continue
                v = h.addVariable(ub=en.INF if o.get("max") is None else o["max"], name=f"{o['name']}_{t+1}")
                if o.get("min", 0) > 0:
                    if o.get("max") is None:
                        raise ValueError(f"{o['name']}: a minimum also needs a 'max'")
                    y = h.addBinary(name=f"use_{o['name']}_{t+1}")
                    h.addConstr(v >= o["min"] * y, name=f"min_{o['name']}_{t+1}")
                    h.addConstr(v <= o["max"] * y, name=f"max_{o['name']}_{t+1}")
                moves[t].append(s * v)
                if end < T:
                    moves[end].append(-s * (1 + o["rate"]) * v)
                else:
                    beyond.append((1 + o["rate"]) * v)
                deals.append((kind, o["name"], t + 1, end + 1, v))
    for t in range(T):
        items = [1.0 * f[t], -1.0 * c[t]] + moves[t]
        if t:
            items += [1.0 * c[t-1], -(1 + rate) * f[t-1]]
        h.addConstr(en.total(items) == -flows[t] - (opening_cash if t == 0 else 0), name=f"balance_{t+1}")
    e = en.solve(h, en.total([1.0 * c[-1], -(1 + rate) * f[-1]] + [-1.0 * v for v in beyond]), "max", time_limit)
    e["model"] = h
    if e["value"] is None:
        if e["status"] == "infeasible":
            # the raw cash gap is easier to read than the generic diagnosis
            gap, cash = [], opening_cash
            for t in range(T):
                cash += flows[t]
                gap.append((t + 1, round(cash - min_cash, 2)))
            e["conflict"], e["cash_without_action_minus_minimum"] = en.diagnose(h), gap
        return e
    e["periods"] = [{"period": t+1, "flow": flows[t], "cash": round(h.val(c[t]), 2),
                     "credit": round(h.val(f[t]), 2)} for t in range(T)]
    e["deals"] = [{"type": a, "name": n, "period": t, "matures": s, "amount": round(h.val(v), 2)}
                  for a, n, t, s, v in deals if h.val(v) > 1e-6]
    return e


if __name__ == "__main__":
    e = cash_plan([-150, -100, 200, -200, 50, 300], credit_line={"limit": 100, "rate": .01},
                  investments=[{"name": "deposit", "term": 1, "rate": .003}],
                  loans=[{"name": "commercial_paper", "term": 3, "rate": .02, "periods": [1, 2, 3]}])
    print(e["status"], round(e["value"], 4))      # textbook case: 92.497 (thousands)
    print(e["periods"], e["deals"], sep="\n")
