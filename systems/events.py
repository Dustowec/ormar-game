"""Случайные события мира. Чистая функция от данных локации.

Формат location["encounters"]:
  [{"enemy_id": <id>, "chance": 0.0..1.0}, ...]
  Каждая запись может содержать "phase": "day" | "night" —
  событие проверяется только в указанную фазу.
  Без "phase" — событие доступно всегда.

Локации без encounters считаются безопасными.
"""
from __future__ import annotations
import random
from . import dice


def roll_event(location: dict, player: dict, time: dict, rng_seed: int) -> dict | None:
    rng = random.Random(rng_seed)
    current_phase = time.get("phase", "day")
    for encounter in location.get("encounters", []) or []:
        enc_phase = encounter.get("phase")
        if enc_phase is not None and enc_phase != current_phase:
            continue
        if dice.check(encounter.get("chance", 0.0), rng):
            return {"type": "ambush", "enemy_id": encounter["enemy_id"]}
    return None
