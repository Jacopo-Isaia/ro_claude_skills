"""Shared helpers: solving, infeasibility diagnosis, shadow prices, what-if analysis.

Typical use:
    import engine as en
    h = en.new_model()
    x = h.addVariable(lb=0, name="x")          # continuous
    y = h.addBinary(name="open")               # 0/1
    k = h.addIntegral(lb=0, name="trucks")     # integer
    h.addConstr(2*x + 3*k <= 100, name="machine_hours")
    result = en.solve(h, 5*x - 40*y, "max")    # applies time limit and gap
    h.val(x)                                   # value in the solution
ALWAYS name constraints: diagnosis and shadow prices use the names in their reports.
"""
import highspy

INF = highspy.kHighsInf
TOL = 1e-6


def new_model():
    h = highspy.Highs()
    h.silent()
    return h


def total(terms):
    """Sum of expressions; faster than sum() on long lists."""
    return highspy.Highs.qsum(list(terms))


def solve(h, objective, sense="min", time_limit=60, gap=0.001):
    """Solve and return {'status', 'value', 'gap', 'bound'}.

    status: 'optimal'  -> proven within the requested gap
            'feasible' -> valid solution, but time ran out (check 'gap')
            'infeasible' | 'unbounded' | 'no_solution'
    """
    if sense not in ("min", "max"):
        raise ValueError("sense must be 'min' or 'max'")
    h.setOptionValue("time_limit", float(time_limit))
    h.setOptionValue("mip_rel_gap", float(gap))
    (h.minimize if sense == "min" else h.maximize)(objective)
    return outcome(h)


def outcome(h):
    S = highspy.HighsModelStatus
    st = h.getModelStatus()
    if st == S.kUnboundedOrInfeasible:      # presolve cannot tell which: rerun without it
        h.setOptionValue("presolve", "off")
        h.run()
        st = h.getModelStatus()
        h.setOptionValue("presolve", "choose")
    empty = {"value": None, "gap": None, "bound": None}
    if st == S.kInfeasible:
        return {"status": "infeasible", **empty}
    if st in (S.kUnbounded, S.kUnboundedOrInfeasible):
        return {"status": "unbounded", **empty}
    info = h.getInfo()
    if info.primal_solution_status != 2:    # 2 = a feasible solution is available
        return {"status": "no_solution", **empty}
    integer = _is_integer(h.getLp())
    return {"status": "optimal" if st == S.kOptimal else "feasible",
            "value": info.objective_function_value,
            "gap": info.mip_gap if integer else 0.0,
            "bound": info.mip_dual_bound if integer else info.objective_function_value}


def _is_integer(lp):
    return any(t != highspy.HighsVarType.kContinuous for t in lp.integrality_)


def _row_names(lp):
    n = list(lp.row_names_)
    return [n[i] if i < len(n) and n[i] else f"constraint_{i}" for i in range(lp.num_row_)]


def diagnose(h, weights=None, time_limit=60):
    """For an infeasible model: which constraints to relax, and by how much, to make it feasible.

    Minimises total violation relative to each right-hand side.
    `weights` = {constraint_name: weight}: a high weight marks a constraint that must not move.
    This is ONE minimal repair, not the only one: other combinations may exist.
    Bounds on single variables (lb/ub) are NOT relaxed.
    Returns [(constraint, violation, 'increase'|'decrease' the limit)], [] if already feasible,
    None if the conflict lies in the variable bounds.
    """
    weights = weights or {}
    lp = h.getLp()
    names = _row_names(lp)
    lower, upper = list(lp.row_lower_), list(lp.row_upper_)
    e = new_model()
    e.passModel(lp)
    e.setOptionValue("time_limit", float(time_limit))
    e.setMinimize()
    e.changeObjectiveOffset(0.0)
    for j in range(lp.num_col_):
        e.changeColCost(j, 0.0)
    slacks = []
    for i in range(lp.num_row_):
        for limit, sign, action in ((lower[i], 1.0, "decrease"), (upper[i], -1.0, "increase")):
            if abs(limit) < INF:
                cost = weights.get(names[i], 1.0) / max(1.0, abs(limit))
                e.addCol(cost, 0.0, INF, 1, [i], [sign])
                slacks.append((lp.num_col_ + len(slacks), names[i], action))
    e.run()
    if e.getInfo().primal_solution_status != 2:
        return None
    val = list(e.getSolution().col_value)
    return [(n, round(val[j], 6), a) for j, n, a in slacks if val[j] > TOL]


def shadow_prices(h):
    """After solving: the value of one extra unit of each constraint's right-hand side.

    price = change in the objective for +1 on the limit (holds for both min and max).
    Integer variables are fixed at their current value, so the price is then only LOCAL:
    confirm with what_if before deciding.
    from/to = range of the right-hand side over which the price stays valid.
    """
    lp = h.getLp()
    integer = _is_integer(lp)
    r = h
    if integer:
        val = list(h.getSolution().col_value)
        r = new_model()
        r.passModel(lp)
        for j, t in enumerate(lp.integrality_):
            if t != highspy.HighsVarType.kContinuous:
                v = float(round(val[j]))
                r.changeColIntegrality(j, highspy.HighsVarType.kContinuous)
                r.changeColBounds(j, v, v)
        r.run()
    s = r.getSolution()
    rg = r.getRanging()
    rg = rg[1] if isinstance(rg, tuple) else rg
    out = []
    for i, name in enumerate(_row_names(lp)):
        act, lo, up = s.row_value[i], lp.row_lower_[i], lp.row_upper_[i]
        row = {"constraint": name, "used": round(act, 6), "limit": up if abs(up) < INF else lo,
               "binding": min(abs(act - lo), abs(act - up)) < 1e-5,
               "price": round(s.row_dual[i], 6), "local": integer}
        if abs(row["price"]) > TOL:
            row["from"], row["to"] = rg.row_bound_dn.value_[i], rg.row_bound_up.value_[i]
        out.append(row)
    return out


def what_if(build_and_solve, values):
    """Re-solve the model for each parameter value. Reliable with integer variables too.

    build_and_solve(v) -> dict with at least 'status' and 'value'.
    """
    base, rows = None, []
    for v in values:
        e = build_and_solve(v)
        z = e.get("value")
        if base is None and z is not None:
            base = z
        rows.append({"parameter": v, "status": e["status"], "value": z,
                     "delta": None if z is None else z - base})
    return rows


if __name__ == "__main__":
    # Blending: expected minimum 4.8333 with x=5, y=6.667
    h = new_model()
    x, y = h.addVariable(name="S1"), h.addVariable(name="S2")
    h.addConstr(.8*x + .6*y >= 2.8, name="vitamin_B1")
    h.addConstr(x + .6*y >= 9, name="vitamin_B2")
    h.addConstr(.8*x + .9*y >= 10, name="vitamin_B6")
    print(solve(h, .5*x + .35*y), h.val(x), h.val(y))
    for p in shadow_prices(h):
        print(p)
    h.addConstr(x + y <= 8, name="max_weight")
    print(solve(h, .5*x + .35*y), diagnose(h))
