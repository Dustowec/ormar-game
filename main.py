"""Дирижёр «Ормара»: связывает core, systems и ui.

Весь контент — JSON (data/), вся механика — в systems/ (чёрные ящики),
вся оркестрация и мутации состояния — только здесь (инварианты ТЗ №4–№8).

Запуск:  python main.py            — обычная партия
         python main.py --seed 42  — детерминированная партия (для тестов)
"""
from __future__ import annotations
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.loader import load_all
from core.state import GameState
from core.validator import validate_all
from systems import combat, crafting, dice, dialogues, economy, events, loyalty, movement, perception, spells, world_time, worldgen
import ui

SAVE_PATH = ROOT / "saves" / "slot1.json"


# ---------------- вспомогательные сборщики ----------------

def _rules(state: GameState) -> dict:
    return state.data.setdefault("rules", {})


def _env_tags(state: GameState, registry) -> list:
    loc = registry.get(state.location_id)
    base = list(loc.get("environment_tags", []))
    return world_time.effective_environment_tags(base, state.data["time"])


def _equipment_names(state: GameState, registry) -> list:
    names = []
    for _, item_id in (state.player.get("equipment") or {}).items():
        item = registry.by_id.get(item_id)
        if item:
            names.append(item["name"])
    return names


def _player_weapon(state: GameState, registry) -> dict:
    equip = state.player.get("equipment") or {}
    for slot in ("main_hand", "two_handed"):
        if equip.get(slot) is not None:
            return {"damage": list(registry.get(equip[slot])["damage"])}
    return {"damage": list(_rules(state).get("fists_damage", [1, 3]))}


def _player_armor(state: GameState, registry) -> int:
    total = 0
    for _, item_id in (state.player.get("equipment") or {}).items():
        item = registry.by_id.get(item_id)
        if item and "armor" in item:
            total += item["armor"]
    # Добавляем бонус от активного сета 5/5
    set_info = _check_set_bonus(state, registry)
    if set_info:
        total += set_info["bonus"].get("armor_bonus", 0)
    return total


def _check_set_bonus(state: GameState, registry) -> dict | None:
    """Проверяет, собран ли комплект 5/5. Возвращает set_bonus или None."""
    equipment = state.player.get("equipment") or {}
    # Собираем set_id всех экипированных предметов
    set_ids: dict[str, list] = {}
    for slot, item_id in equipment.items():
        item = registry.by_id.get(item_id)
        if item and "set_id" in item:
            sid = item["set_id"]
            if sid not in set_ids:
                set_ids[sid] = []
            set_ids[sid].append(item)
    # Проверяем: 5 предметов с одинаковым set_id
    for sid, pieces in set_ids.items():
        if len(pieces) >= 5:
            # Берём chest для set_bonus
            chest = next((p for p in pieces if p.get("slot") == "chest"), None)
            if chest:
                hidden = chest.get("hidden", {})
                bonus = hidden.get("set_bonus", {})
                if bonus:
                    return {"set_id": sid, "bonus": bonus}
    return None


def _make_party(state: GameState, registry) -> list:
    p = state.player
    stats = dict(p["stats"])
    set_info = _check_set_bonus(state, registry)
    set_name = None
    if set_info:
        bonus = set_info["bonus"]
        set_name = bonus.get("name", "")
        stats["STR"] = stats.get("STR", 0) + bonus.get("str_bonus", 0)
        stats["AGI"] = stats.get("AGI", 0) + bonus.get("agi_bonus", 0)
        stats["CON"] = stats.get("CON", 0) + bonus.get("con_bonus", 0)
    return [{
        "id": int(p.get("id", 1)), "name": p["name"], "hp": p["hp"], "hp_max": p["hp_max"],
        "mp": p["mp"], "mp_max": p["mp_max"], "stats": stats,
        "armor": _player_armor(state, registry),
        "weapon": _player_weapon(state, registry),
        "spells": list(p.get("spells", [])),
        "tags": list(p.get("tags") or ["has_blood", "grounded"]),
        "set_name": set_name,
    }]


def _make_enemy(tpl: dict) -> dict:
    e = dict(tpl)
    e["hp_max"] = e["hp"]
    e["mp"] = (e.get("hidden") or {}).get("mp", 0)
    e["mp_max"] = e["mp"]
    e["weapon"] = {"damage": list(e["damage"])}
    return e


def _sync_player(state: GameState, fighter: dict) -> None:
    """Переносит HP/MP из боевой копии в игрока без «воскрешений»:
    0 HP — это смерть (диздок, закон токсичности и Магии Крови)."""
    state.player["hp"] = max(0, fighter["hp"])
    state.player["mp"] = max(0, fighter["mp"])


