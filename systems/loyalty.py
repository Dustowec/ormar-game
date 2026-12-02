"""Система лояльности соратников.

Все пороги и лимиты приходят из JSON (rules), а не захардкожены.
Функции чистые: изменения не применяются к player, а возвращаются словарём
changes для применения дирижёром (main.py).
"""
from __future__ import annotations


def update_loyalty(loyalty: dict, companion: str, delta: int, threshold: int) -> dict:
    """Обновляет лояльность соратника и возвращает результат.

    Ограничивает значение в диапазоне -100..100.
    Если значение <= threshold, соратник уходит (left=True).

    Возвращает:
        {"loyalty": новый_словарь, "left": bool, "companion": str}
    """
    new_loyalty = dict(loyalty)
    current = new_loyalty.get(companion, 0)
    new_value = max(-100, min(100, current + delta))
    new_loyalty[companion] = new_value
    left = new_value <= threshold
    return {
        "loyalty": new_loyalty,
        "left": left,
        "companion": companion,
    }
