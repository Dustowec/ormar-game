"""Дирижёр: связывает core, systems и ui."""
from __future__ import annotations
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.loader import load_all
from core.state import GameState
from core.validator import validate_all
from systems import combat, movement, worldgen
import ui

def cmd_help() -> None:
    print("Команды: статус | осмотреться | карта | идти <id> | бой <enemy_id> | сохранить | загрузить | помощь | выход")

def main() -> None:
    data_dir = ROOT / "data"
    total, errors = validate_all(data_dir)
    if errors:
        print(f"❌ Ошибок в данных: {len(errors)}")
        for e in errors[:10]: print(" ", e)
        return
    print(f"✅ Данные валидны ({total} сущностей)")

    registry = load_all(data_dir)
    state = GameState.new(data_dir / "new_game.json")
    rng = random.Random()
    
    locations = list(registry.of_type("location").values())
    state.data["world_map"] = worldgen.generate_world(locations, seed=42)

    print("\nОрмар. Без интерфейса.")
    cmd_help()

    while True:
        try: line = ui.ask().strip()
        except (EOFError, KeyboardInterrupt):
            print("\nВыход.")
            return
        if not line: continue
        parts = line.split()
        cmd, args = parts[0], parts[1:]

        if cmd in ("выход", "exit", "quit"): return
        elif cmd == "помощь": cmd_help()
        elif cmd == "статус": ui.show_status(state.player)
        elif cmd == "осмотреться":
            loc = registry.get(state.location_id)
            ui.show_location(loc["visible"], loc["name"], loc["connections"])
        elif cmd == "карта":
            wm = state.data["world_map"]
            print("\n=== Карта мира ===")
            for edge in wm["edges"]:
                n1 = wm["nodes"][edge["from"]]["name"]
                n2 = wm["nodes"][edge["to"]]["name"]
                print(f"  {n1} <-> {n2} ({edge['km']:.1f} км)")
        elif cmd == "идти" and args:
            to_id = int(args[0])
            res = movement.can_move(state.data["world_map"], state.location_id, to_id)
            if not res["ok"]:
                print("Нельзя:", res["reason"])
            else:
                provisions = state.player.get("provisions", 0)
                if provisions < 1:
                    print("Нужна провизия! У вас нет еды в пути.")
                else:
                    state.data["current_location"] = to_id
                    state.data["time"]["day"] += int(res["days"]) or 1
                    state.player["provisions"] = provisions - 1
                    print(f"Вы идёте {res['days']:.2f} дн. и прибываете.")
        elif cmd == "бой" and args:
            enemy_tpl = registry.get(int(args[0]))
            enemy = dict(enemy_tpl)
            enemy["hp_max"] = enemy["hp"]
            enemy["weapon"] = {"damage": enemy["damage"]}
            party = [{"id": 1, "name": state.player["name"], "hp": state.player["hp"], "hp_max": state.player["hp_max"], "stats": state.player["stats"], "armor": 2, "weapon": {"damage": [4, 6]}}]
            print(f"Бой с {enemy['name']}!")
            while True:
                act = ui.ask("атака / бежать > ")
                if act == "бежать":
                    print("Вы отступаете.")
                    break
                actions = {"1": {"type": "attack", "target": enemy["id"]}}
                res = combat.run_round(party, [enemy], actions, {"rng": rng, "phase": "day", "environment_tags": []})
                for line_log in res["log"]: print(line_log)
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
                locations = list(registry.of_type("location").values())
                state.data["world_map"] = worldgen.generate_world(locations, seed=42)
                print("Загружено.")
            else: print("Сохранений нет.")
        else: print("Неизвестная команда. Введите 'помощь'.")

if __name__ == "__main__": main()