def _collect_loot(enemies: list, registry, rng: random.Random) -> tuple:
    loot, xp = [], 0
    for enemy in enemies:
        xp += (enemy.get("hidden") or {}).get("xp", 0)
        drop_id = enemy.get("drop_id")
        if drop_id is None:
            continue
        for entry in registry.get(drop_id).get("entries", []):
            if dice.check(entry.get("chance", 0.0), rng):
                count = rng.randint(int(entry.get("min", 1)), int(entry.get("max", 1)))
                if count > 0:
                    loot.append((entry["item_id"], count))
    return loot, xp


def _maybe_hint(state: GameState, entity: dict, rng: random.Random) -> None:
    """Двухслойная система (диздок §2): при удачной проверке WITS игрок
    замечает скрытую деталь — hidden.hint из JSON. Одна сущность — один раз."""
    revealed = state.data.setdefault("revealed", {})
    key = str(entity["id"])
    if revealed.get(key):
        return
    res = perception.perceive(entity, state.player["stats"].get("WITS", 0), _rules(state), rng)
    if res["revealed"]:
        revealed[key] = True
        print(f"  (Смекалка подсказывает: {res['hint']})")


def _ensure_world(state: GameState, registry) -> None:
    """Карта мира генерируется один раз и хранится в state (сохраняется вместе с игрой)."""
    wm = state.data.get("world_map") or {}
    if not wm.get("nodes"):
        locations = list(registry.of_type("location").values())
        seed = state.data.get("rules", {}).get("world_seed", 42)
        state.data["world_map"] = worldgen.generate_world(locations, seed=seed)


# ---------------- бой ----------------

def _prepare_cast(state: GameState, registry, caster: dict, enemies: list, spell_id: int, rest: list):
    if spell_id not in caster.get("spells", []):
        print("Вы не знаете такого заклинания.")
        return None
    spell = registry.get(spell_id)
    target_type = spell.get("target_type", "single")
    
    if target_type == "all_enemies":
        # Площадное заклинание — бьёт всех живых врагов
        alive = [e for e in enemies if e["hp"] > 0]
        if not alive:
            return None
        target_ids = [e["id"] for e in alive]
        ctx = {"environment_tags": _env_tags(state, registry), "phase": state.data["time"].get("phase", "day")}
        check = spells.can_cast(spell, caster, alive[0], ctx)
        if not check["ok"]:
            print("Нельзя колдовать:", check["reason"])
            return None
        res = spells.resolve_all_enemies(spell, caster, alive, ctx)
        effect = {
            "targets": target_ids, "damage": res["damage"], "heal": res["heal"],
            "self_heal": res.get("self_heal", 0),
            "cost_hp": res["cost_hp"], "cost_mp": res["cost_mp"], "log": res["log"],
        }
        return {"action": {"type": "cast", "target": target_ids[0] if len(target_ids) == 1 else "all"}, "effect": effect}
    
    # Одиночная цель
    if rest and rest[0].isdigit():
        target_id = int(rest[0])
    else:
        alive = [e for e in enemies if e["hp"] > 0]
        if not alive:
            return None
        target_id = alive[0]["id"]
    target = next((e for e in enemies if e["id"] == target_id and e["hp"] > 0), None)
    if target is None:
        print("Нет такой цели.")
        return None
    ctx = {"environment_tags": _env_tags(state, registry), "phase": state.data["time"].get("phase", "day")}
    check = spells.can_cast(spell, caster, target, ctx)
    if not check["ok"]:
        print("Нельзя колдовать:", check["reason"])
        return None
    res = spells.resolve(spell, caster, [target], ctx)
    effect = {
        "targets": [target_id], "damage": res["damage"], "heal": res["heal"],
        "self_heal": res.get("self_heal", 0),
        "cost_hp": res["cost_hp"], "cost_mp": res["cost_mp"], "log": res["log"],
    }
    return {"action": {"type": "cast", "target": target_id}, "effect": effect}


def _prepare_enemy_cast(state: GameState, registry, enemy: dict, party: list, uses_left: dict):
    target = next((p for p in party if p["hp"] > 0), None)
    if target is None:
        return None
    for s in enemy.get("spells", []):
        spell_id = s["id"]
        if uses_left.get(enemy["id"], {}).get(spell_id, 0) <= 0:
            continue
        spell = registry.get(spell_id)
        ctx = {"environment_tags": _env_tags(state, registry), "phase": state.data["time"].get("phase", "day")}
        check = spells.can_cast(spell, enemy, target, ctx)
        if check["ok"]:
            uses_left[enemy["id"]][spell_id] -= 1
            res = spells.resolve(spell, enemy, [target], ctx)
            return {
                "action": {"type": "cast", "target": target["id"]},
                "effect": {
                    "targets": [target["id"]], "damage": res["damage"], "heal": res["heal"],
                    "self_heal": res.get("self_heal", 0),
                    "cost_hp": res["cost_hp"], "cost_mp": res["cost_mp"], "log": res["log"],
                },
            }
        break
    return None


