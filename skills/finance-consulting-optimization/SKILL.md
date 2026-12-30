---
name: finance-consulting-optimization
description: Solves corporate finance and consulting decisions with operations research, from a plain-language problem to a recommendation for management, using tested models and Python scripts. Use when the user has to choose which projects or investments to fund on a limited budget, plan cash, credit lines and loans, analyse or build a portfolio under risk limits, assign people to projects, split a marketing budget, compare uncertain options with scenarios, balance conflicting objectives, or prepare a quantitative business case. Use it even when they never mention optimization or mathematical models, for example "I have 2 million and 15 initiatives", "how do I cover the cash gap in March?", "who do I put on which client?", "which option should I recommend?", or when they attach a spreadsheet with NPVs, costs, cash flows or returns. Do not use for delivery routes, shift rosters, production batches, cutting or warehouses.
---

# Optimization for finance and consulting

Goal: take the decision-maker from a problem described in words to a **recommendation that holds up** in front of a committee or client. The model is a means: what matters is the choice, its value and the conditions under which it stops being right. Reply in the user's language and vocabulary.

## Workflow

### 1. Frame the decision
Work out from the message and files:
- **Options:** what can be chosen, including "do nothing".
- **Objective:** value, margin, liquidity, risk? Do the decision-makers agree on which matters most?
- **Limits:** budget **per year**, people, risk thresholds, mandate rules.
- **Links:** dependencies, exclusions, obligations (regulatory, contractual).
- **Current decision or existing proposal:** this is the benchmark.

Ask only when the answer changes the model, three questions at most. Otherwise state an assumption and proceed.

With 3-4 options and no links, a comparison table is enough. No model needed.

### 2. Check the data
Check currencies and units (thousands or millions), nominal or real amounts, taxes included or not, annual or per-period rates, double counting. For projects, clarify whether the value is **already net** of the investment. Report anomalies; never fix them silently.

Project value estimates are often optimistic and made by whoever proposes the project: say so when it affects the choice.

### 3. Choose the model

| The problem sounds like | Script | Function |
|---|---|---|
| Which projects or investments on a limited budget | `scripts/projects.py` | `select`, `resource_value` |
| Cash, credit lines, loans, short-term investments | `scripts/treasury.py` | `cash_plan` |
| Allocation under risk limits | `scripts/portfolio.py` | `min_variance`, `frontier`, `min_cvar` |
| Who works on which project | `scripts/staffing.py` | `staffing` |
| Which option, under uncertainty | `scripts/decisions.py` | `compare_scenarios`, `tornado` |
| Two conflicting objectives | `scripts/decisions.py` | `pareto` |
| Media budget, make or buy, pricing, other | `scripts/engine.py` | custom model |

Read the function's docstring before using it: it defines the data format. If the case does not fit or has extra constraints, read `references/choosing-a-model.md` (catalogue) and `references/formulation.md` (how to write logical conditions, thresholds, fixed costs). Copy and adapt the closest script.

### 4. Solve
```bash
pip install highspy numpy            # if missing; add --break-system-packages if required
```
Work on a copy of the scripts in the working folder, or add the `scripts` folder to `sys.path`. Tested with highspy 1.16. If installation is not possible, use `scipy.optimize.milp`/`linprog`; if that is missing too, deliver the model and code and say clearly that they **have not been run**. Never estimate a solution by hand and present it as optimal.

### 5. Verify
1. Recompute value and constraints from the solution, with code separate from the model.
2. Compare with the common-sense choice (projects by value/cost ratio, equal weights). If the model gains little, say so: the simple route may be preferable.
3. Check `status` and `gap`: "optimal" is proven, "feasible" is not.

If the model is **infeasible**, the diagnosis says which limits to relax and by how much. Present it as a choice ("March is 50 thousand short: larger credit line, earlier collection or a postponed payment?").

### 6. Stress-test the recommendation
Read `references/interpreting-results.md`. Report at least: which limit holds the result back and what relaxing it would be worth; which choices stay **the same in every scenario** (approve now) and which depend on the assumptions (investigate further); the break-even point of the most uncertain assumption.

## How to answer

In this order, in a few lines:
1. **Recommendation:** what to do.
2. **Value:** how much it yields versus the current alternative.
3. **Detail:** a table of the choices, with the reasons for important exclusions. Whoever proposed a rejected project will ask why.
4. **Risks:** what would change the recommendation.
5. **Assumptions and next steps.**

For a presentation: one message per page, rounded numbers, method in the appendix. Formulas and code only on request.

## Watch out
- **Financial investments:** provide analysis, not personalised advice to buy or sell, and state that it does not replace a licensed adviser. Show the alternatives along the frontier and leave the choice to the user.
- **Expected returns:** they are the least reliable input, and optimal weights are very sensitive to them. Also show the minimum-risk and equal-weight portfolios. Past returns do not guarantee future ones.
- **Tax, accounting and regulation:** flag where they matter and refer to a specialist; never make up rates.
- **People:** when assigning staff consider development, workload and preferences, not only margin.
