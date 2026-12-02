"""Пошаговый бой. Чистые функции: вход не мутируется, результат — новый словарь.

Поддерживаемые действия (actions["<id бойца>"]):
  {"type": "attack", "target": <id врага>}
  {"type": "defend"}   — броня x defend_multiplier до конца раунда
  {"type": "flee"}     — попытка бегства (шанс из rules по AGI)
  {"type": "cast", "target": <id>}

Сам combat ничего не знает о заклинаниях: main заранее прогоняет каст через
spells.resolve(...) и передаёт готовый результат в context["spell_effects"]["<id кастера>"]
(инвариант №8 ТЗ: связь систем — только через дирижёра).
"""
from __future__ import annotations
from . import dice


def resolve_attack(attacker: dict, defender: dict, weapon: dict, context: dict) -> dict:
    """Одна атака: шанс попадания по AGI, урон из weapon['damage'] минус броня.
    
    Если защитник имеет тег "immune_physical", а оружие не имеет "magical" или "blessed" —
    урон 0 (атака проходит сквозь плоть).
    """
    rules = context.get("rules", {})
    rng = context.get("rng")
    log: list[str] = []

    # Проверка неуязвимости к физическому урону
    defender_tags = set(defender.get("tags", []))
    attacker_tags = set(attacker.get("tags", []))
    weapon_tags = set(weapon.get("tags", []))
    if "immune_physical" in defender_tags and "magical" not in weapon_tags and "blessed" not in weapon_tags:
        log.append(f"{attacker['name']} бьёт {defender['name']}, но клинок проходит сквозь призрачную плоть без вреда!")
        return {"hit": True, "damage": 0, "log": log, "hp_left": defender["hp"]}

    hit_chance = rules.get("hit_base", 0.65) + (attacker["stats"]["AGI"] - defender["stats"]["AGI"]) * rules.get("hit_agi", 0.03)
    hit_chance = max(rules.get("hit_min", 0.05), min(rules.get("hit_max", 0.95), hit_chance))
    if not dice.check(hit_chance, rng):
        log.append(f"{attacker['name']} промахивается.")
        return {"hit": False, "damage": 0, "log": log, "hp_left": defender["hp"]}

    base = dice.roll(f"1d{weapon['damage'][1] - weapon['damage'][0] + 1}", rng)
    damage = weapon["damage"][0] + base - 1
    armor = defender.get("armor", 0)
    if defender.get("defending"):
        armor = int(armor * rules.get("defend_multiplier", 2))
    damage = max(rules.get("min_damage", 1), damage - armor)
    hp_left = max(0, defender["hp"] - damage)
    log.append(f"{attacker['name']} бьёт {defender['name']} на {damage} (осталось: {hp_left}/{defender['hp_max']} HP).")
    return {"hit": True, "damage": damage, "log": log, "hp_left": hp_left}


def _find_alive(seq: list, target_id: int) -> dict | None:
    return next((x for x in seq if x["id"] == target_id and x["hp"] > 0), None)


def _apply_spell_effect(actor: dict, effect: dict, party: list, enemies: list, log: list) -> None:
    """Применяет готовый результат spells.resolve к копиям бойцов. Магия игнорирует броню."""
    actor["hp"] = max(0, actor["hp"] - effect.get("cost_hp", 0))
    actor["mp"] = max(0, actor["mp"] - effect.get("cost_mp", 0))
    log.extend(effect.get("log", []))
    for target_id, damage in zip(effect.get("targets", []), effect.get("damage", [])):
        if damage <= 0:
            continue
        target = _find_alive(enemies, target_id) or _find_alive(party, target_id)
        if target is None:
            log.append("Заклинание уходит в пустоту — цель недосягаема.")
            continue
        target["hp"] = max(0, target["hp"] - damage)
        log.append(f"{target['name']} получает {damage} урона от магии (осталось: {target['hp']}/{target['hp_max']} HP).")
    for target_id, heal in zip(effect.get("targets", []), effect.get("heal", [])):
        if heal <= 0:
            continue
        target = _find_alive(party, target_id)
        if target is None:
            continue
        target["hp"] = min(target["hp_max"], target["hp"] + heal)
        log.append(f"{target['name']} восстанавливает {heal} HP (осталось: {target['hp']}/{target['hp_max']}).")
    # «Вытягивание жизни»: кастер лечится за счёт урона цели (Магия Крови, фазы 7+)
    self_heal = int(effect.get("self_heal", 0))
    if self_heal > 0:
        healed = min(actor["hp_max"], actor["hp"] + self_heal) - actor["hp"]
        if healed > 0:
            actor["hp"] += healed
            log.append(f"{actor['name']} впитывает чужие жизненные соки: +{healed} HP (осталось: {actor['hp']}/{actor['hp_max']}).")


def run_round(party: list, enemies: list, actions: dict, context: dict) -> dict:
    """Один раунд: ходы отряда (по actions), затем ходы врагов (каст из actions или автоатака)."""
    rules = context.get("rules", {})
    rng = context.get("rng")
    log: list[str] = []
    party = [dict(p) for p in party]
    enemies = [dict(e) for e in enemies]
    for p in party:  # защита действует только один раунд
        p.pop("defending", None)
    effects = context.get("spell_effects", {})
    fled = False

    for actor in party:
        if fled or actor["hp"] <= 0:
            continue
        act = actions.get(str(actor["id"]))
        if not act:
            continue
        kind = act.get("type")
        if kind == "attack":
            target = _find_alive(enemies, act.get("target"))
            if target is None:
                continue
            res = resolve_attack(actor, target, actor["weapon"], context)
            log.extend(res["log"])
            target["hp"] = res["hp_left"]
        elif kind == "defend":
            actor["defending"] = True
            log.append(f"{actor['name']} уходит в глухую защиту.")
        elif kind == "flee":
            alive = [e for e in enemies if e["hp"] > 0]
            enemy_agi = max((e["stats"]["AGI"] for e in alive), default=0)
            chance = rules.get("flee_base", 0.5) + (actor["stats"]["AGI"] - enemy_agi) * rules.get("flee_agi", 0.05)
            chance = max(rules.get("flee_min", 0.1), min(rules.get("flee_max", 0.9), chance))
            if dice.check(chance, rng):
                log.append(f"{actor['name']} вырывается из схватки!")
                fled = True
            else:
                log.append(f"{actor['name']} не может вырваться из схватки!")
        elif kind == "cast":
            effect = effects.get(str(actor["id"]))
            if effect is None:
                log.append(f"{actor['name']} путает слова — заклинание срывается.")
                continue
            _apply_spell_effect(actor, effect, party, enemies, log)

    if not fled:
        for enemy in enemies:
            if enemy["hp"] <= 0:
                continue
            act = actions.get(str(enemy["id"]))
            if act and act.get("type") == "cast":
                effect = effects.get(str(enemy["id"]))
                if effect is not None:
                    _apply_spell_effect(enemy, effect, party, enemies, log)
                continue
            target = next((p for p in party if p["hp"] > 0), None)
            if target is None:
                break
            res = resolve_attack(enemy, target, enemy["weapon"], context)
            log.extend(res["log"])
            target["hp"] = res["hp_left"]

    victory = all(e["hp"] <= 0 for e in enemies)
    defeat = all(p["hp"] <= 0 for p in party)
    return {
        "log": log, "party": party, "enemies": enemies,
        "finished": fled or victory or defeat,
        "victory": victory, "fled": fled,
    }