def combat_loop(state: GameState, registry, enemy_tpls: list, rng: random.Random) -> dict:
    rules = _rules(state)
    party = _make_party(state, registry)
    enemies = [_make_enemy(t) for t in enemy_tpls]
    uses_left = {
        e["id"]: {s["id"]: int(s.get("uses_per_fight", 1)) for s in e.get("spells", [])}
        for e in enemies
    }
    print(f"\n=== Бой: {', '.join(e['name'] for e in enemies)}! ===")
    for e in enemies:
        print(e.get("visible", ""))
    for tpl in enemy_tpls:  # «раскрывается в бою при высокой Смекалке» (диздок, бестиарий)
        _maybe_hint(state, tpl, rng)

    while True:
        try:
            wits = state.player["stats"].get("WITS", 0)
            threat_lines = []
            for e in enemies:
                if e["hp"] > 0:
                    threat_lines.append(perception.estimate_enemy_threat(e, wits, rules))
                else:
                    threat_lines.append(None)
            ui.show_combatants(party, enemies, enemy_threats=threat_lines)
            raw = ui.ask("атака <id> | защита | каст <id> [цель] | бежать > ")
        except (EOFError, KeyboardInterrupt):
            print("\nВыход.")
            sys.exit(0)
        parts = raw.split()
        if not parts:
            continue
        cmd, rest = parts[0], parts[1:]
        actions, spell_effects = {}, {}

        if cmd == "бежать":
            actions["1"] = {"type": "flee"}
        elif cmd == "защита":
            actions["1"] = {"type": "defend"}
        elif cmd == "атака":
            if rest and rest[0].isdigit():
                target_id = int(rest[0])
            else:
                alive = [e for e in enemies if e["hp"] > 0]
                if not alive:
                    continue
                target_id = alive[0]["id"]
            actions["1"] = {"type": "attack", "target": target_id}
        elif cmd == "каст":
            if not rest or not rest[0].isdigit():
                print("Формат: каст <spell_id> [цель]")
                continue
            prepared = _prepare_cast(state, registry, party[0], enemies, int(rest[0]), rest[1:])
            if prepared is None:
                continue
            actions["1"] = prepared["action"]
            spell_effects["1"] = prepared["effect"]
        else:
            print("Действия: атака <id> | защита | каст <id> [цель] | бежать")
            continue

        # решения врагов: сначала магия (пока есть заряды), иначе обычная атака
        for e in enemies:
            if e["hp"] <= 0:
                continue
            cast = _prepare_enemy_cast(state, registry, e, party, uses_left)
            if cast:
                actions[str(e["id"])] = cast["action"]
                spell_effects[str(e["id"])] = cast["effect"]

        context = {
            "rng": rng,
            "phase": state.data["time"].get("phase", "day"),
            "environment_tags": _env_tags(state, registry),
            "rules": rules,
            "spell_effects": spell_effects,
        }
        res = combat.run_round(party, enemies, actions, context)
        for line in res["log"]:
            print(line)
        party, enemies = res["party"], res["enemies"]

        if res["finished"]:
            _sync_player(state, party[0])
            if state.player["hp"] <= 0:
                # Бурт пал в тот же раунд, что и враг (ответный удар, цена Магии
                # Крови) — победа при мёртвом герое не засчитывается
                return {"result": "defeat"}
            if res["fled"]:
                print("Вы отступили.")
                return {"result": "fled"}
            if res["victory"]:
                loot, xp = _collect_loot(enemies, registry, rng)
                state.player["xp"] = state.player.get("xp", 0) + xp
                return {"result": "victory", "loot": loot, "xp": xp}
            return {"result": "defeat"}


def _game_over(state: GameState, registry, reason: str = "Вы пали в бою. Тьма.") -> GameState:
    print(f"\n=== {reason} ===")
    print("[н] — начать заново | [з] — загрузить сохранение | [в] — выйти из игры")
    while True:
        choice = ui.ask("выбор > ").lower()
        if choice in ("н", "n", "новая"):
            fresh = GameState.new(ROOT / "data" / "new_game.json")
            _ensure_world(fresh, registry)
            print("Новая игра начата.")
            return fresh
        if choice in ("з", "l", "загрузить"):
            if SAVE_PATH.exists():
                loaded = GameState.load(SAVE_PATH)
                _ensure_world(loaded, registry)
                print("Загружено.")
                return loaded
            print("Сохранений нет.")
            continue
        if choice in ("в", "q", "выход"):
            sys.exit(0)


