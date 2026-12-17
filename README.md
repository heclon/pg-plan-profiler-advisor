# PG Plan Profiler Advisor

A tool that reads PostgreSQL query plans printed as JSON by `EXPLAIN (ANALYZE, FORMAT JSON)`, works out where the time really went, and points at the nodes worth looking at. It reads files only and never connects to a database. All plans are made up.

**Status: early scaffold.** The plan reader with clear errors, the time accounting for loops and parallel workers, the first findings and the first tests exist.

## The hard part

Times in a plan are averages per loop, parent times include their children, and parallel workers run at the same time. Getting the exclusive time of every node right in all those cases, including subplans and CTEs, is easy to get subtly wrong. The accounting has to satisfy exact invariants and agree with an independent reference.

## Planned scale

Plans with up to 2,000 nodes, a report in under 50 ms, and 10,000 generated plans per test run. Python with no third party packages.

## Milestones

| # | Milestone | Hours (estimate) |
|---|---|---|
| 1 | Plan reader, time accounting and invariant tests | 4 |
| 2 | Subplans, CTE scans and init plans | 5 |
| 3 | Plan generator with known answers | 4 |
| 4 | Independent reference accounting | 4 |
| 5 | Row estimate analysis through the tree | 4 |
| 6 | Rules for findings and their explanations | 4 |
| 7 | Plan comparison: what changed between two plans | 4 |
| 8 | Command line tool and a text report | 2 |

## Done when

- Exclusive times add up to the root's wall time on 10,000 generated plans.
- The accounting matches an independent reference on every generated plan.
- A 2,000 node plan is reported in under 50 ms.
- Every invalid input is rejected with the path of the problem.

## Run

```
python3 -m unittest
```
