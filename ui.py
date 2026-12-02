"""Консольный ввод/вывод. Никакой игровой логики: только печать и ввод.

Инвариант №6 ТЗ: ui читает только поле visible и «безопасные» поля
(name, price, hp, mp и текущее состояние игрока).
"""

SEASON_NAMES = {
    "spring": "Весна",
    "summer": "Лето",
    "autumn": "Осень",
    "winter": "Зима",
}
PHASE_NAMES = {
    "day": "День",
    "night": "Ночь",
}


def say(msg: str) -> None:
    print(msg)


def ask(prompt: str = "> ") -> str:
    return input(prompt).strip()


def money(copper: int) -> str:
    gold, silver = copper // 100, (copper % 100) // 10
    rest = copper % 10
    parts = []
    if gold:
        parts.append(f"{gold} з.")
    if silver:
        parts.append(f"{silver} с.")
    parts.append(f"{rest} м.")
    return " ".join(parts)


def show_time(time_state: dict) -> str:
    """Форматирует строку времени: «День 42, Лето, День»."""
    day = time_state.get("day", 1)
    season = SEASON_NAMES.get(time_state.get("season", "summer"), time_state.get("season", "?"))
    phase = PHASE_NAMES.get(time_state.get("phase", "day"), time_state.get("phase", "?"))
    return f"День {day}, {season}, {phase}"


def show_status(player: dict, equipment_names: list | None = None, spell_names: list | None = None,
                time_state: dict | None = None, set_name: str | None = None) -> None:
    print(f"\n{player['name']} | уровень {player.get('level', 1)} | опыт: {player.get('xp', 0)}")
    print(f"HP {player['hp']}/{player['hp_max']} | MP {player['mp']}/{player['mp_max']} | кошель: {money(player.get('gold_copper', 0))}")
    print(f"Провизия: {player.get('provisions', 0)}")
    bank_copper = player.get("bank_copper", 0)
    if bank_copper:
        print(f"Банк: {money(bank_copper)}")
    loyalty = player.get("loyalty")
    if loyalty:
        loyalty_parts = [f"{name}: {val}" for name, val in loyalty.items()]
        print(f"Лояльность: {', '.join(loyalty_parts)}")
    if time_state is not None:
        print(f"Время: {show_time(time_state)}")
    if equipment_names is not None:
        print("Снаряжение:", ", ".join(equipment_names) if equipment_names else "—")
    if spell_names is not None:
        print("Заклинания:", ", ".join(spell_names) if spell_names else "—")
    if set_name:
        print(f"*** Активный сет 5/5: {set_name} ***")


def show_location(name: str, visible: str, exits: list[int], npcs_here: list[tuple[int, str]],
                  time_state: dict | None = None) -> None:
    header = f"\n=== {name} ==="
    if time_state is not None:
        header += f" — {show_time(time_state)}"
    print(header)
    print(visible)
    if npcs_here:
        print("Здесь:", ", ".join(f"{n} (говорить {i})" for i, n in npcs_here))
    if exits:
        print("Выходы (идти <id>):", ", ".join(str(e) for e in exits))


def _node_name(nodes: dict, node_id) -> str:
    """Имя узла по int- или str-ключу: после json.load ключи dicts становятся строками."""
    node = nodes.get(node_id)
    if node is None:
        node = nodes.get(str(node_id))
    return (node or {}).get("name", "?")


def show_map(world_map: dict) -> None:
    print("\n=== Карта мира ===")
    nodes, edges = world_map.get("nodes", {}), world_map.get("edges", [])
    if not edges:
        print("  (карта пуста)")
    for edge in edges:
        n1 = _node_name(nodes, edge["from"])
        n2 = _node_name(nodes, edge["to"])
        print(f"  {n1} <-> {n2} ({edge['km']:.1f} км)")


def show_inventory(items: list[tuple[int, str, int]]) -> None:
    if not items:
        print("\nСумка пуста.")
        return
    print("\n=== Сумка ===")
    for item_id, name, count in items:
        print(f"  [{item_id}] {name} x{count}")


def show_shop(npc_name: str, stock: list[tuple[int, str, int]]) -> None:
    print(f"=== Прилавок: {npc_name} ===")
    for item_id, name, price in stock:
        print(f"  [{item_id}] {name} — {money(price)}")


def show_recipes(recipes: list[tuple[int, str, str, str]]) -> None:
    print("\n=== Рецепты ===")
    for recipe_id, name, station, inputs in recipes:
        print(f"  [{recipe_id}] {name} (станция: {station})")
        print(f"      компоненты: {inputs}")


def show_spells(spells: list[tuple[int, str, str, str]]) -> None:
    if not spells:
        print("\nЗаклинаний нет.")
        return
    print("\n=== Заклинания ===")
    for spell_id, name, cost, visible in spells:
        print(f"  [{spell_id}] {name} — {cost}")
        print(f"      {visible}")


def show_combatants(party: list, enemies: list, enemy_threats: list[str] | None = None) -> None:
    party_line = ", ".join(
        f"{p['name']}: {p['hp']}/{p['hp_max']} HP, {p['mp']}/{p['mp_max']} MP"
        for p in party if p["hp"] > 0
    ) or "отряд повержен"
    
    if enemy_threats is not None:
        alive_threats = [t for t in enemy_threats if t is not None]
        enemies_line = ", ".join(alive_threats) or "враги повержены"
    else:
        enemies_line = ", ".join(
            f"{e['name']}: {e['hp']}/{e['hp_max']} HP"
            for e in enemies if e["hp"] > 0
        ) or "враги повержены"
    print(f"\nОтряд: {party_line}\nВраги: {enemies_line}")


def show_victory(player: dict) -> None:
    """Финальный экран победы: Бурт выкупил Вольное Баронство."""
    print()
    print("=" * 60)
    print("            ПОБЕДА!")
    print("=" * 60)
    print()
    print(f"Бурт выкупил земли, достал свои прогрессорские чертежи")
    print("водяных мельниц и начал строить мирную жизнь в Ормаре.")
    print()
    print(f"Титул: Баронет | Вольное Баронство — в ваших руках.")
    print(f"День: {player.get('xp', 0)} | Уровень: {player.get('level', 1)}")
    print()
    print("=" * 60)