def _after_combat(state: GameState, registry, outcome: dict):
    """Применяет трофеи после победы; при поражении проводит game over. Возвращает новое состояние или None."""
    if outcome["result"] == "victory":
        inv = state.player.setdefault("inventory", {})
        empty_bottle_id = str(_rules(state).get("empty_bottle_id", 3001))
        for item_id, count in outcome["loot"]:
            item = registry.get(item_id)
            item_name = item["name"] if item else f"unknown#{item_id}"
            is_liquid = item.get("is_liquid", False) if item else False
            if is_liquid:
                have_bottles = inv.get(empty_bottle_id, 0)
                used = min(count, have_bottles)
                lost = count - used
                if used > 0:
                    inv[empty_bottle_id] -= used
                    if inv[empty_bottle_id] == 0:
                        del inv[empty_bottle_id]
                    key = str(item_id)
                    inv[key] = inv.get(key, 0) + used
                    print(f"  + трофей: {item_name} x{used} (в {used} склянок)")
                if lost > 0:
                    print(f"  ({item_name} ушла в песок — не хватило пустых склянок! x{lost})")
            else:
                key = str(item_id)
                inv[key] = inv.get(key, 0) + count
                print(f"  + трофей: {item_name} x{count}")
        if outcome["xp"]:
            print(f"  + опыт: {outcome['xp']}")
        return None
    if outcome["result"] == "defeat":
        return _game_over(state, registry)
    return None


# ---------------- команды ----------------

def cmd_help() -> None:
    print("Команды:")
    print("  статус | осмотреться | карта | идти <id> | искать | сумка")
    print("  бой <enemy_id> | заклинания | ждать | изучить <id>")
    print("  говорить <npc_id> | торг | рецепты | варить <recipe_id> | использовать <item_id>")
    print("  банк [положить <медь> | снять <медь> | баланс]")
    print("  сохранить | загрузить | помощь | выход")


def cmd_status(state: GameState, registry) -> None:
    equip = _equipment_names(state, registry)
    known = [registry.by_id[s]["name"] for s in state.player.get("spells", []) if s in registry.by_id]
    set_info = _check_set_bonus(state, registry)
    set_name = set_info["bonus"].get("name", "") if set_info else None
    ui.show_status(state.player, equip, known, state.data.get("time"), set_name)


def cmd_look(state: GameState, registry, rng: random.Random) -> None:
    loc = registry.get(state.location_id)
    npcs = [(n["id"], n["name"]) for n in registry.of_type("npc").values() if n["location_id"] == loc["id"]]
    ui.show_location(loc["name"], loc["visible"], loc["connections"], npcs, state.data.get("time"))
    _maybe_hint(state, loc, rng)


def cmd_inventory(state: GameState, registry) -> None:
    inv = state.player.get("inventory", {})
    items = [(int(k), registry.by_id[int(k)]["name"], v) for k, v in sorted(inv.items(), key=lambda kv: int(kv[0]))]
    ui.show_inventory(items)


def cmd_search(state: GameState, registry, rng: random.Random) -> None:
    loc = registry.get(state.location_id)
    herbs = (loc.get("hidden") or {}).get("herbs", [])
    if not herbs:
        print("Здесь нечего искать.")
        return
    rules = _rules(state)
    bonus = state.player["stats"].get("WITS", 0) * rules.get("herb_wits_bonus", 0.0)
    if state.data.setdefault("flags", {}).get("kayla_hired"):
        bonus += rules.get("kayla_herb_bonus", 0.0)
    # Фаза дня для проверки условий сбора
    phase = state.data.get("time", {}).get("phase", "day")
    inv = state.player.setdefault("inventory", {})
    found = []
    for herb in herbs:
        herb_id = herb["id"]
        herb_data = registry.get(herb_id)
        # Проверка фазы: если у травы есть hidden.phase, сбор возможен только в нужную фазу
        if herb_data:
            herb_hidden = herb_data.get("hidden", {})
            required_phase = herb_hidden.get("phase")
            if required_phase and required_phase != phase:
                print(f"  ({herb_data['name']} можно собрать только при фазе «{required_phase}». Сейчас — «{phase}».)")
                continue
        chance = min(1.0, float(herb.get("chance", 0.0)) + bonus)
        if dice.check(chance, rng):
            key = str(herb_id)
            inv[key] = inv.get(key, 0) + 1
            found.append(registry.get(herb_id)["name"])
    if found:
        print("Найдено:", ", ".join(found))
    else:
        print("Вы долго шарите по кустам — ничего путного.")


