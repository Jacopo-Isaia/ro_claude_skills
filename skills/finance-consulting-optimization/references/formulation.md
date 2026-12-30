# Turning rules into linear constraints

Basic rule: never multiply or divide variables by each other. Almost everything can be rewritten with yes/no variables (`y`).
`M` = a **realistic** upper bound on `x` (capacity, total demand), not 1,000,000: a huge M is slow and can give results distorted by solver tolerances.

## Conditions
| Rule in words | Constraint |
|---|---|
| If used, fixed cost F | `x ≤ M·y`, cost `F·y` |
| If used, at least m | `x ≥ m·y` and `x ≤ M·y` |
| A only if B | `yA ≤ yB` |
| A only if B **or** C | `yA ≤ yB + yC` |
| A only if B **and** C | `yA ≤ yB`, `yA ≤ yC` |
| A and B together force C | `yC ≥ yA + yB − 1` |
| At most one / exactly one | `Σy ≤ 1` / `Σy = 1` |
| At most k out of n | `Σy ≤ k` |
| Either `f ≤ a` or `g ≤ b` | `f ≤ a + M·y`, `g ≤ b + M·(1−y)` |
| If at least k are chosen, a bonus applies (wanted) | `k·p ≤ Σy`, bonus `·p` |
| If at least k are chosen, a penalty applies (unwanted) | `Σy ≤ k−1 + (n−k+1)·p` |

Mind the direction: the solver switches on by itself whatever pays off and ignores whatever costs. An unwanted effect needs a constraint that **forces** it.

## Percentages and averages
`x_A ≤ 20% of the total` → `x_A ≤ 0.2·Σx`.
`weighted average ≤ r` → `Σ (a_i − r)·x_i ≤ 0`. Check the direction on a simple case: this is a frequent mistake.

## Minimum, maximum, absolute value
- Min of the maximum: `z ≥ e_k` for every k, min `z`.
- Max of the minimum: `z ≤ e_k`, max `z`.
- Min |e|: `z ≥ e`, `z ≥ −e`. Only valid when |e| is being reduced; maximising it needs a yes/no variable.

With min-max many solutions tie: add a second step that fixes `z` and minimises cost.

## Products of variables
- Yes/no times yes/no: `w ≤ y1`, `w ≤ y2`, `w ≥ y1 + y2 − 1`.
- Yes/no times quantity: `w ≤ M·y`, `w ≤ x`, `w ≥ x − M(1−y)`, `w ≥ 0`.

## Tiered prices
- **Rising** marginal cost (overtime), when minimising: one variable per tier with its maximum; the solver fills them in the right order.
- **Falling** marginal cost (volume discount): yes/no variables must force the first tier to fill before the second: `x2 ≤ M·y`, `x1 ≥ threshold·y`.

## Soft constraints
Turn `f ≤ b` into `f ≤ b + s`, with penalty `p·s` in the objective. The penalty must mean something (cost of a subcontractor, late fee). If nobody can quantify it, try two or three values and show what changes.

For clear priorities ("service first, then cost") solve in two steps: optimise the first, fix it, optimise the second. This is clearer than arbitrary weights.

## Time
Stock: `closing = opening + in − out`. State what happens in the first and last period: edge effects are the most common cause of odd plans.

## Final check
Does every variable have a unit? Does every constraint compare the same unit on both sides? Does every sentence from the user map to a constraint or a stated assumption?
