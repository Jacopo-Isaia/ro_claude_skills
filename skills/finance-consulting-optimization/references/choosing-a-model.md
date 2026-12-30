# Choosing a model: finance and consulting

Contents: Projects · Cash · Portfolio · People · Marketing and pricing · Suppliers and make or buy · Uncertain options · Conflicting objectives · Other tools

Notation: `x` quantity, `y` yes/no choice.

## Projects and investments (`projects.py`)
Max Σ value·y with budget per year, people, dependencies, exclusions.

- Use **NPV**, not IRR: IRRs do not add up and favour small projects.
- Ranking by value/cost is a good first approximation, but it fails with multi-year budgets and links.
- Variants of one project (basic, full) = separate projects in `exclusive`.
- Earlier or later start = one variant per start year, all mutually exclusive.
- Mandatory projects: take out their cost first and show how much budget is really free.
- `resource_value` answers "what if we had 200 thousand more?". Value usually grows in steps.
- Two projects worth more together: add a yes/no `w` with `w ≤ y1`, `w ≤ y2` and the value of the synergy.

## Cash (`treasury.py`)
Closing cash = opening + flows + new debt − repayments. Rates are **per period**: 6% a year is about 0.5% a month.
- Keep a minimum cash balance: receipts arrive late.
- Test the "receipts one month late" scenario: it is a very common one.
- The balance constraint of the critical month has a shadow price (read its absolute value): it says what one euro is worth in that month, hence what discount to offer for early payment.

## Portfolio (`portfolio.py`)
| Method | When |
|---|---|
| `min_variance`, `frontier` | Roughly symmetric returns, a conversation about risk and return |
| `min_cvar` | Extreme losses matter, or you need a maximum number of assets, minimum weights, trading costs |

- Mean and covariance must have the **same frequency**. Monthly to annual: mean ×12, covariance ×12, volatility ×√12 (if returns are uncorrelated over time).
- With more assets than observations the covariance is unreliable: use fewer assets or a shrinkage estimate (Ledoit-Wolf).
- Weight and sector limits often stabilise the result more than sophisticated estimates.
- Test on a period **not used** for estimation, costs included.

*Average limits:* average duration ≤ 5 → `Σ (duration_i − 5)·x_i ≤ 0`; average risk no higher than 1.5 → `Σ (risk_i − 1.5)·x_i ≤ 0`.

**Bonds covering known outflows** (cash flow matching): min initial cost, with coupons + redemptions + carry-over ≥ each year's outflow.

**Currency arbitrage:** weight `−ln(rate)` on each conversion; a cycle with a negative sum (Bellman-Ford) signals a theoretical gain. Spreads, fees, liquidity and speed usually cancel it: useful as a price consistency check.

## People on projects (`staffing.py`)
Max margin with skills, hours and a maximum number of projects each. `gap_cost` = net cost of subcontracting. If workloads come out uneven, cap utilisation by reducing available hours (for example to 80%).

## Marketing and pricing
**Media budget.** Channels with minimum and maximum, target coverage, a dearer first purchase (yes/no). Audiences **overlap** across channels: the sum of contacts is not the number of people. For diminishing returns use tiers with falling effectiveness.

**Pricing.** A few possible price levels per product, an estimated volume for each, `Σ levels = 1`. Stays linear. The uncertainty is all in the volumes: run a `tornado`.

## Suppliers and make or buy
Share per supplier, maximum number of suppliers, maximum share to reduce dependency, volume discounts. The extra cost of dual sourcing comes from comparing with and without the constraint: it is the "insurance premium".

## Uncertain options (`decisions.py`)
`compare_scenarios` with three criteria:
- **Expected value:** decisions that repeat or are small relative to the company; needs credible probabilities.
- **Worst case:** when a loss would endanger the company.
- **Minimum regret:** when the choice will be judged with hindsight.

If they agree, the choice is solid. If they diverge, the point to discuss is risk appetite, not the model. `value_of_perfect_information` is the ceiling on what to spend on studies and market research.

`tornado` ranks assumptions by impact: investigate only the top two or three.

**Decide today, correct later:** today's variables are the same in all scenarios, tomorrow's have one copy per scenario; optimise expected value. This often rewards flexibility, which a model built on the average case cannot see.

## Conflicting objectives
`pareto` returns the efficient trade-offs. Show 3-5 of them and translate the exchange: "each extra sustainability point costs 40 thousand euros". Prefer it to weighted scores, where the result depends on weights that are hard to justify; if the user relies on them, check how far they must move to overturn the ranking.

## Other tools
- **Outlier-robust regression line:** min Σ|residuals| instead of squares.
- **Efficiency comparison across branches** (DEA): for each branch, max weighted output with weighted input = 1 and no branch above 1. With few branches and many indicators they all look efficient: as a rule of thumb, units ≥ 3 × (inputs + outputs).