def cmd_go(state: GameState, registry, rng: random.Random, to_id: int):
    res = movement.can_move(state.data["world_map"], state.location_id, to_id)
    if not res["ok"]:
        print("Нельзя:", res["reason"])
        return None
    rules = _rules(state)
    per_day = max(0, int(rules.get("provisions_per_day", 1)))
    days = max(1, math.ceil(res["days"]))  # 2.5 дня пути — это 3 дня и 3 ночи
    need = max(1, days * per_day)
    # Зимний множитель провизии
    if state.data["time"].get("season") == "winter":
        need *= int(rules.get("winter_provisions_mult", 2))
    if state.player.get("provisions", 0) < need:
        print(f"Не хватает провизии: нужно {need}, есть {state.player.get('provisions', 0)}.")
        return None
    state.data["current_location"] = to_id
    state.data["time"] = world_time.advance_time(state.data["time"], days, rules)
    state.player["provisions"] -= need
    print(f"Вы в пути {res['days']:.1f} дн. и прибываете на место (съедено провизии: {need}).")
    loc = registry.get(to_id)
    event = events.roll_event(loc, state.player, state.data["time"], rng.randint(0, 2**31 - 1))
    if event and event.get("type") == "ambush":
        print("\nЗасада!")
        outcome = combat_loop(state, registry, [registry.get(event["enemy_id"])], rng)
        return _after_combat(state, registry, outcome)
    return None


def cmd_fight(state: GameState, registry, rng: random.Random, enemy_id: int):
    tpl = registry.by_id.get(enemy_id)
    if not tpl or "hp" not in tpl or "damage" not in tpl:
        print("Это не противник.")
        return None
    outcome = combat_loop(state, registry, [tpl], rng)
    return _after_combat(state, registry, outcome)


def _apply_changes(state: GameState, changes: dict) -> None:
    if not changes:
        return
    p = state.player
    if "gold_copper" in changes:
        delta = changes["gold_copper"]
        p["gold_copper"] = p.get("gold_copper", 0) + delta
        word = "Получено" if delta >= 0 else "Уплачено"
        print(f"  {word}: {ui.money(abs(delta))}")
    if changes.get("fee_paid"):
        print(f"  (комиссия Гильдии удержана: {ui.money(changes['fee_paid'])})")
    if "xp" in changes:
        p["xp"] = p.get("xp", 0) + changes["xp"]
        print(f"  + опыт: {changes['xp']}")
    if "provisions" in changes:
        p["provisions"] = p.get("provisions", 0) + changes["provisions"]
    for name, value in (changes.get("set_flags") or {}).items():
        state.data.setdefault("flags", {})[name] = value
    inv = p.setdefault("inventory", {})
    for key, count in (changes.get("add_items") or {}).items():
        inv[str(key)] = inv.get(str(key), 0) + count
    for key, count in (changes.get("remove_items") or {}).items():
        k = str(key)
        inv[k] = max(0, inv.get(k, 0) - count)
        if inv[k] == 0:
            del inv[k]
    # Лояльность соратников
    loyalty_deltas = changes.get("loyalty_delta")
    if loyalty_deltas:
        player_loyalty = p.setdefault("loyalty", {})
        threshold = _rules(state).get("loyalty_leave_threshold", -50)
        for companion, delta in loyalty_deltas.items():
            result = loyalty.update_loyalty(player_loyalty, companion, delta, threshold)
            player_loyalty = result["loyalty"]
            p["loyalty"] = player_loyalty
            if result["left"]:
                print(f"  {companion} уходит из отряда (LOY {result['companion']} <= {threshold})!")
                party = state.data.get("party", [])
                if companion in party:
                    party.remove(companion)
                    state.data["party"] = party
            else:
                sign = "+" if delta >= 0 else ""
                print(f"  Лояльность {companion}: {sign}{delta} (теперь {player_loyalty.get(companion, 0)})")


def cmd_talk(state: GameState, registry, npc_id: str) -> None:
    try:
        npc = registry.get(int(npc_id))
    except ValueError:
        print("Укажите номер NPC.")
        return
    if npc.get("location_id") != state.location_id:
        print("Такого человека здесь нет.")
        return
    print(f"\n=== {npc['name']} ===")
    print(npc.get("visible", ""))
    print(npc.get("dialogues", {}).get("greeting", ""))
    flags = state.data.setdefault("flags", {})
    while True:
        options = dialogues.available_options(npc, state.player, flags)
        if not options:
            print("(Больше говорить не о чем.)")
            return
        for o in options:
            print(f"  [{o['id']}] {o['text']}")
        choice = ui.ask("ответ <id> | выход > ")
        if choice in ("", "выход", "q"):
            return
        res = dialogues.apply_choice(npc, choice, state.player, flags)
        if not res["ok"]:
            print(res["reason"])
            continue
        print(res["reply"])
        _apply_changes(state, res["changes"])


