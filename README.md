# Operations Research Skills for Claude

Two [Claude](https://claude.ai) skills that turn a business problem described in plain language into an optimized, checked and explained decision.

> "I have 5 vans and 40 deliveries." · "Which warehouse should I close?" · "I have 2 million and 15 initiatives." · "How do I cover the cash gap in March?"

You describe the problem or attach a spreadsheet. Claude picks the right model, solves it in Python with open-source solvers, verifies the result and answers with a recommendation instead of a page of equations.

## The skills

### 🚚 Logistics & production
[`skills/logistics-production-optimization`](skills/logistics-production-optimization)

| Decision | Method |
|---|---|
| Production, inventory, overtime and batches | Multi-period lot sizing (MILP) |
| Shipping plans, sites to open or close | Transportation and facility location (MILP) |
| Staff rosters | Constraint programming (CP-SAT) |
| Delivery routes with capacity and time windows | Vehicle routing (local search heuristic) |
| Cutting bars, rolls and boards | Column generation |
| Job sequencing on machines | Job shop scheduling (CP-SAT) |

### 📊 Finance & consulting
[`skills/finance-consulting-optimization`](skills/finance-consulting-optimization)

| Decision | Method |
|---|---|
| Project selection with multi-year budgets | Capital budgeting (MILP) |
| Cash, credit lines and loans | Multi-period cash planning (LP/MILP) |
| Portfolio allocation under risk limits | Mean-variance (QP) and CVaR (LP/MILP) |
| Consultants to projects | Assignment with skills and hours (MILP) |
| Choosing under uncertainty | Scenarios, regret, tornado analysis |
| Conflicting objectives | Pareto frontier (epsilon-constraint) |

## How it works

1. **Understand** the decision, the objective and which constraints are truly hard.
2. **Check the data**: units, gaps, demand versus capacity.
3. **Model and solve** with [HiGHS](https://highs.dev) or [OR-Tools](https://developers.google.com/optimization).
4. **Verify** the solution independently. If no solution exists, show which limits to relax and by how much.
5. **Stress-test** it with shadow prices and what-if analysis.
6. **Recommend**: what to do, what it is worth and what would change the answer.

## Installation

**Claude app.** Download a ZIP from [`dist/`](dist) and upload it as a custom skill. Code execution must be enabled. Menus change over time, so follow the [official guide](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

**Claude Code.** Clone this repository, then from its root:

```bash
mkdir -p ~/.claude/skills
cp -r skills/* ~/.claude/skills/
```

Claude loads a skill when a request matches it. The skills are written in English and tell Claude to answer in your language.

## Using the scripts without Claude

The scripts are plain Python modules:

```bash
pip install -r requirements.txt
cd skills/logistics-production-optimization/scripts
```

```python
from cutting import cutting

plan = cutting(length=100, pieces={45: 97, 36: 610, 31: 395, 14: 211})
print(plan["bars"], plan["lower_bound"])   # 453 453 -> proven optimal
```

## Tests

```bash
python -m pytest
```

23 tests cover the scripts, including:

- **Known optima:** the `ft06` job shop benchmark (55), a classic cutting stock instance (453 bars) and a textbook cash-planning case.
- **Brute force:** facility location, lot sizing and project selection compared with full enumeration on random instances.
- **Cross-checks:** portfolio variance against SciPy, CVaR against its definition.
- **Edge cases:** infeasible and unbounded models, shortages, backlog, skipped customers.

The tests cover the Python code, not Claude's answers, which can vary.

## Limitations

- Delivery routes come from a heuristic: good solutions, not proven optimal.
- Rest rules in the roster model are defaults. Check the law and contract that apply to you.
- Portfolio models are analysis tools, not financial advice.
- Results are only as good as the data and assumptions behind them.

## Repository structure

```
skills/     the two skills: SKILL.md, references/, scripts/
dist/       ZIP packages ready to upload
tests/      pytest suite
```

## Background

This project started from my university course in Operations Research and adapts it from exam exercises to real business decisions. It was developed with Claude.
