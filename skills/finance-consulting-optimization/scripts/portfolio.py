"""Portfolio allocation: minimum variance / efficient frontier (QP) and CVaR with mandate rules (LP/MILP)."""
import numpy as np
import highspy
import engine as en


def _groups(h, w, groups):
    for n, (idx, lo, hi) in (groups or {}).items():
        h.addConstr(en.total(1.0 * w[i] for i in idx) >= lo, name=f"{n}_min")
        h.addConstr(en.total(1.0 * w[i] for i in idx) <= hi, name=f"{n}_max")


def min_variance(mu, cov, min_return=None, max_weight=1.0, min_weight=0.0, groups=None):
    """Weights >= min_weight, summing to 1. groups = {name: ([indices], min, max)}."""
    mu, cov = np.asarray(mu, float), np.asarray(cov, float)
    n = len(mu)
    if not np.allclose(cov, cov.T) or np.linalg.eigvalsh(cov)[0] < -1e-10:
        raise ValueError("covariance matrix is not symmetric or not positive semidefinite")
    h = en.new_model()
    w = [h.addVariable(lb=min_weight, ub=max_weight, name=f"w{i}") for i in range(n)]
    h.addConstr(en.total(1.0 * v for v in w) == 1, name="weights_sum")
    if min_return is not None:
        h.addConstr(en.total(float(mu[i]) * w[i] for i in range(n)) >= min_return, name="return")
    _groups(h, w, groups)
    k = 2 / max(cov.max(), 1e-12)            # scaling improves numerical stability
    start, ind, val = [], [], []
    for j in range(n):                       # lower triangle by columns; objective = 1/2 w'Qw
        start.append(len(ind))
        for i in range(j, n):
            ind.append(i)
            val.append(k * cov[i, j])
    h.passHessian(n, len(ind), int(highspy.HessianFormat.kTriangular), np.array(start, np.int32),
                  np.array(ind, np.int32), np.array(val, float))
    h.setMinimize()
    h.run()
    e = en.outcome(h)
    if e["value"] is None:
        return {"status": e["status"]}
    p = np.array(h.getSolution().col_value[:n])
    return {"status": e["status"], "weights": p, "return": float(mu @ p), "volatility": float(np.sqrt(p @ cov @ p))}


def frontier(mu, cov, points=10, **kw):
    """From minimum risk to the highest return the constraints allow."""
    base = min_variance(mu, cov, **kw)
    if "weights" not in base:
        return []
    h = en.new_model()
    w = [h.addVariable(lb=kw.get("min_weight", 0.0), ub=kw.get("max_weight", 1.0), name=f"w{i}")
         for i in range(len(mu))]
    h.addConstr(en.total(1.0 * v for v in w) == 1, name="sum")
    _groups(h, w, kw.get("groups"))
    top = en.solve(h, en.total(float(r) * v for r, v in zip(mu, w)), "max")["value"]
    return [min_variance(mu, cov, min_return=r, **kw)
            for r in np.linspace(base["return"], top - 1e-9, points)]


def min_cvar(scenarios, alpha=0.95, min_return=None, max_weight=1.0, groups=None,
             max_assets=None, min_weight_if_held=0.0, current=None, trading_cost=0.0, time_limit=60):
    """
    scenarios: S x n matrix of equally likely returns (historical or simulated).
    CVaR = average loss in the worst (1-alpha) of cases. Stays linear, so it supports a maximum number
    of assets, a minimum weight if held, and rebalancing costs relative to the 'current' weights.
    """
    R = np.asarray(scenarios, float)
    S, n = R.shape
    if S * (1 - alpha) < 5:
        print(f"WARNING: only {S*(1-alpha):.1f} scenarios in the tail; CVaR is unreliable")
    h = en.new_model()
    w = [h.addVariable(ub=max_weight, name=f"w{i}") for i in range(n)]
    t = h.addVariable(lb=-en.INF, name="VaR")
    u = [h.addVariable(name=f"u{s}") for s in range(S)]
    h.addConstr(en.total(1.0 * v for v in w) == 1, name="weights_sum")
    fees = []
    if current is not None:
        for i in range(n):
            d = h.addVariable(name=f"trade{i}")
            h.addConstr(d - w[i] >= -current[i], name=f"buy{i}")
            h.addConstr(d + w[i] >= current[i], name=f"sell{i}")
            fees.append(trading_cost * d)
    for s in range(S):
        h.addConstr(en.total([1.0 * u[s], 1.0 * t] + [float(R[s, i]) * w[i] for i in range(n)]
                             + [-1.0 * c for c in fees]) >= 0, name=f"scenario{s}")
    mu = R.mean(axis=0)
    if min_return is not None:
        h.addConstr(en.total([float(mu[i]) * w[i] for i in range(n)] + [-1.0 * c for c in fees])
                    >= min_return, name="return")
    _groups(h, w, groups)
    if max_assets or min_weight_if_held:
        y = [h.addBinary(name=f"y{i}") for i in range(n)]
        for i in range(n):
            h.addConstr(w[i] <= max_weight * y[i], name=f"held{i}")
            h.addConstr(w[i] >= min_weight_if_held * y[i], name=f"min_weight{i}")
        if max_assets:
            h.addConstr(en.total(1.0 * v for v in y) <= max_assets, name="max_assets")
    e = en.solve(h, en.total([1.0 * t] + [1 / ((1 - alpha) * S) * v for v in u]), "min", time_limit)
    if e["value"] is None:
        return {"status": e["status"], "conflict": en.diagnose(h) if e["status"] == "infeasible" else None}
    p = np.array([h.val(v) for v in w])
    net = R @ p - sum(h.val(c) for c in fees)
    return {"status": e["status"], "weights": p, "CVaR": e["value"], "return": float(net.mean()),
            "worst_scenario": float(net.min()), "gap": e["gap"]}


if __name__ == "__main__":
    # Two uncorrelated assets, sigma 10% and 20%: exact weights 0.8 / 0.2
    print(min_variance([.05, .08], [[.01, 0], [0, .04]]))
    for f in frontier([.05, .08], [[.01, 0], [0, .04]], 4):
        print(np.round(f["weights"], 3), round(f["return"], 4), round(f["volatility"], 4))
    rng = np.random.default_rng(1)
    R = rng.multivariate_normal([.004, .006, .008, .003], np.diag([.02, .04, .06, .01]) ** 2, 500)
    print(min_cvar(R, .95, min_return=.005, max_assets=3, min_weight_if_held=.05))
