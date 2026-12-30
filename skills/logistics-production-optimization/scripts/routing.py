"""Delivery routes (VRP) with OR-Tools: capacity, time windows, route duration, optional customers."""
from ortools.constraint_solver import pywrapcp, routing_enums_pb2


def routes(costs, demands, capacities, times=None, windows=None, service=None, max_duration=None,
           vehicle_fixed_cost=0, skip_penalty=None, depot=0, seconds=10):
    """
    costs:      N x N matrix (integers: metres or cents; scale decimals first)
    demands:    [0, q1, ...]   capacities: [per vehicle]
    times:      N x N matrix in minutes; required with windows or max_duration
    windows:    [(opens, closes)] in minutes from midnight, per node (depot included)
    service:    [unloading minutes per node]
    skip_penalty: if given, a customer may be skipped by paying the penalty
    This is a HEURISTIC: good solution, optimality NOT proven. Compare with the current routes.
    """
    N, K = len(costs), len(capacities)
    if (windows or max_duration) and times is None:
        raise ValueError("travel times are required")
    for mtx in (costs, times or []):
        if any(v != int(v) for row in mtx for v in row):
            raise ValueError("use integers: scale and round first")
    man = pywrapcp.RoutingIndexManager(N, K, depot)
    r = pywrapcp.RoutingModel(man)
    node = man.IndexToNode
    cb = r.RegisterTransitCallback(lambda a, b: int(costs[node(a)][node(b)]))
    r.SetArcCostEvaluatorOfAllVehicles(cb)
    r.SetFixedCostOfAllVehicles(int(vehicle_fixed_cost))
    dq = r.RegisterUnaryTransitCallback(lambda a: int(demands[node(a)]))
    r.AddDimensionWithVehicleCapacity(dq, 0, [int(c) for c in capacities], True, "load")
    serv = service or [0] * N
    dim = None
    if times is not None:
        tb = r.RegisterTransitCallback(lambda a, b: int(times[node(a)][node(b)] + serv[node(a)]))
        H = int(max(w[1] for w in windows) if windows else (max_duration or 24 * 60))
        r.AddDimension(tb, H, H, False, "time")
        dim = r.GetDimensionOrDie("time")
        if windows:
            for i in range(N):
                if i != depot:
                    dim.CumulVar(man.NodeToIndex(i)).SetRange(*map(int, windows[i]))
        for k in range(K):
            if windows:
                dim.CumulVar(r.Start(k)).SetRange(*map(int, windows[depot]))
                dim.CumulVar(r.End(k)).SetRange(*map(int, windows[depot]))
            if max_duration:
                dim.SetSpanUpperBoundForVehicle(int(max_duration), k)
            r.AddVariableMinimizedByFinalizer(dim.CumulVar(r.End(k)))
            r.AddVariableMaximizedByFinalizer(dim.CumulVar(r.Start(k)))
    if skip_penalty is not None:
        for i in range(N):
            if i != depot:
                r.AddDisjunction([man.NodeToIndex(i)], int(skip_penalty))
    par = pywrapcp.DefaultRoutingSearchParameters()
    par.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PARALLEL_CHEAPEST_INSERTION
    par.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    par.time_limit.FromSeconds(int(seconds))
    sol = r.SolveWithParameters(par)
    if sol is None:
        return {"status": "no_solution",
                "note": "retry with skip_penalty to see which customers do not fit"}
    out, seen = [], {depot}
    for k in range(K):
        i, stops, clock, cost = r.Start(k), [], [], 0
        while True:
            stops.append(node(i))
            if dim:
                clock.append(sol.Min(dim.CumulVar(i)))
            if r.IsEnd(i):
                break
            j = sol.Value(r.NextVar(i))
            cost += int(costs[node(i)][node(j)])
            i = j
        if len(stops) > 2:
            seen |= set(stops)
            out.append({"vehicle": k, "stops": stops, "times": clock or None, "cost": cost,
                        "load": sum(demands[t] for t in stops[:-1]), "capacity": capacities[k]})
    return {"status": "feasible", "travel_cost": sum(g["cost"] for g in out),
            "vehicles_used": len(out), "routes": out, "skipped": sorted(set(range(N)) - seen)}


if __name__ == "__main__":
    import math
    pt = [(0, 0), (0, 10), (3, 12), (10, 0), (12, 3), (-8, -6), (-10, -4)]
    D = [[round(100 * math.dist(a, b)) for b in pt] for a in pt]
    T = [[round(3 * math.dist(a, b)) for b in pt] for a in pt]
    print(routes(D, [0, 4, 4, 5, 5, 3, 3], [10, 10, 10], T,
                 windows=[(480, 1080)] + [(480, 720)] * 6, service=[0] + [15] * 6, seconds=2))
