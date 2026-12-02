"""Перемещение по миру."""
from __future__ import annotations

def can_move(world_map: dict, from_id: int, to_id: int) -> dict:
    """
    Проверяет, можно ли перейти из from_id в to_id.
    Ищет ребро в edges (неориентированное).
    Возвращает: {"ok": bool, "reason": str, "days": float}
    """
    edges = world_map.get("edges", [])
    for e in edges:
        if {e["from"], e["to"]} == {from_id, to_id}:
            km = e.get("km", 10.0)
            days = km / 30.0
            return {"ok": True, "reason": "", "days": round(days, 2)}
    return {"ok": False, "reason": "Нет пути между локациями", "days": 0.0}
