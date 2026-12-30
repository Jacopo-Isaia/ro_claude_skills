"""One-dimensional cutting stock (bars, rolls, boards) solved by column generation."""
import math
import engine as en


def cutting(length, pieces, kerf=0.0, time_limit=60):
    """
    pieces: {piece_length: quantity}; kerf = material lost at each cut.
    Each piece uses (l + kerf) and the bar counts as (L + kerf), so no kerf is charged after the last piece.
    Returns the patterns and a lower bound: if bars == lower_bound, optimality is proven.
    """
    sizes = sorted(pieces, reverse=True)
    if any(l > length + 1e-9 for l in sizes):
        raise ValueError("a piece is longer than the bar")
    C, w = length + kerf, [l + kerf for l in sizes]
    n = range(len(sizes))
    d = [pieces[l] for l in sizes]
    patterns = [[math.floor(C / w[i] + 1e-9) if i == j else 0 for i in n] for j in n]

    def master(integer):
        h = en.new_model()
        z = [(h.addIntegral if integer else h.addVariable)(name=f"pattern_{k}") for k in range(len(patterns))]
        for i in n:
            h.addConstr(en.total(p[i] * z[k] for k, p in enumerate(patterns) if p[i]) >= d[i],
                        name=f"piece_{sizes[i]}")
        e = en.solve(h, en.total(1.0 * v for v in z), "min", time_limit, 0.0)
        return h, z, e

    lb = 0
    for _ in range(1000):
        h, z, e = master(False)
        price = list(h.getSolution().row_dual)
        k = en.new_model()                  # subproblem: knapsack with shadow prices as values
        a = [k.addIntegral(lb=0, ub=math.floor(C / w[i] + 1e-9), name=f"a{i}") for i in n]
        k.addConstr(en.total(w[i] * a[i] for i in n) <= C, name="bar")
        ek = en.solve(k, en.total(price[i] * a[i] for i in n), "max", time_limit, 0.0)
        lb = math.ceil(e["value"] - 1e-6)
        if ek["value"] <= 1 + 1e-7:
            break
        patterns.append([round(k.val(v)) for v in a])
    h, z, e = master(True)
    used = []
    for q, p in zip((round(h.val(v)) for v in z), patterns):
        if q:
            occupied = sum(p[i] * w[i] for i in n) - kerf
            used.append({"bars": q, "pattern": {sizes[i]: p[i] for i in n if p[i]},
                         "waste_per_bar": round(max(0.0, length - occupied), 6)})
    bars = sum(u["bars"] for u in used)
    net = sum(l * q for l, q in pieces.items())
    return {"status": "optimal" if bars == lb else "feasible", "bars": bars, "lower_bound": lb,
            "patterns": used, "yield": net / (bars * length)}


if __name__ == "__main__":
    # Classic textbook case: bar of 100, known optimum 453
    print(cutting(100, {45: 97, 36: 610, 31: 395, 14: 211}))
