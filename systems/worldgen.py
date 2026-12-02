"""Генерация карты мира из шаблонов локаций."""
from __future__ import annotations
import random

def generate_world(location_templates: list, seed: int) -> dict:
    """
    Строит граф мира из списка локаций.
    Каждая локация имеет поле "connections" — список id соседних локаций.
    Возвращает: {"nodes": {id: {...}}, "edges": [{"from":id, "to":id, "km":float}]}
    """
    rng = random.Random(seed)
    nodes: dict[int, dict] = {}
    edges: list[dict] = []
    seen_edges: set[tuple[int, int]] = set()
    
    for loc in location_templates:
        nodes[loc["id"]] = {
            "id": loc["id"],
            "name": loc["name"],
            "kind": loc.get("kind", "unknown"),
            "environment_tags": loc.get("environment_tags", []),
        }
    
    for loc in location_templates:
        for conn_id in loc.get("connections", []):
            if conn_id not in nodes:
                continue
            edge_key = tuple(sorted([loc["id"], conn_id]))
            if edge_key in seen_edges:
                continue
            seen_edges.add(edge_key)
            km = rng.uniform(5.0, 30.0)
            edges.append({"from": loc["id"], "to": conn_id, "km": round(km, 1)})
    
    return {"nodes": nodes, "edges": edges}