def cmd_trade(state: GameState, registry) -> None:
    traders = [n for n in registry.of_type("npc").values()
               if n.get("location_id") == state.location_id and n.get("trade")]
    if not traders:
        print("Здесь никто не торгует.")
        return
    npc = traders[0]
    trade = npc["trade"]
    stock = []
    for item_id in trade.get("stock", []):
        item = registry.get(item_id)
        stock.append((item_id, item["name"], economy.buy_price(item["price_copper"], npc, state.player)))
    print(f"\n=== {npc['name']} ===")
    ui.show_shop(npc["name"], stock)
    buys = set(trade.get("buys", []))
    if buys:
        print("Скупает:")
        for item_id in sorted(buys):
            item = registry.get(item_id)
            print(f"  [{item_id}] {item['name']} — {ui.money(economy.sell_price(item['price_copper'], npc, state.player))}")
    else:
        print("Ничего не скупает.")
    while True:
        try:
            line = ui.ask("купить <id> [n] | продать <id> [n] | выход > ")
        except (EOFError, KeyboardInterrupt):
            print()
            return
        parts = line.split()
        if not parts or parts[0] in ("выход", "q"):
            return
        cmd, rest = parts[0], parts[1:]
        if cmd not in ("купить", "продать") or not rest or not rest[0].isdigit():
            print("Формат: купить <id> [n] | продать <id> [n] | выход")
            continue
        item_id = int(rest[0])
        count = int(rest[1]) if len(rest) > 1 and rest[1].isdigit() else 1
        if count < 1:
            continue
        inv = state.player.setdefault("inventory", {})
        if cmd == "купить":
            if item_id not in trade.get("stock", []):
                print("Такого товара нет на прилавке.")
                continue
            item = registry.get(item_id)
            total = economy.buy_price(item["price_copper"], npc, state.player) * count
            if state.player.get("gold_copper", 0) < total:
                print("Не хватает денег.")
                continue
            state.player["gold_copper"] -= total
            inv[str(item_id)] = inv.get(str(item_id), 0) + count
            print(f"Куплено: {item['name']} x{count} за {ui.money(total)}")
        else:
            if item_id not in buys:
                print("Не скупает такой товар.")
                continue
            if inv.get(str(item_id), 0) < count:
                print("Нет столько в сумке.")
                continue
            item = registry.get(item_id)
            total = economy.sell_price(item["price_copper"], npc, state.player) * count
            fee_total = 0
            if trade.get("fee_on_sell"):
                fee_total = economy.apply_guild_fee(total, trade.get("fee", 0.0))
            payout = total - fee_total
            inv[str(item_id)] -= count
            if inv[str(item_id)] <= 0:
                del inv[str(item_id)]
            state.player["gold_copper"] = state.player.get("gold_copper", 0) + payout
            note = f" (комиссия: {ui.money(fee_total)})" if fee_total else ""
            print(f"Продано: {item['name']} x{count} за {ui.money(payout)}{note}")


def cmd_bank(state: GameState, registry) -> None:
    """Команда банк: положить <медь> | снять <медь> | баланс."""
    try:
        line = ui.ask("банк > ")
    except (EOFError, KeyboardInterrupt):
        print()
        return
    parts = line.split()
    if not parts or parts[0] in ("выход", "q"):
        return
    action = parts[0]
    rules = _rules(state)
    fee_rate = rules.get("bank_fee_rate", 0.05)
    min_fee = rules.get("bank_min_fee_copper", 50)

    if action == "положить" and len(parts) > 1 and parts[1].isdigit():
        amount = int(parts[1])
        res = economy.calculate_bank_deposit(amount, fee_rate, min_fee)
        if not res["ok"]:
            print(res["reason"])
            return
        if state.player.get("gold_copper", 0) < amount:
            print("Не хватает денег на кошельке.")
            return
        state.player["gold_copper"] -= amount
        state.player["bank_copper"] = state.player.get("bank_copper", 0) + res["net_copper"]
        print(f"Внесено: {ui.money(amount)}, комиссия: {ui.money(res['fee_copper'])}, на счету: {ui.money(state.player['bank_copper'])}")
    elif action == "снять" and len(parts) > 1 and parts[1].isdigit():
        amount = int(parts[1])
        if state.player.get("bank_copper", 0) < amount:
            print("Не хватает на банковском счёте.")
            return
        state.player["bank_copper"] -= amount
        state.player["gold_copper"] = state.player.get("gold_copper", 0) + amount
        print(f"Снято: {ui.money(amount)}, на кошельке: {ui.money(state.player['gold_copper'])}")
    elif action == "баланс":
        print(f"Кошелёк: {ui.money(state.player.get('gold_copper', 0))} | Банк: {ui.money(state.player.get('bank_copper', 0))}")
    else:
        print("Формат: банк [положить <медь> | снять <медь> | баланс]")


def cmd_recipes(state: GameState, registry) -> None:
    rows = []
    for recipe in registry.of_type("recipe").values():
        inputs = ", ".join(
            f"{registry.by_id[int(k)]['name']} x{v}" if int(k) in registry.by_id else f"{k} x{v}"
            for k, v in recipe["inputs"].items()
        )
        rows.append((recipe["id"], recipe["name"], recipe["station"], inputs))
    ui.show_recipes(rows)


