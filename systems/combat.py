"""Пошаговый бой. Чистая функция, без глобального состояния."""
from __future__ import annotations
from . import dice

def resolve_attack(attacker: dict, defender: dict, weapon: dict, context: dict) -> dict:
    rng = context.get("rng")
    log: list[str] = []
    hit_chance = 0.65 + (attacker["stats"]["AGI"] - defender["stats"]["AGI"]) * 0.03
    hit_chance = max(0.05, min(0.95, hit_chance))
    if not dice.check(hit_chance, rng):
        log.append(f"{attacker['name']} промахивается.")
        return {"hit": False, "damage": 0, "log": log, "hp_left": defender["hp"]}
    
    base = dice.roll(f"1d{weapon['damage'][1] - weapon['damage'][0] + 1}", rng)
    damage = weapon["damage"][0] + base - 1
    armor = defender.get("armor", 0)
    damage = max(1, damage - armor)
    hp_left = max(0, defender["hp"] - damage)
    log.append(f"{attacker['name']} бьёт {defender['name']} на {damage} (HP: {hp_left}/{defender['hp_max']}).")
    return {"hit": True, "damage": damage, "log": log, "hp_left": hp_left}

def run_round(party: list, enemies: list, actions: dict, context: dict) -> dict:
    log: list[str] = []
    party = [dict(p) for p in party]
    enemies = [dict(e) for e in enemies]
    for actor in party:
        act = actions.get(str(actor["id"]))
        if not act: continue
        target = next((e for e in enemies if e["id"] == act.get("target") and e["hp"] > 0), None)
        if target is None: continue
        res = resolve_attack(actor, target, actor["weapon"], context)
        log.extend(res["log"])
        target["hp"] = res["hp_left"]
    for enemy in enemies:
        if enemy["hp"] <= 0: continue
        target = next((p for p in party if p["hp"] > 0), None)
        if target is None: break
        res = resolve_attack(enemy, target, enemy["weapon"], context)
        log.extend(res["log"])
        target["hp"] = res["hp_left"]
    finished = all(e["hp"] <= 0 for e in enemies) or all(p["hp"] <= 0 for p in party)
    return {"log": log, "party": party, "enemies": enemies, "finished": finished, "victory": all(e["hp"] <= 0 for e in enemies)}
