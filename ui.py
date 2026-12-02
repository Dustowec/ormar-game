"""Консольный ввод/вывод. Никакой игровой логики."""
from __future__ import annotations

def say(msg: str) -> None: print(msg)
def show_location(loc_visible: str, name: str, exits: list[int]) -> None:
    print(f"\n=== {name} ===")
    print(loc_visible)
    if exits: print("Выходы:", ", ".join(str(e) for e in exits))
def ask(prompt: str = "> ") -> str: return input(prompt).strip()
def show_status(player: dict) -> None:
    print(f"\n{player['name']} | HP {player['hp']}/{player['hp_max']} | MP {player['mp']}/{player['mp_max']} | медь: {player['gold_copper']}")
