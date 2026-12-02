"""Крафт: проверка компонентов и станции. Чистые функции, инвентарь не мутируется.

recipe: {"inputs": {"<item_id>": N, ...}, "output_id": <id>, "station": "<станция>"}
inventory: {"<item_id>": N, ...} — ключи-строки.
"""
from __future__ import annotations


def can_craft(recipe: dict, inventory: dict, station: str) -> dict:
    if recipe.get("station") != station:
        return {"ok": False, "reason": f"нужна станция «{recipe.get('station')}»"}
    for item_id, need in recipe.get("inputs", {}).items():
        have = inventory.get(str(item_id), 0)
        if have < need:
            return {"ok": False, "reason": f"не хватает компонента {item_id} ({have}/{need})"}
    return {"ok": True, "reason": ""}


def craft(recipe: dict, inventory: dict, station: str) -> dict:
    """Возвращает, что израсходовать и что произвести. Применяет изменения main.py."""
    check = can_craft(recipe, inventory, station)
    if not check["ok"]:
        return {"ok": False, "consumed": {}, "produced": {}, "log": [check["reason"]]}
    consumed = {str(k): v for k, v in recipe.get("inputs", {}).items()}
    produced = {str(recipe["output_id"]): 1}
    return {
        "ok": True,
        "consumed": consumed,
        "produced": produced,
        "log": [f"Приготовлено: «{recipe['name']}»."],
    }
