"""Диалоги с NPC: фильтрация доступных вариантов и расчёт последствий выбора.

Формат npc["dialogues"]:
  {
    "greeting": "...",
    "options": [
      {
        "id": "hire",
        "text": "что видит игрок",
        "requires": {"flags": [...], "not_flags": [...], "gold_copper": N, "items": {"<id>": N}},
        "reply": "ответ NPC",
        "effects": {
          "gold_copper": N,            # может быть отрицательным (плата)
          "fee": 0.2,                  # комиссия Гильдии вычитается из gold_copper
          "xp": N, "provisions": N,
          "set_flags": {"<flag>": true},
          "add_items": {"<id>": N}, "remove_items": {"<id>": N}
        }
      }
    ]
  }

Функции чистые: изменения не применяются к player, а возвращаются словарём changes
для применения дирижёром (main.py).
"""
from __future__ import annotations


def _req_ok(req: dict | None, player: dict, flags: dict) -> bool:
    if not req:
        return True
    for flag in req.get("flags", []):
        if not flags.get(flag):
            return False
    for flag in req.get("not_flags", []):
        if flags.get(flag):
            return False
    if "gold_copper" in req and player.get("gold_copper", 0) < req["gold_copper"]:
        return False
    for item_id, need in req.get("items", {}).items():
        if player.get("inventory", {}).get(str(item_id), 0) < need:
            return False
    return True


def available_options(npc: dict, player: dict, flags: dict) -> list:
    opts = npc.get("dialogues", {}).get("options", [])
    return [{"id": o["id"], "text": o["text"]} for o in opts if _req_ok(o.get("requires"), player, flags)]


def apply_choice(npc: dict, option_id: str, player: dict, flags: dict) -> dict:
    options = {o["id"]: o for o in npc.get("dialogues", {}).get("options", [])}
    option = options.get(option_id)
    if option is None:
        return {"ok": False, "reason": "нет такого варианта ответа", "reply": "", "changes": {}}
    if not _req_ok(option.get("requires"), player, flags):
        return {"ok": False, "reason": "условия не выполнены", "reply": "", "changes": {}}
    changes = dict(option.get("effects", {}))
    gold = changes.get("gold_copper", 0)
    fee = changes.pop("fee", 0.0)
    if fee and gold > 0:
        fee_amount = int(gold * fee)
        changes["gold_copper"] = gold - fee_amount
        changes["fee_paid"] = fee_amount
    return {"ok": True, "reason": "", "reply": option.get("reply", ""), "changes": changes}
