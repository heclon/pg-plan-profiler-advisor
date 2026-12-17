"""Exclusive time per node, with loops and parallel workers accounted for."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List

from .parse import Node

GATHERS = ("Gather", "Gather Merge")


@dataclass
class Row:
    path: str
    node: Node
    exclusive_ms: float
    share: float


def wall(node: Node, procs: int) -> float:
    """Milliseconds of wall time the node accounts for.

    Times in a plan are averages per loop. Inside a parallel subtree the loops are
    spread over `procs` processes that run at the same time, so they do not add up.
    """
    return node.total * node.loops / procs


def profile(root: Node) -> List[Row]:
    rows: List[Row] = []

    def walk(n: Node, procs: int, path: str) -> None:
        child_procs = n.workers_launched + 1 if n.kind in GATHERS else procs
        children = sum(wall(c, child_procs) for c in n.children)
        rows.append(Row(path, n, max(0.0, wall(n, procs) - children), 0.0))
        for i, c in enumerate(n.children):
            walk(c, child_procs, f"{path}/{c.kind}[{i}]")

    walk(root, 1, root.kind)
    total = wall(root, 1)
    for r in rows:
        r.share = r.exclusive_ms / total if total > 0 else 0.0
    return rows


def estimate_factor(node: Node) -> float:
    actual, plan = max(node.actual_rows, 1.0), max(node.plan_rows, 1.0)
    return max(actual / plan, plan / actual)


def advise(root: Node, slow_share: float = 0.3, bad_factor: float = 10.0) -> List[dict]:
    findings = []
    for r in profile(root):
        if r.node.loops == 0:
            continue
        if r.share >= slow_share:
            findings.append({"kind": "slow_node", "path": r.path, "exclusive_ms": round(r.exclusive_ms, 3),
                             "share": round(r.share, 3)})
        factor = estimate_factor(r.node)
        if factor >= bad_factor and r.share >= 0.05:
            findings.append({"kind": "bad_estimate", "path": r.path, "factor": round(factor, 1)})
    return findings


def total_exclusive(rows: List[Row]) -> float:
    return math.fsum(r.exclusive_ms for r in rows)
