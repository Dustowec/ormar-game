"""Единый источник правды о полях JSON-сущностей."""
from typing import Any

SCHEMAS: dict[str, dict[str, Any]] = {
    "weapon": {"id": int, "name": str, "weapon_type": str, "slot": str, "damage": [int, int], "durability": int, "price_copper": int, "visible": str, "hidden": dict, "tags?": list},
    "armor": {"id": int, "name": str, "set_id": str, "slot": str, "armor": int, "price_copper": int, "visible": str, "hidden": dict, "tags?": list},
    "enemy": {"id": int, "name": str, "level": int, "hp": int, "stats": dict, "armor": int, "damage": [int, int], "tags": list, "environment_tags?": list, "drop_id?": int, "spells?": list, "visible": str, "hidden": dict},
    "drop_table": {"id": int, "entries": list},
    "location": {"id": int, "name": str, "kind": str, "environment_tags": list, "connections": list, "encounters?": list, "visible": str, "hidden": dict},
    "consumable": {"id": int, "name": str, "kind": str, "price_copper": int, "effects": dict, "toxicity?": int, "is_liquid?": bool, "visible": str, "hidden?": dict},
    "food": {"id": int, "name": str, "price_copper": int, "effects": dict, "visible": str, "hidden?": dict},
    "recipe": {"id": int, "name": str, "inputs": dict, "output_id": int, "station": str, "visible": str},
    "npc": {"id": int, "name": str, "role": str, "location_id": int, "dialogues": dict, "trade?": dict, "visible": str},
    "spell": {"id": int, "name": str, "school": str, "tier": int, "cost": dict, "damage": int, "self_heal?": int, "heal?": int, "target_type": str, "restrictions": list, "visible": str, "hidden?": dict},
    "loot": {"id": int, "name": str, "price_copper": int, "is_liquid?": bool, "visible": str, "hidden?": dict},
    "herb": {"id": int, "name": str, "category": str, "price_copper": int, "visible": str, "hidden": dict},
    "modifier": {"id": int, "name": str, "kind": str, "effects": dict, "visible": str},
}

FOLDER_SPEC: dict[str, tuple[str, int, int]] = {
    "weapons": ("weapon", 1000, 1999), "armors": ("armor", 2000, 2999), "consumables": ("consumable", 3000, 3999),
    "food": ("food", 4000, 4999), "enemies": ("enemy", 5000, 5999), "npcs": ("npc", 6000, 6999),
    "locations": ("location", 7000, 7999), "recipes": ("recipe", 8000, 8999), "spells": ("spell", 9000, 9999),
    "drop": ("drop_table", 10000, 10999), "loot": ("loot", 11000, 11999), "herbs": ("herb", 12000, 12999), "modifiers": ("modifier", 13000, 13999),
}
