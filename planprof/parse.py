"""Reads the JSON that PostgreSQL prints for EXPLAIN (ANALYZE, FORMAT JSON) into a tree."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import List, Optional


class PlanError(ValueError):
    pass


@dataclass
class Node:
    kind: str
    relation: Optional[str]
    plan_rows: float
    actual_rows: float
    loops: int
    startup: float
    total: float
    relationship: Optional[str]
    workers_launched: int
    children: List["Node"] = field(default_factory=list)


def load(text: str) -> Node:
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise PlanError(f"not JSON: {exc}")
    if isinstance(data, list):
        if len(data) != 1:
            raise PlanError("expected exactly one plan")
        data = data[0]
    if not isinstance(data, dict) or "Plan" not in data:
        raise PlanError("missing Plan")
    return _node(data["Plan"], "Plan")


def _number(d: dict, key: str, path: str, default=None) -> float:
    v = d.get(key, default)
    if v is None:
        raise PlanError(f"{path}: missing {key} (was the plan made with ANALYZE?)")
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0:
        raise PlanError(f"{path}: {key} must be a non negative number")
    return v


def _node(d, path: str) -> Node:
    if not isinstance(d, dict) or not isinstance(d.get("Node Type"), str):
        raise PlanError(f"{path}: missing Node Type")
    kind = d["Node Type"]
    here = f"{path}/{kind}"
    loops = _number(d, "Actual Loops", here, 1)
    if int(loops) != loops:
        raise PlanError(f"{here}: Actual Loops must be a whole number")
    node = Node(
        kind=kind,
        relation=d.get("Relation Name"),
        plan_rows=_number(d, "Plan Rows", here),
        actual_rows=_number(d, "Actual Rows", here),
        loops=int(loops),
        startup=_number(d, "Actual Startup Time", here),
        total=_number(d, "Actual Total Time", here),
        relationship=d.get("Parent Relationship"),
        workers_launched=int(_number(d, "Workers Launched", here, 0)),
    )
    for i, child in enumerate(d.get("Plans", [])):
        node.children.append(_node(child, f"{here}[{i}]"))
    return node