def cmd_craft(state: GameState, registry, recipe_id: int) -> None:
    recipe = registry.by_id.get(recipe_id)
    if not recipe or "output_id" not in recipe:
        print("Такого рецепта нет.")
        return
    loc = registry.get(state.location_id)
    stations = (loc.get("hidden") or {}).get("stations", [])
    station = recipe.get("station", "")
    if station not in stations:
        print(f"Здесь нет нужной станции («{station}»).")
        return
    inv = state.player.setdefault("inventory", {})
    res = crafting.craft(recipe, inv, station)
    if not res["ok"]:
        print("Нельзя:", res["log"][0])
        return
    for key, count in res["consumed"].items():
        inv[key] = inv.get(key, 0) - count
        if inv[key] <= 0:
            del inv[key]
    for key, count in res["produced"].items():
        inv[key] = inv.get(key, 0) + count
    print(recipe.get("visible", ""))
    print(f"  Готово: {registry.by_id[int(recipe['output_id'])]['name']}")


def cmd_use(state: GameState, registry, item_id: int):
    inv = state.player.get("inventory", {})
    if str(item_id) not in inv:
        print("Этого нет в сумке.")
        return None
    item = registry.by_id.get(item_id)
    if not item or "effects" not in item:
        print("Это не годится ни в пищу, ни в питьё.")
        return None
    if item.get("kind") == "bottle":
        print("Пустая склянка. Нечего пить.")
        return None
    p = state.player
    print(item.get("visible", ""))
    for key, value in item["effects"].items():
        if key == "hp":
            p["hp"] = max(0, min(p["hp_max"], p["hp"] + value))
            print(f"  HP: {p['hp']}/{p['hp_max']}")
        elif key == "mp":
            p["mp"] = max(0, min(p["mp_max"], p["mp"] + value))
            print(f"  MP: {p['mp']}/{p['mp_max']}")
        elif key == "provisions":
            p["provisions"] = p.get("provisions", 0) + value
            print(f"  Провизия: {p['provisions']}")
    toxicity = item.get("toxicity", 0)
    if toxicity:
        p["hp"] = max(0, p["hp"] - toxicity)  # без пола в 1 HP: смерть есть смерть
        print(f"  Мутит... ({toxicity} HP)")
    key = str(item_id)
    inv[key] -= 1
    if inv[key] <= 0:
        del inv[key]
    if p["hp"] <= 0:
        # диздок §6.1: «зелье ужасного качества — смертельный яд»
        return _game_over(state, registry, reason="Зелье оказалось смертельным ядом. Тьма.")
    return None


def cmd_spells_list(state: GameState, registry) -> None:
    rows = []
    for spell_id in state.player.get("spells", []):
        s = registry.by_id.get(spell_id)
        if s:
            cost = " + ".join(f"{v} {k.upper()}" for k, v in s["cost"].items())
            rows.append((s["id"], s["name"], cost, s["visible"]))
    ui.show_spells(rows)


def cmd_wait(state: GameState, registry) -> None:
    """Отдых: прокручивает время на полдня (смена фазы).
    Восстанавливает HP/MP при наличии провизии."""
    time_state = state.data["time"]
    phase = time_state.get("phase", "day")
    rules = _rules(state)

    new_time = world_time.advance_time(time_state, 0.5, rules)
    crossed_midnight = new_time["day"] > time_state.get("day", 1)

    # Расход провизии при переходе через полночь
    if crossed_midnight:
        per_day = max(0, int(rules.get("provisions_per_day", 1)))
        need = max(1, per_day)
        if time_state.get("season") == "winter":
            need *= int(rules.get("winter_provisions_mult", 2))
        if state.player.get("provisions", 0) < need:
            print("Не хватает провизии, чтобы переждать ночь.")
            return None
        state.player["provisions"] -= need
        print(f"Ночь прошла. Провизия: {state.player['provisions']}.")
    else:
        print("Ждёте до вечера…")

    state.data["time"] = new_time

    # Восстановление HP/MP при наличии провизии
    if state.player.get("provisions", 0) > 0:
        p = state.player
        p["hp"] = min(p["hp_max"], p["hp"] + 5)
        p["mp"] = min(p["mp_max"], p["mp"] + 3)
        print(f"  Отдохнули: HP {p['hp']}/{p['hp_max']}, MP {p['mp']}/{p['mp_max']}")
    else:
        print("Провизия на исходе — отдых минимален.")
    return None


