# Choosing a model: logistics and production

Contents: Production · Distribution · Staff · Routes · Cutting and loading · Machines · Assignment and coverage · Networks · Manageable sizes

Notation: `x` quantity, `y` yes/no choice, `d` demand, `c` cost, `C` capacity.

## Production
**Product mix.** Max Σ margin·x, with Σ usage·x ≤ availability for each resource. Use the contribution margin, not revenue or a full cost that includes fixed overheads. Integer quantities only when small: 3 presses yes, 12,480 screws no.

**Blending.** Min cost with minimum and maximum contents. A percentage of the total is written linearly: `Σ a·x ≥ p·Σ x`, with no division.
*Example:* two substances at €0.50 and €0.35 per 100 g with three vitamin minimums → 500 g and 667 g, cost €4.83.

**Multi-period plan** (`production.py`). Opening stock + production = demand + closing stock. Without a minimum closing stock the model empties the warehouse in the last period: ask how much must remain.

**Make or buy.** One quantity per source, plus a yes/no variable if the choice is exclusive or has a fixed cost.

**Product made of several parts.** Finished units are the minimum across the parts: max `z` with `z ≤ parts_k` for every part.

## Distribution
**Transportation.** Supplies, demands, cost per lane. With integer data the solution is already integer: no integer variables needed.

**Opening sites** (`network.py`). Fixed cost per site plus transport. To assess a closure set `open=False` and compare. Fixed costs and flows must cover the same period (both annual or both monthly): this is the most common mistake.

**Service level.** Exclude lanes beyond the allowed distance: just leave them out of `costs`.

**Minimise the longest distance** (urgent services): min `z` with `z ≥` each customer's distance from its site.

**Several levels** (plant → hub → customer): at each intermediate node inflow = outflow; one variable per arc.

## Staff
**Named rosters** (`shifts.py`). Beyond 50-60 people over a month, split by department or week.

**Only headcount per time slot:** integer variables per shift type and coverage of each slot. Much faster; do this first when sizing the team.

## Routes
**Routes** (`routing.py`). Travelling salesman = a single vehicle. Integer costs (metres, cents). Time windows need distances **and** times. Mixed fleet: pass different capacities. Several depots, paired pickups and deliveries, or multiple trips per vehicle require extending the script.

**Shortest path** between two points: Dijkstra; with negative costs Bellman-Ford. `scipy.sparse.csgraph` is enough.

## Cutting and loading
**One-dimensional cutting** (`cutting.py`). If `bars == lower_bound` optimality is proven. The script produces at least what is required: extra pieces are waste or stock. Two dimensions (sheets) need another model.

**How many vehicles or boxes** (bin packing): the same as cutting, with weight in place of length.

**What to load in limited space** (knapsack): max value with weight and volume ≤ capacity. "Best value/weight ratio first" is a good start, not the optimum.

## Machines
**Scheduling** (`scheduling.py`). Choose the objective with the user: finishing everything sooner, less total delay or fewer late orders lead to different sequences. For sequence-dependent setups pass `setup` by family.

**One machine, quick rules that are optimal:** earliest due date first minimises the maximum lateness; shortest job first minimises average flow time (with no release dates or setups).

## Assignment and coverage
**One to one:** `scipy.optimize.linear_sum_assignment`. If the worst case matters, minimise the maximum.

**Coverage:** which sites to activate so that every area is served: min Σ cost·y with Σ useful sites·y ≥ 1. With a fixed budget: max areas covered, `z_j ≤ Σ sites covering j`.

## Networks
**Maximum flow:** the greatest throughput between two points; the minimum cut shows **where** to add capacity. Upgrading an arc outside the cut does not help.
**Spanning tree:** connecting all points at minimum cost (cables, pipes) when individual paths do not matter.

## Manageable sizes (orders of magnitude, always check)
| Problem | Usually fast | Beyond that |
|---|---|---|
| Continuous linear | hundreds of thousands of variables | aggregate |
| Yes/no with good structure | thousands of choices | accept a 1-2% gap |
| Site location | dozens of sites × hundreds of customers | group customers by area |
| Delivery routes | up to a few hundred customers | split by area |
| Job shop | 10-20 jobs × 10 machines to optimality | good solution within a time limit |

If it does not close: set an acceptable gap (`gap=0.01`), allow more time, tighten the big-Ms, aggregate, or decompose (first the week, then the day). 1% from the optimum is often below the error in the data.
