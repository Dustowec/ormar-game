ТЗ на разработку «Ормар: Без интерфейса»
Версия: 0.1 (MVP-каркас)
Исполнитель: ИИ-агент
Стек: Python 3.11+, только стандартная библиотека (json, random, pathlib, typing, dataclasses), VS Code на Windows.
Точка входа: game/main.py

1. Цель и рамки
Собрать играбельный каркас пошаговой RPG, где:

Весь контент — JSON, код — только механика.

Модули systems/* — «чёрные ящики» с чистыми функциями (без глобального состояния).

Единственный «дирижёр» — main.py, который соединяет state, ui и systems.

Уже на MVP работают: загрузка данных, валидация, старт новой игры, перемещение по карте, пошаговый бой, торговля, крафт, сохранение/загрузка.

Вне рамок MVP (этапы 7–9): полноценный бестиарий 40+ заклинаний, сезоны, пантеон, феодальная вертикаль, банк, loyalty.

2. Жёсткие архитектурные инварианты (нарушать нельзя)
#	Правило	Как проверяется
1	1 ID = 1 JSON-файл, имя = {ID}.json	validator.py
2	ID уникальны глобально по всем папкам	validator.py
3	ID соответствуют диапазону папки (см. §3)	validator.py
4	systems/* не импортируют друг друга и state/loader. Разрешён только dice.py (и typing/dataclasses/random).	Ревью + тест test_isolation.py
5	systems/* не читают/пишут файлы и не меняют аргументы на месте	Ревью
6	ui.py не содержит игровой логики, только ввод/вывод; читает только поле visible и «безопасные» поля (name, price, hp_current, mp_current)	Ревью
7	Никакой «магии» в коде: все числа урона/цены/шансы — из JSON	Ревью
8	Вся связь систем — через main.py	Ревью
Единственное разрешённое расширение архитектуры: добавление systems/spells.py как отдельного «чёрного ящика». Он не импортируется другими системами; main.py передаёт результат spells.resolve(...) в combat как параметр spell_effects.

3. Расширенная структура проекта
game/
├── data/
│   ├── new_game.json
│   ├── npcs/         (6000–6999)
│   ├── enemies/      (5000–5999)
│   ├── weapons/      (1000–1999)
│   ├── armors/       (2000–2999)
│   ├── consumables/  (3000–3999)
│   ├── food/         (4000–4999)
│   ├── recipes/      (8000–8999)
│   ├── locations/    (7000–7999)
│   ├── spells/       (9000–9999)
│   ├── drop/         (10000–10999)
│   ├── loot/         (11000–11999)
│   ├── herbs/        (12000–12999)
│   └── modifiers/    (13000–13999)
├── saves/
├── core/
│   ├── schemas.py
│   ├── validator.py
│   ├── loader.py
│   └── state.py
├── systems/
│   ├── dice.py
│   ├── worldgen.py
│   ├── movement.py
│   ├── combat.py
│   ├── spells.py
│   ├── economy.py
│   ├── crafting.py
│   ├── dialogues.py
│   └── events.py
├── tests/
│   └── test_isolation.py
├── ui.py
└── main.py

4. Схемы данных (минимально достаточные для MVP)
Реализуются в core/schemas.py. Ключ, оканчивающийся на ?, — опциональный.

4.1. weapon
id: int, name: str, weapon_type: str, slot: str, damage: [int,int],
durability: int, price_copper: int, visible: str, hidden: dict, tags?: list
weapon_type ∈ {sword, axe, mace, spear, bow, crossbow, heavy_crossbow}
slot ∈ {main_hand, two_handed, offhand, ranged}
4.2. armor
id: int, name: str, set_id: str, slot: str, armor: int, price_copper: int,
visible: str, hidden: dict, tags?: list
slot ∈ {chest, legs, boots, gloves, head, offhand}
4.3. enemy
id: int, name: str, level: int, hp: int, stats: dict, armor: int,
damage: [int,int], tags: list, environment_tags?: list,
drop_id?: int, spells?: list, visible: str, hidden: dict
stats = {"STR":int,"AGI":int,"CON":int,"WITS":int}
4.4. drop_table
id: int, entries: [ {item_id:int, chance: float, min:int, max:int, liquid?: bool} ]
4.5. location
id: int, name: str, kind: str, environment_tags: list, connections: list,
encounters?: list, visible: str, hidden: dict
4.6. consumable / food
id: int, name: str, kind: str, price_copper: int, effects: dict,
toxicity?: int, is_liquid?: bool, visible: str
4.7. recipe
id: int, name: str, inputs: dict, output_id: int, station: str,
visible: str
4.8. npc
id: int, name: str, role: str, location_id: int, dialogues: dict,
trade?: dict, visible: str
4.9. spell
id: int, name: str, school: str, tier: int, cost: dict, damage: int,
target_type: str, restrictions: list, visible: str
4.10. new_game.json
{
  "version": 1,
  "player": {"name": "Бурт", "level": 1, "xp": 0,
             "stats": {"STR":8,"AGI":6,"CON":7,"WITS":6},
             "hp": 100, "hp_max": 100, "mp": 20, "mp_max": 20,
             "inventory": [...], "equipment": {...}, "gold_copper": 0},
  "party": ["Бурт"],
  "current_location": 7001,
  "world_map": {"nodes": {}, "edges": []},
  "time": {"day": 1, "season": "summer", "phase": "day"},
  "flags": {}
}

5. Контракты модулей («чёрные ящики»)
Все функции — чистые, возвращают новый dict/примитивы, не мутируют вход.

dice.py
roll(dice: str) -> int                      # "2d6", "1d20", "d6"
check(chance: float) -> bool                # 0.0..1.0
check_stat(value: int, dc: int) -> bool     # d20 + mod >= dc
worldgen.py
generate_world(location_templates: list, seed: int) -> dict
# -> {"nodes": {id: {...}}, "edges": [{"from":id,"to":id,"km":float}]}
movement.py
can_move(world_map: dict, from_id: int, to_id: int) -> dict
# -> {"ok": bool, "reason": str, "days": float}
combat.py
resolve_attack(attacker: dict, defender: dict, weapon: dict,
               context: dict) -> dict
# -> {"hit": bool, "damage": int, "log": [str], "hp_left": int}

run_round(party: list, enemies: list, actions: dict,
          context: dict) -> dict
# -> {"log": [str], "party": [...], "enemies": [...], "finished": bool}
context содержит: environment_tags, phase (day/night), rng_seed, spell_effects (dict от main).
spells.py
can_cast(spell: dict, caster: dict, target: dict, context: dict) -> dict
# -> {"ok": bool, "reason": str}

resolve(spell: dict, caster: dict, targets: list,
        context: dict) -> dict
# -> {"cost_hp": int, "cost_mp": int, "damage": list[int],
#     "heal": list[int], "log": [str]}
economy.py
buy_price(base_copper: int, npc: dict, player: dict) -> int
sell_price(base_copper: int, npc: dict, player: dict) -> int
apply_guild_fee(copper: int, fee: float) -> int
crafting.py
can_craft(recipe: dict, inventory: dict, station: str) -> dict
craft(recipe: dict, inventory: dict, station: str) -> dict
# -> {"ok": bool, "consumed": dict, "produced": dict, "log": [str]}
dialogues.py
available_options(npc: dict, player: dict, flags: dict) -> list
apply_choice(npc: dict, option_id: str, player: dict,
             flags: dict) -> dict
events.py
roll_event(location: dict, player: dict, time: dict,
           rng_seed: int) -> dict | None

6. План разработки по фазам
Каждая фаза закрывается Definition of Done: валидатор проходит, тесты зелёные, main.py запускается, фаза играбельна.

Фаза 0 — Каркас и данные (0.5 дня)
schemas.py, validator.py, loader.py, dice.py

2–3 примера JSON на каждую папку (по одному предмету/врагу/локации)

DoD: python -m game.core.validator → «OK, N сущностей», loader собирает Registry, дубли ID ловятся.

Фаза 1 — Старт игры и сохранения (0.5 дня)
new_game.json, state.py (GameState.new/save/load), ui.py, main.py с командами: статус, осмотреться, сохранить, загрузить, выход.

DoD: новая игра → осмотр стартовой локации → save → exit → load → состояние идентично.

Фаза 2 — Мир и перемещение (1 день)
worldgen.py (генерация из locations/), movement.py

Команды: карта, идти <id>.

DoD: генерация детерминирована по seed; переход между узлами тратит день и провизию.

Фаза 3 — Бой (1.5 дня)
combat.py, spells.py (заглушки-каст минимальные: 1–2 заклинания школы Огня)

Команда бой <enemy_id>, пошаговые действия: атака / защита / бегство / каст.

DoD: бой с Каменной крысой до победы/поражения; лог читаемый; лут падает по drop_id.

Фаза 4 — Экономика (1 день)
economy.py, торговля у NPC, комиссия Гильдии 20%.

DoD: купля/продажа у Приказчика Бастиона, комиссия удерживается.

Фаза 5 — Крафт и травы (1 день)
crafting.py, herbs/, recipes/, проверка empty_bottle и токсичности.

DoD: варка «Целебной мази Кайлы» у очага в хибаре Гарта.

Фаза 6 — NPC и диалоги (1 день)
dialogues.py, 3–4 NPC (Приказчик, Трактирщик, Гарт, Кайла).

DoD: ветка найма Кайлы, сдача контракта.

Фаза 7 — События и сезоны (1 день)
events.py, теги environment_tags влияют на каст (spells.can_cast).

Фаза 8 — Балансировка и контент (2–3 дня)
Наполнение бестиария, арсенала, 40 заклинаний, loyalty, банк, феодальная вертикаль.

7. Стартовый код
game/core/schemas.py
"""Единый источник правды о полях JSON-сущностей."""
from typing import Any

# Спец-типы: [int, int] -> кортеж из двух int; "int>=0" -> неотрицательный int
SCHEMAS: dict[str, dict[str, Any]] = {
    "weapon": {
        "id": int, "name": str, "weapon_type": str, "slot": str,
        "damage": [int, int], "durability": int, "price_copper": int,
        "visible": str, "hidden": dict, "tags?": list,
    },
    "armor": {
        "id": int, "name": str, "set_id": str, "slot": str,
        "armor": int, "price_copper": int, "visible": str,
        "hidden": dict, "tags?": list,
    },
    "enemy": {
        "id": int, "name": str, "level": int, "hp": int, "stats": dict,
        "armor": int, "damage": [int, int], "tags": list,
        "environment_tags?": list, "drop_id?": int, "spells?": list,
        "visible": str, "hidden": dict,
    },
    "drop_table": {
        "id": int, "entries": list,
    },
    "location": {
        "id": int, "name": str, "kind": str, "environment_tags": list,
        "connections": list, "encounters?": list, "visible": str,
        "hidden": dict,
    },
    "consumable": {
        "id": int, "name": str, "kind": str, "price_copper": int,
        "effects": dict, "toxicity?": int, "is_liquid?": bool,
        "visible": str,
    },
    "food": {
        "id": int, "name": str, "price_copper": int, "effects": dict,
        "visible": str,
    },
    "recipe": {
        "id": int, "name": str, "inputs": dict, "output_id": int,
        "station": str, "visible": str,
    },
    "npc": {
        "id": int, "name": str, "role": str, "location_id": int,
        "dialogues": dict, "trade?": dict, "visible": str,
    },
    "spell": {
        "id": int, "name": str, "school": str, "tier": int,
        "cost": dict, "damage": int, "target_type": str,
        "restrictions": list, "visible": str,
    },
    "loot": {
        "id": int, "name": str, "price_copper": int, "is_liquid?": bool,
        "visible": str,
    },
    "herb": {
        "id": int, "name": str, "category": str, "price_copper": int,
        "visible": str, "hidden": dict,
    },
    "modifier": {
        "id": int, "name": str, "kind": str, "effects": dict,
        "visible": str,
    },
}

# Папка -> тип сущности + допустимый диапазон ID
FOLDER_SPEC: dict[str, tuple[str, int, int]] = {
    "weapons":     ("weapon",       1000,  1999),
    "armors":      ("armor",        2000,  2999),
    "consumables": ("consumable",   3000,  3999),
    "food":        ("food",         4000,  4999),
    "enemies":     ("enemy",        5000,  5999),
    "npcs":        ("npc",          6000,  6999),
    "locations":   ("location",     7000,  7999),
    "recipes":     ("recipe",       8000,  8999),
    "spells":      ("spell",        9000,  9999),
    "drop":        ("drop_table",  10000, 10999),
    "loot":        ("loot",        11000, 11999),
    "herbs":       ("herb",        12000, 12999),
    "modifiers":   ("modifier",    13000, 13999),
}

game/core/validator.py
"""Валидатор JSON по схемам и проверка уникальности ID."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from .schemas import SCHEMAS, FOLDER_SPEC


def _type_ok(value: Any, expected: Any) -> bool:
    if isinstance(expected, list) and len(expected) == 2:
        return (isinstance(value, list) and len(value) == 2
                and all(isinstance(v, expected[0]) for v in value))
    if isinstance(expected, type):
        # bool — подкласс int, поэтому отсекаем отдельно
        if isinstance(value, bool) and expected is not bool:
            return False
        return isinstance(value, expected)
    return True


def validate_entity(entity_type: str, data: dict) -> list[str]:
    errors: list[str] = []
    schema = SCHEMAS.get(entity_type)
    if not schema:
        return [f"нет схемы для типа '{entity_type}'"]
    for key, expected in schema.items():
        optional = key.endswith("?")
        real_key = key.rstrip("?")
        if real_key not in data:
            if not optional:
                errors.append(f"отсутствует обязательное поле '{real_key}'")
            continue
        if not _type_ok(data[real_key], expected):
            errors.append(
                f"поле '{real_key}': ожидался {expected}, получено {type(data[real_key]).__name__}"
            )
    extra = set(data) - {k.rstrip("?") for k in schema}
    if extra:
        errors.append(f"лишние поля: {sorted(extra)}")
    return errors


def validate_all(data_dir: Path) -> tuple[int, list[str]]:
    seen_ids: dict[int, Path] = {}
    errors: list[str] = []
    count = 0
    for folder, (etype, lo, hi) in FOLDER_SPEC.items():
        sub = data_dir / folder
        if not sub.exists():
            continue
        for path in sorted(sub.glob("*.json")):
            count += 1
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                errors.append(f"{path}: невалидный JSON ({e})")
                continue
            for err in validate_entity(etype, data):
                errors.append(f"{path.name}: {err}")
            eid = data.get("id")
            if not isinstance(eid, int):
                errors.append(f"{path.name}: id должен быть int")
                continue
            if not (lo <= eid <= hi):
                errors.append(f"{path.name}: id={eid} вне диапазона {lo}..{hi}")
            if eid in seen_ids:
                errors.append(
                    f"дубль id={eid}: {path.name} и {seen_ids[eid].name}"
                )
            else:
                seen_ids[eid] = path
    return count, errors


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent / "data"
    total, errs = validate_all(root)
    if errs:
        print(f"❌ Найдено {len(errs)} ошибок:")
        for e in errs:
            print("  ", e)
        raise SystemExit(1)
    print(f"✅ OK, {total} сущностей валидны")

game/core/loader.py
"""Загрузка всех JSON в реестр по ID."""
from __future__ import annotations
import json
from pathlib import Path
from .schemas import FOLDER_SPEC


class Registry:
    def __init__(self) -> None:
        self.by_id: dict[int, dict] = {}
        self.by_type: dict[str, dict[int, dict]] = {}

    def add(self, entity_type: str, entity: dict) -> None:
        eid = entity["id"]
        if eid in self.by_id:
            raise ValueError(f"дубль id={eid}")
        self.by_id[eid] = entity
        self.by_type.setdefault(entity_type, {})[eid] = entity

    def get(self, entity_id: int) -> dict:
        return self.by_id[entity_id]

    def of_type(self, entity_type: str) -> dict[int, dict]:
        return self.by_type.get(entity_type, {})


def load_all(data_dir: Path) -> Registry:
    reg = Registry()
    for folder, (etype, _, _) in FOLDER_SPEC.items():
        sub = data_dir / folder
        if not sub.exists():
            continue
        for path in sorted(sub.glob("*.json")):
            reg.add(etype, json.loads(path.read_text(encoding="utf-8")))
    return reg

game/systems/dice.py
"""Кубики и вероятности. Единственный модуль, который можно импортировать везде."""
from __future__ import annotations
import random
import re

_DICE_RE = re.compile(r"^(\d*)d(\d+)$", re.IGNORECASE)


def roll(dice: str, rng: random.Random | None = None) -> int:
    r = rng or random
    m = _DICE_RE.match(dice.replace(" ", ""))
    if not m:
        raise ValueError(f"неверный формат кубика: {dice!r}")
    n = int(m.group(1) or 1)
    faces = int(m.group(2))
    return sum(r.randint(1, faces) for _ in range(n))


def check(chance: float, rng: random.Random | None = None) -> bool:
    if not 0.0 <= chance <= 1.0:
        raise ValueError("chance вне [0, 1]")
    return (rng or random).random() < chance


def check_stat(value: int, dc: int, rng: random.Random | None = None) -> bool:
    return roll("1d20", rng) + value >= dc

game/systems/combat.py
"""Пошаговый бой. Чистая функция, без глобального состояния."""
from __future__ import annotations
from . import dice


def _avg(dmg_range: list[int]) -> int:
    return (dmg_range[0] + dmg_range[1]) // 2


def resolve_attack(
    attacker: dict, defender: dict, weapon: dict,
    context: dict,
) -> dict:
    rng = context.get("rng")
    log: list[str] = []
    # попадание
    hit_chance = 0.65 + (attacker["stats"]["AGI"] - defender["stats"]["AGI"]) * 0.03
    hit_chance = max(0.05, min(0.95, hit_chance))
    if not dice.check(hit_chance, rng):
        log.append(f"{attacker['name']} промахивается.")
        return {"hit": False, "damage": 0, "log": log,
                "hp_left": defender["hp"]}

    base = dice.roll(f"1d{weapon['damage'][1] - weapon['damage'][0] + 1}", rng)
    damage = weapon["damage"][0] + base - 1
    armor = defender.get("armor", 0)
    damage = max(1, damage - armor)
    hp_left = max(0, defender["hp"] - damage)
    log.append(f"{attacker['name']} бьёт {defender['name']} на {damage} "
               f"(HP: {hp_left}/{defender['hp_max']}).")
    return {"hit": True, "damage": damage, "log": log, "hp_left": hp_left}


def run_round(
    party: list, enemies: list, actions: dict, context: dict,
) -> dict:
    """actions: {"<id_бойца>": {"type": "attack", "target": int}}"""
    log: list[str] = []
    party = [dict(p) for p in party]
    enemies = [dict(e) for e in enemies]
    # ходы игрока
    for actor in party:
        act = actions.get(str(actor["id"]))
        if not act:
            continue
        target = next((e for e in enemies if e["id"] == act.get("target")
                       and e["hp"] > 0), None)
        if target is None:
            continue
        res = resolve_attack(actor, target, actor["weapon"], context)
        log.extend(res["log"])
        target["hp"] = res["hp_left"]
    # ходы врагов
    for enemy in enemies:
        if enemy["hp"] <= 0:
            continue
        target = next((p for p in party if p["hp"] > 0), None)
        if target is None:
            break
        res = resolve_attack(enemy, target, enemy["weapon"], context)
        log.extend(res["log"])
        target["hp"] = res["hp_left"]

    finished = all(e["hp"] <= 0 for e in enemies) or all(p["hp"] <= 0 for p in party)
    return {"log": log, "party": party, "enemies": enemies,
            "finished": finished,
            "victory": all(e["hp"] <= 0 for e in enemies)}

game/core/state.py
"""Управление состоянием мира и save/load."""
from __future__ import annotations
import json
from pathlib import Path


class GameState:
    def __init__(self, data: dict) -> None:
        self.data = data

    # --- создание ---
    @classmethod
    def new(cls, template_path: Path) -> "GameState":
        return cls(json.loads(template_path.read_text(encoding="utf-8")))

    # --- доступ ---
    @property
    def player(self) -> dict:
        return self.data["player"]

    @property
    def location_id(self) -> int:
        return self.data["current_location"]

    # --- сохранение ---
    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(self.data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    @classmethod
    def load(cls, path: Path) -> "GameState":
        return cls(json.loads(path.read_text(encoding="utf-8")))

game/ui.py
"""Консольный ввод/вывод. Никакой игровой логики."""
from __future__ import annotations


def say(msg: str) -> None:
    print(msg)


def show_location(loc_visible: str, name: str, exits: list[int]) -> None:
    print(f"\n=== {name} ===")
    print(loc_visible)
    if exits:
        print("Выходы:", ", ".join(str(e) for e in exits))


def ask(prompt: str = "> ") -> str:
    return input(prompt).strip()


def show_status(player: dict) -> None:
    print(f"\n{player['name']} | HP {player['hp']}/{player['hp_max']} | "
          f"MP {player['mp']}/{player['mp_max']} | "
          f"медь: {player['gold_copper']}")

game/main.py
"""Дирижёр: связывает core, systems и ui."""
from __future__ import annotations
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from core.loader import load_all
from core.state import GameState
from core.validator import validate_all
from systems import combat, dice, movement
import ui


def cmd_help() -> None:
    print("Команды: статус | осмотреться | идти <id> | бой <enemy_id> | "
          "сохранить | загрузить | помощь | выход")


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
    rng = random.Random()

    print("\nОрмар. Без интерфейса.")
    cmd_help()

    while True:
        try:
            line = ui.ask().strip()
        except (EOFError, KeyboardInterrupt):
            print("\nВыход.")
            return

        if not line:
            continue
        parts = line.split()
        cmd, args = parts[0], parts[1:]

        if cmd in ("выход", "exit", "quit"):
            return
        elif cmd == "помощь":
            cmd_help()
        elif cmd == "статус":
            ui.show_status(state.player)
        elif cmd == "осмотреться":
            loc = registry.get(state.location_id)
            ui.show_location(loc["visible"], loc["name"], loc["connections"])
        elif cmd == "идти" and args:
            to_id = int(args[0])
            res = movement.can_move(state.data["world_map"],
                                    state.location_id, to_id)
            if not res["ok"]:
                print("Нельзя:", res["reason"])
            else:
                state.data["current_location"] = to_id
                state.data["time"]["day"] += int(res["days"]) or 1
                print(f"Вы идёте {res['days']:.1f} дн. и прибываете.")
        elif cmd == "бой" and args:
            enemy_tpl = registry.get(int(args[0]))
            enemy = dict(enemy_tpl)
            enemy["id"] = enemy_tpl["id"]
            enemy["hp_max"] = enemy["hp"]
            enemy["weapon"] = {"damage": enemy["damage"]}
            party = [{
                "id": 1, "name": state.player["name"],
                "hp": state.player["hp"], "hp_max": state.player["hp_max"],
                "stats": state.player["stats"], "armor": 2,
                "weapon": {"damage": [4, 6]},
            }]
            print(f"Бой с {enemy['name']}!")
            while True:
                act = ui.ask("атака / бежать > ")
                if act == "бежать":
                    print("Вы отступаете.")
                    break
                actions = {"1": {"type": "attack", "target": enemy["id"]}}
                res = combat.run_round(party, [enemy], actions,
                                       {"rng": rng, "phase": "day",
                                        "environment_tags": []})
                for line_log in res["log"]:
                    print(line_log)
                party, enemy = res["party"], res["enemies"][0]
                if res["finished"]:
                    print("Победа!" if res["victory"] else "Поражение…")
                    break
        elif cmd == "сохранить":
            path = ROOT / "saves" / "slot1.json"
            state.save(path)
            print("Сохранено:", path)
        elif cmd == "загрузить":
            path = ROOT / "saves" / "slot1.json"
            if path.exists():
                state = GameState.load(path)
                print("Загружено.")
            else:
                print("Сохранений нет.")
        else:
            print("Неизвестная команда. Введите 'помощь'.")


if __name__ == "__main__":
    main()

game/systems/movement.py (заглушка для Фазы 2)
def can_move(world_map: dict, from_id: int, to_id: int) -> dict:
    edges = world_map.get("edges", [])
    for e in edges:
        if {e["from"], e["to"]} == {from_id, to_id}:
            return {"ok": True, "reason": "", "days": e.get("km", 10) / 30.0}
    # если графа нет — разрешаем прямые связи по data/locations
    return {"ok": True, "reason": "", "days": 1.0}

Примеры данных
game/data/weapons/1001.json
{
  "id": 1001, "name": "Ржавый меч", "weapon_type": "sword",
  "slot": "main_hand", "damage": [4, 6], "durability": 20,
  "price_copper": 15, "tags": ["sword"],
  "visible": "Ржавый меч с зазубринами; рукоять обмотана кожей на честном слове.",
  "hidden": {"durability_drain_multiplier": 2.0, "infection_chance": 0.1}
}

game/data/locations/7001.json
{
  "id": 7001, "name": "Пещера у ледяного ручья", "kind": "start",
  "environment_tags": ["damp", "underground"],
  "connections": [7002],
  "visible": "Своды пещеры сочатся ледяной водой. Где-то капает. Пахнет сыростью и мокрым камнем.",
  "hidden": {"ambient_light": 0.1, "noise_level": 5}
}

game/data/new_game.json — см. §4.10

8. Тестирование
game/tests/test_isolation.py — проверяет, что systems/* не импортируют друг друга (кроме dice) и не трогают core:
import ast, pathlib
ALLOWED = {"dice"}
SYSTEMS = pathlib.Path("game/systems")

def test_no_cross_imports():
    for py in SYSTEMS.glob("*.py"):
        if py.name in ("dice.py", "__init__.py"):
            continue
        tree = ast.parse(py.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                if node.module and node.module.split(".")[-1] not in ALLOWED:
                    assert not node.module.startswith("core"), \
                        f"{py.name} импортирует core"
                    assert node.module.split(".")[-1] not in {
                        p.stem for p in SYSTEMS.glob("*.py")
                    } - {py.stem, "dice"}, \
                        f"{py.name} импортирует другую систему"

Плюс тесты:

test_dice.py — roll("2d6") в диапазоне 2..12;

test_validator.py — битые сущности ловятся;

test_state.py — save/load идемпотентен.

Запуск: python -m pytest game/tests -q.

9. Правила работы ИИ-агента (обязательно)
Одна фаза — один PR. Не начинать следующую, пока DoD предыдущей не закрыт.

Никаких «архитектурных улучшений» без запроса. Контракты §5 — неизменны; если не хватает данных, добавлять опциональные поля в схему и обсуждать, а не менять контракт.

Каждое новое правило — тест. Минимум 1 тест на новую функцию в systems/*.

Не добавлять зависимости вне стандартной библиотеки + pytest.

Валидатор запускается перед каждым коммитом. Красный валидатор = не мержим.

Формат ответа агента: что сделано → какие файлы изменены → как проверено (команды + вывод) → что осталось.

Никакой бизнес-логики в ui.py и main.py (в main.py допустима только «склейка»).

Стиль: from __future__ import annotations, type hints, docstrings на русском, pathlib вместо os.path.

Если данных в JSON не хватает — сообщать блокер, а не хардкодить в системе.

ui.py — только контракт (view-dict → отображение). Никакой логики.

main.py — тонкий CLI-цикл. Вся логика команд — в engine.py.

systems/* возвращают только JSON-сериализуемые dict'ы (никаких dataclass/Enum).

10. Первый шаг для агента
«Создай структуру папок по §3, файлы из §7 (schemas.py, validator.py, loader.py, dice.py, state.py, ui.py, main.py, movement.py, combat.py), 3 примера JSON (weapons/1001.json, locations/7001.json, new_game.json), tests/test_isolation.py и tests/test_dice.py. Запусти python -m game.core.validator и python -m game.main, покажи вывод. DoD: валидатор зелёный, игра запускается и принимает команды статус / осмотреться / помощь / выход.»

# Дополнение к ТЗ «Ормар: Без интерфейса» (Правки перед стартом Фазы 0)

Данный документ устраняет внутренние противоречия в ТЗ v0.1 и синхронизирует схемы данных с дизайн-документом до начала генерации кода ИИ-агентом.

---

## 1. Устранение противоречия с `engine.py` (Правило №8 и §9.11)

* **Проблема:** В §2 (инвариант №8) и §3 единственным «дирижёром» систем указан `main.py`, а файла `engine.py` в структуре проекта нет. Однако в §9 (пункт 11) требуется вынести логику команд в `engine.py`.
* **Решение для MVP (Фазы 0–6):**
  * **Исключить** упоминание `engine.py` из §9 (пункт 11).
  * Зафиксировать формулировку: *«`main.py` — единственный дирижёр: содержит CLI-цикл и связывает `state`, `systems/*` и `ui.py` без прямой бизнес-логики внутри»*.
  * *(Опционально для Фазы 7+)* Если `main.py` превысит ~300 строк, допускается вынос диспетчера команд в `core/engine.py` с сохранением запрета на его импорт из `systems/*`.

---

## 2. Поддержка двухслойности (`visible` / `hidden`) во всех сущностях (§4 и `schemas.py`)

* **Проблема:** В дизайн-документе проверка **Смекалки (`WITS`)** раскрывает скрытые свойства предметов, еды и заклинаний (токсичность зелий, свежесть мяса, перегрев зачарования). В текущем `schemas.py` поле `"hidden?": dict` отсутствует у `consumable`, `food`, `spell` и `loot`, из-за чего валидатор отклонит такие JSON-файлы.
* **Решение:** Добавить опциональное поле `"hidden?": dict` в схемы `SCHEMAS` (`game/core/schemas.py`) для всех игровых сущностей:

```python
    "consumable": {
        "id": int, "name": str, "kind": str, "price_copper": int,
        "effects": dict, "toxicity?": int, "is_liquid?": bool,
        "visible": str, "hidden?": dict,
    },
    "food": {
        "id": int, "name": str, "price_copper": int, "effects": dict,
        "visible": str, "hidden?": dict,
    },
    "spell": {
        "id": int, "name": str, "school": str, "tier": int,
        "cost": dict, "damage": int, "target_type": str,
        "restrictions": list, "visible": str, "hidden?": dict,
    },
    "loot": {
        "id": int, "name": str, "price_copper": int, "is_liquid?": bool,
        "visible": str, "hidden?": dict,
    },
```

---

## 3. Задел под банковскую систему Тарумна в `economy.py` (§5 и Фаза 8)

* **Проблема:** В §5 описана только комиссия Гильдии (`apply_guild_fee`), но по дизайн-документу в Тарумне работает банк (налог 5% при вкладе, минимум 5 серебряных, округление в пользу банка).
* **Решение:** Добавить в §5 (контракт `economy.py`) опциональную функцию для реализации на Фазе 8:

```python
# economy.py (расширение для Фазы 8)
calculate_bank_deposit(amount_copper: int, fee_rate: float, min_fee_copper: int) -> dict
# -> {"net_copper": int, "fee_copper": int}
```

---

## 4. Мелкие технические уточнения для Фазы 0 (§7 и §8)

1. **Очистка импортов в `main.py`:** Убрать неиспользуемый импорт `dice` из строки `from systems import combat, dice, movement` в стартовом шаблоне `game/main.py` (импортировать только по мере использования).
2. **Структура тестов:** Вместе с `game/tests/test_isolation.py` и `game/tests/test_dice.py` создать пустой файл `game/tests/__init__.py` для корректного разрешения путей при запуске `python -m pytest game/tests -q` на Windows.
3. **Проверка ссылки на тару (`empty_bottle`):** В `new_game.json` и `data/consumables/` зафиксировать единый эталонный ID для пустой склянки (например, `3001`), чтобы `crafting.py` и сбор жидкого лута (`"is_liquid": true`) ссылались на один и тот же ID из JSON, а не на строковый хардкод.
