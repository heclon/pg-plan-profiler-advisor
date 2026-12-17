import json
import random
import unittest

from planprof.parse import PlanError, load
from planprof.profile import advise, profile, total_exclusive, wall

NESTED = [{"Plan": {
    "Node Type": "Nested Loop", "Plan Rows": 10, "Actual Rows": 1000, "Actual Loops": 1,
    "Actual Startup Time": 0.1, "Actual Total Time": 120.0,
    "Plans": [
        {"Node Type": "Seq Scan", "Relation Name": "orders", "Parent Relationship": "Outer", "Plan Rows": 10,
         "Actual Rows": 1000, "Actual Loops": 1, "Actual Startup Time": 0.0, "Actual Total Time": 40.0},
        {"Node Type": "Index Scan", "Relation Name": "items", "Parent Relationship": "Inner", "Plan Rows": 1,
         "Actual Rows": 1, "Actual Loops": 1000, "Actual Startup Time": 0.01, "Actual Total Time": 0.05},
    ]}, "Execution Time": 120.5}]

PARALLEL = [{"Plan": {
    "Node Type": "Gather", "Plan Rows": 100, "Actual Rows": 100, "Actual Loops": 1, "Workers Launched": 2,
    "Actual Startup Time": 1.0, "Actual Total Time": 100.0,
    "Plans": [{"Node Type": "Seq Scan", "Parent Relationship": "Outer", "Plan Rows": 33, "Actual Rows": 33,
               "Actual Loops": 3, "Actual Startup Time": 0.0, "Actual Total Time": 90.0}]}}]


class ProfileTests(unittest.TestCase):
    def test_loops_multiply_per_loop_times(self):
        rows = {r.node.kind: r for r in profile(load(json.dumps(NESTED)))}
        self.assertAlmostEqual(rows["Index Scan"].exclusive_ms, 50.0)
        self.assertAlmostEqual(rows["Seq Scan"].exclusive_ms, 40.0)
        self.assertAlmostEqual(rows["Nested Loop"].exclusive_ms, 30.0)

    def test_parallel_workers_do_not_add_up(self):
        rows = {r.node.kind: r for r in profile(load(json.dumps(PARALLEL)))}
        self.assertAlmostEqual(rows["Seq Scan"].exclusive_ms, 90.0)
        self.assertAlmostEqual(rows["Gather"].exclusive_ms, 10.0)

    def test_findings(self):
        found = advise(load(json.dumps(NESTED)))
        kinds = {(f["kind"], f["path"].split("/")[-1]) for f in found}
        self.assertIn(("slow_node", "Index Scan[1]"), kinds)
        self.assertIn(("bad_estimate", "Seq Scan[0]"), kinds)

    def test_bad_input_is_reported(self):
        with self.assertRaises(PlanError):
            load("nope")
        with self.assertRaises(PlanError) as cm:
            load(json.dumps([{"Plan": {"Node Type": "Seq Scan", "Plan Rows": 1}}]))
        self.assertIn("ANALYZE", str(cm.exception))

    def test_exclusive_times_add_up_to_the_root_on_random_trees(self):
        for seed in range(300):
            rng = random.Random(seed)
            root = load(json.dumps([{"Plan": _tree(rng, rng.uniform(50, 500), 1, 0)}]))
            rows = profile(root)
            self.assertTrue(all(r.exclusive_ms >= 0 for r in rows), seed)
            self.assertAlmostEqual(total_exclusive(rows), wall(root, 1), places=6, msg=seed)


def _tree(rng, wall_ms, procs, depth):
    """A random plan whose wall times are consistent: a parent's time covers its children."""
    gather = depth == 0 and rng.random() < 0.4
    node = {"Node Type": "Gather" if gather else "Seq Scan", "Plan Rows": rng.randint(1, 1000),
            "Actual Rows": rng.randint(1, 1000), "Actual Startup Time": 0.0}
    child_procs = procs
    if gather:
        node["Workers Launched"] = rng.randint(1, 4)
        child_procs = node["Workers Launched"] + 1
    loops = procs if procs > 1 else rng.choice([1, 1, 5, 40])
    if gather:
        loops = 1
    node["Actual Loops"] = loops
    node["Actual Total Time"] = wall_ms * procs / loops
    kids = rng.randint(0, 3) if depth < 3 else 0
    if gather:
        kids = 1
    if kids:
        budget = wall_ms * rng.uniform(0.2, 1.0)
        shares = [rng.random() + 0.01 for _ in range(kids)]
        node["Plans"] = [_tree(rng, budget * s / sum(shares), child_procs, depth + 1) for s in shares]
    return node


if __name__ == "__main__":
    unittest.main()
