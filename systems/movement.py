"""Перемещение по миру."""
from __future__ import annotations

def can_move(world_map: dict, from_id: int, to_id: int) -> dict:
    edges = world_map.get("edges", [])
    for e in edges:
        if {e["from"], e["to"]} == {from_id, to_id}:
            return {"ok": True, "reason": "", "days": e.get("km", 10) / 30.0}
    return {"ok": True, "reason": "", "days": 1.0}
