# Architecture

Planned design. `planprof/parse.py` and `planprof/profile.py` exist today.

```
EXPLAIN (ANALYZE, FORMAT JSON) text -> validated tree -> time accounting -> findings and report
                                              ^                 |
              generator of random consistent plans -------------+---> invariants and reference checks
```

- Plans are read from files. No database server is needed.
- Times in a plan are per loop averages. A node's wall time is `total * loops / processes`, and a Gather node sets the number of processes below it.
- A parent's time includes its children, so exclusive time is the parent's wall time minus its children's. The exclusive times of a whole plan add up to the root's wall time.
- Findings are rules over the profile: slow nodes and row estimates that are far off.
