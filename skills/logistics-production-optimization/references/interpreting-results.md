# Reading, checking and defending the result

## Shadow prices: what one more unit of a resource is worth
`engine.shadow_prices(h)` gives, for each constraint, how much the objective changes with one extra unit on the limit.

- **Constraint not binding → price 0:** having more does not help.
- **Binding constraint → price p:** an extra unit is worth buying if it costs less than p **on top of** what the objective already counts.
- Valid only within the `from`-`to` range, and changing one limit at a time.

*Say it like this:* "One more press hour is worth €35. Overtime costs €28 beyond what is already counted: worth it, up to 40 hours."

**With yes/no choices or integer quantities** the prices are only local (`local: True`). For a real decision use `what_if`: it re-solves everything with 0, +5, +10, +20.

## What-if
Pick with the user the 2-3 most uncertain figures and re-solve. Three useful questions:
1. Does the **decision** change, or only the value? If the plan stays the same, the choice is solid even with imprecise data.
2. At what value does the decision flip (break-even)?
3. What does the plan chosen today cost if the unfavourable scenario happens tomorrow? This differs from re-optimising: in practice the plan is already under way.

## Infeasible
`diagnose(h)` shows one minimal combination of limits to relax; it is not the only one. Use `weights` to protect untouchable constraints (high weight: law, safety). It does not relax bounds on single variables: if it returns `None`, the conflict is there.

Typical causes: demand above capacity, wrong units, a constraint written in the wrong direction, equalities where "at least" was enough.

## Unbounded
A constraint is missing: something pays off and nothing stops it. This is never a real result.

## Gap
"2% gap" = the solution is at most 2% away from the best possible. Say it in money. A heuristic gives no gap: compare it with current practice.

## Equivalent solutions
Several plans often have the same value. If the plan is awkward (too many changeovers, uneven workloads), fix the value, or give up 1%, and optimise convenience.

## Traps
- **Averages in place of uncertainty:** a plan built on average demand often falls short about half the time.
- **Sunk costs** and accounting allocations in the objective: leave them out.
- **False precision:** if the data are ±10%, do not write €124,387.42.
- **Unwritten rules:** if the solution surprises someone who knows the job, a constraint is usually missing. Ask "why don't you do it this way today?".
