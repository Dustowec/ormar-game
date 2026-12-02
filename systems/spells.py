"""Заклинания: проверка ограничений и расчёт эффекта. Чистые функции.

Ограничения (поле restrictions в JSON заклинания):
  "!damp", "!desert", "!underwater", "!underground" — запрещённые теги среды (environment_tags);
  "!night"    — не работает ночью (context["phase"] == "night");
  "target:has_blood"  — у цели должен быть тег has_blood;
  "!target_airborne"  — цель не должна быть airborne (для магии Земли).

Стоимость (cost): {"mp": N} — мана, {"hp": N} — магия Крови, {"hp": N, "mp": M} — некромантия.
"""
from __future__ import annotations

_ENV_REASONS = {
    "!damp": "сырость и туман гасят эту магию",
    "!desert": "в засухе эта магия бессильна",
    "!underwater": "под водой такое не колдуется",
    "!underground": "под землёй эта магия не работает",
}


def can_cast(spell: dict, caster: dict, target: dict, context: dict) -> dict:
    """Проверяет ману/HP кастера и ограничения по среде, времени суток и тегам цели."""
    cost = spell.get("cost", {})
    cost_mp = int(cost.get("mp", 0))
    cost_hp = int(cost.get("hp", 0))
    if int(caster.get("mp", 0)) < cost_mp:
        return {"ok": False, "reason": f"не хватает маны ({caster.get('mp', 0)}/{cost_mp} MP)"}
    if int(caster.get("hp", 0)) <= cost_hp:
        return {"ok": False, "reason": "слишком мало жизненных сил для такой жертвы"}

    env = set(context.get("environment_tags", []))
    phase = context.get("phase", "day")
    target_tags = set(target.get("tags", []))
    for restriction in spell.get("restrictions", []):
        if restriction in _ENV_REASONS and restriction[1:] in env:
            return {"ok": False, "reason": _ENV_REASONS[restriction]}
        if restriction == "!night" and phase == "night":
            return {"ok": False, "reason": "ночью это заклинание не работает"}
        if restriction == "target:has_blood" and "has_blood" not in target_tags:
            return {"ok": False, "reason": "у цели нет крови"}
        if restriction == "!target_airborne" and "airborne" in target_tags:
            return {"ok": False, "reason": "цель оторвалась от земли"}
    return {"ok": True, "reason": ""}


def resolve(spell: dict, caster: dict, targets: list, context: dict) -> dict:
    """Считает эффект по формуле школы. Урон магией игнорирует броню.

    Возвращает затраты кастера и параллельные списки урона/лечения по целям.
    Поле self_heal (Заклинания «Вытягивания жизни», Магия Крови) лечит КАСТЕРА,
    а не цель — combat применяет его к самому колдующему.
    """
    cost = spell.get("cost", {})
    log = [f"{caster['name']} творит «{spell['name']}»!"]
    damage = [int(spell.get("damage", 0)) for _ in targets]
    heal = [int(spell.get("heal", 0)) for _ in targets]
    return {
        "cost_hp": int(cost.get("hp", 0)),
        "cost_mp": int(cost.get("mp", 0)),
        "damage": damage,
        "heal": heal,
        "self_heal": int(spell.get("self_heal", 0)),
        "log": log,
    }


def resolve_all_enemies(spell: dict, caster: dict, alive_enemies: list, context: dict) -> dict:
    """Каст по всем живым врагам (площадное заклинание).
    
    targets — список ID всех живых врагов.
    Возвращает тот же формат, что resolve, но damage/heal по каждому врагу.
    """
    cost = spell.get("cost", {})
    log = [f"{caster['name']} творит «{spell['name']}» по всем врагам!"]
    num_targets = len(alive_enemies)
    damage = [int(spell.get("damage", 0)) for _ in range(num_targets)]
    heal = [int(spell.get("heal", 0)) for _ in range(num_targets)]
    return {
        "cost_hp": int(cost.get("hp", 0)),
        "cost_mp": int(cost.get("mp", 0)),
        "damage": damage,
        "heal": heal,
        "self_heal": int(spell.get("self_heal", 0)),
        "log": log,
    }
