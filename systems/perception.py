"""Восприятие скрытого слоя мира (двухслойная система visible/hidden, диздок §2).

Чем выше Смекалка (WITS), тем больше деталей персонаж замечает сам — без подсказок.
Подсказки лежат в данных: entity["hidden"]["hint"] — художественный текст без цифр;
дирижёр (main.py) показывает его игроку при успешной проверке и только один раз
на сущность. Модуль остаётся «чёрным ящиком»: чистые функции, без состояния.
"""
from __future__ import annotations
from . import dice


def notice_chance(wits: int, rules: dict) -> float:
    """Шанс заметить скрытую деталь: rules["perceive_base"] + WITS * rules["perceive_wits_bonus"].

    Результат зажат в [0.0, 1.0]."""
    base = float(rules.get("perceive_base", 0.0))
    per_wits = float(rules.get("perceive_wits_bonus", 0.0))
    return max(0.0, min(1.0, base + wits * per_wits))


def perceive(entity: dict, wits: int, rules: dict, rng=None) -> dict:
    """Проверяет, замечает ли персонаж скрытую деталь сущности.

    Возвращает {"revealed": bool, "hint": str}. Сущность не мутируется.
    Если в hidden нет подсказки — revealed всегда False (замечать нечего).
    """
    hint = str((entity.get("hidden") or {}).get("hint", "") or "")
    if not hint:
        return {"revealed": False, "hint": ""}
    revealed = dice.check(notice_chance(wits, rules), rng)
    return {"revealed": revealed, "hint": hint if revealed else ""}