def cmd_inspect(state: GameState, registry, item_id: int) -> None:
    """Осмотр сущности: предмет из сумки, враг, или локация по ID."""
    rules = _rules(state)
    wits = state.player["stats"].get("WITS", 0)

    # Сначала ищем в инвентаре
    inv = state.player.get("inventory", {})
    if str(item_id) in inv:
        entity = registry.by_id.get(item_id)
        if entity:
            res = perception.inspect_entity(entity, wits, rules, rng.randint(0, 2**31 - 1))
            print(f"\n=== {entity['name']} ===")
            print(entity.get("visible", ""))
            if res["revealed"]:
                print(f"  (Смекалка подсказывает: {res['hint']})")
            return

    # Ищем среди врагов (по ID)
    enemy = registry.by_id.get(item_id)
    if enemy and "hp" in enemy and "damage" in enemy:
        res = perception.inspect_entity(enemy, wits, rules, rng.randint(0, 2**31 - 1))
        print(f"\n=== {enemy['name']} ===")
        print(enemy.get("visible", ""))
        if res["revealed"]:
            print(f"  (Смекалка подсказывает: {res['hint']})")
        return

    print("Неизвестная сущность.")


# ---------------- точка входа ----------------

def _main_loop(state: GameState, registry, rng: random.Random) -> None:
    """Основной игровой цикл."""
    print("\nОрмар. Без интерфейса.")
    cmd_help()

    while True:
        try:
            line = ui.ask()
        except (EOFError, KeyboardInterrupt):
            print("\nВыход.")
            return
        if not line:
            continue
        # Проверка победы
        if state.data.get("flags", {}).get("barony_bought"):
            ui.show_victory(state.player)
            while True:
                print("[н] — начать заново | [пр] — продолжить свободную игру | [в] — выйти")
                choice = ui.ask("выбор > ").lower()
                if choice in ("н", "n", "новая"):
                    fresh = GameState.new(ROOT / "data" / "new_game.json")
                    _ensure_world(fresh, registry)
                    _main_loop(fresh, registry, rng)
                    return
                if choice in ("пр", "continue", "дальше"):
                    break
                if choice in ("в", "q", "выход"):
                    return

        parts = line.split()
        cmd, args = parts[0], parts[1:]

        if cmd in ("выход", "exit", "quit"):
            return
        elif cmd == "помощь":
            cmd_help()
        elif cmd == "статус":
            cmd_status(state, registry)
        elif cmd == "осмотреться":
            cmd_look(state, registry, rng)
        elif cmd == "карта":
            ui.show_map(state.data["world_map"])
        elif cmd == "сумка":
            cmd_inventory(state, registry)
        elif cmd == "заклинания":
            cmd_spells_list(state, registry)
        elif cmd == "ждать":
            cmd_wait(state, registry)
        elif cmd == "изучить" and args and args[0].isdigit():
            cmd_inspect(state, registry, int(args[0]))
        elif cmd == "рецепты":
            cmd_recipes(state, registry)
        elif cmd == "банк":
            cmd_bank(state, registry)
        elif cmd == "искать":
            cmd_search(state, registry, rng)
        elif cmd == "торг":
            cmd_trade(state, registry)
        elif cmd == "идти" and args and args[0].isdigit():
            new_state = cmd_go(state, registry, rng, int(args[0]))
            if new_state:
                state = new_state
        elif cmd == "бой" and args and args[0].isdigit():
            new_state = cmd_fight(state, registry, rng, int(args[0]))
            if new_state:
                state = new_state
        elif cmd == "говорить" and args:
            cmd_talk(state, registry, args[0])
        elif cmd == "варить" and args and args[0].isdigit():
            cmd_craft(state, registry, int(args[0]))
        elif cmd == "использовать" and args and args[0].isdigit():
            new_state = cmd_use(state, registry, int(args[0]))
            if new_state:
                state = new_state
        elif cmd == "сохранить":
            state.save(SAVE_PATH)
            print("Сохранено:", SAVE_PATH)
        elif cmd == "загрузить":
            if SAVE_PATH.exists():
                state = GameState.load(SAVE_PATH)
                _ensure_world(state, registry)
                print("Загружено.")
            else:
                print("Сохранений нет.")
        else:
            print("Неизвестная команда. Введите 'помощь'.")


def main() -> None:
    data_dir = ROOT / "data"
    total, errors = validate_all(data_dir)
    if errors:
        print(f"❌ Ошибок в данных: {len(errors)}")
        for e in errors[:10]:
            print("  ", e)
        return
    print(f"✅ Данные валидны ({total} сущностей)")

    registry = load_all(data_dir)
    state = GameState.new(data_dir / "new_game.json")
    _ensure_world(state, registry)

    rng = random.Random()
    if len(sys.argv) > 2 and sys.argv[1] == "--seed":
        try:
            rng = random.Random(int(sys.argv[2]))
        except ValueError:
            pass

    _main_loop(state, registry, rng)


if __name__ == "__main__":
    main()
