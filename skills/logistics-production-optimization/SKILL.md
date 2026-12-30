---
name: logistics-production-optimization
description: Solves operational decisions in logistics and production with operations research, from a plain-language problem to a recommendation, using tested models and Python scripts. Use when the user has to decide how much to produce, how much stock to hold, how to ship goods between plants, warehouses and customers, which sites to open or close, how to build staff rosters, delivery routes, vehicle loads, cutting plans, blends, or the order of jobs on machines. Use it even when they never mention optimization or mathematical models, for example "I have 5 vans and 40 deliveries", "I can't make the shifts work", "overtime or inventory?", "which warehouse should I close?", or when they attach a spreadsheet with demand, capacity, costs or distances and ask for the best plan. Do not use for investment budgets, financial portfolios, treasury or assigning consultants.
---

# Optimization for logistics and production

Goal: take the decision-maker from a problem described in words to a **well-supported choice**. The model is a means: the user wants to know what to do on Monday, how much it saves and how far to trust it. Reply in the user's language and in their vocabulary (vans, shifts, batches), not in mathematical terms.

## Workflow

### 1. Understand the decision
Work out from the message and files:
- **Decisions:** what can actually be changed?
- **Objective:** cost, time, service? If there are several, which one leads?
- **Hard and soft constraints:** is "8 hours maximum" the law or a habit? Many stated constraints are preferences, and treating them as hard makes the problem impossible or expensive.
- **Current situation:** needed to say how much is gained. Without a comparison, an "optimal cost" means nothing.

Ask only when the answer changes the model, three questions at most. Otherwise state an assumption and proceed.

If a calculation or a comparison of a few options is enough, do that. No model needed.

### 2. Check the data
Before modelling, check units (hours/minutes, pieces/pallets, cost per km or per trip), consistent periods, empty cells, duplicates and negative values. Compare **total demand with total capacity**: this alone explains most impossible problems. Report anomalies; never fix them silently.

### 3. Choose the model

| The problem sounds like | Script | Function |
|---|---|---|
| How much to make, stock, overtime, batches | `scripts/production.py` | `production_plan` |
| Who supplies whom, which sites to open or close | `scripts/network.py` | `network` |
| Rosters and coverage | `scripts/shifts.py` | `roster` |
| Delivery routes, time windows | `scripts/routing.py` | `routes` |
| Cutting bars, rolls, boards | `scripts/cutting.py` | `cutting` |
| Order of jobs on machines | `scripts/scheduling.py` | `schedule` |
| Blends, product mix, vehicle loading, assignment, coverage, other | `scripts/engine.py` | custom model |

Read the function's docstring before using it: it defines the data format. If the case does not fit or has extra constraints, read `references/choosing-a-model.md` (catalogue and size limits) and `references/formulation.md` (how to write logical conditions, thresholds, fixed costs). Copy and adapt the closest script rather than starting from scratch.

### 4. Solve
```bash
pip install highspy ortools          # if missing; add --break-system-packages if required
```
Work on a copy of the scripts in the working folder, or add the `scripts` folder to `sys.path`. Tested with highspy 1.16 and ortools 9.15. If installation is not possible, use `scipy.optimize.milp`/`linprog`; if that is missing too, deliver the model and code and say clearly that they **have not been run**. Never estimate a solution by hand and present it as optimal.

Try a small version first (a few products, one week), sanity-check it, then move to the full data.

### 5. Verify
Before reporting a result:
1. Recompute cost and constraints from the solution, with code separate from the model.
2. Ask whether the plan can be carried out: 0.3 trucks? everything made in January? An absurd result usually means a missing constraint.
3. Check `status` and `gap`: "optimal" is proven, "feasible" is not. `routes` is a heuristic: good solutions, never proven optimal.

If the model is **infeasible**, do not stop at "there is no solution": the diagnosis says which limits to relax and by how much. Present it as a choice ("March is 200 hours short: overtime, subcontractor or late delivery?").

### 6. Say how solid the choice is
Read `references/interpreting-results.md`. Report at least the resource that is the bottleneck and what more of it is worth, and what happens if the most uncertain figure (usually demand) moves by 10-20%.

## How to answer

In this order, in a few lines:
1. **Recommendation:** what to do.
2. **Impact:** savings or gain versus today, in money or hours. If the current situation is unknown, say so and ask.
3. **Plan:** a readable table (who, what, when). If long, a spreadsheet.
4. **Bottleneck and levers.**
5. **Assumptions and limits:** what was assumed and what the model does not see.

Formulas and code only on request or for a technical reader.

## Watch out
- **Staff:** rest periods, maximum hours, nights and holidays depend on law and contract. The defaults in `roster` (11 hours, 6 days) are starting points: ask which rules apply.
- **Distances:** straight lines underestimate road distance. If used, say so.
- **Costs:** count only those that change with the decision. Rent on a warehouse that stays open anyway does not count.
