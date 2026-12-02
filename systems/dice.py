"""Кубики и вероятности. Единственный модуль, который можно импортировать из других систем."""
from __future__ import annotations
import random
import re

_DICE_RE = re.compile(r"^(\d*)d(\d+)$", re.IGNORECASE)


def roll(dice: str, rng: "random.Random | None" = None) -> int:
    """Бросок в формате '2d6', '1d20', 'd6'. Возвращает сумму."""
    r = rng or random
    m = _DICE_RE.match(dice.replace(" ", ""))
    if not m:
        raise ValueError(f"неверный формат кубика: {dice!r}")
    n = int(m.group(1) or 1)
    faces = int(m.group(2))
    if n < 1 or faces < 1:
        raise ValueError(f"неверный формат кубика: {dice!r}")
    return sum(r.randint(1, faces) for _ in range(n))


def check(chance: float, rng: "random.Random | None" = None) -> bool:
    """Проверка вероятности 0.0..1.0."""
    if not 0.0 <= chance <= 1.0:
        raise ValueError("chance вне [0, 1]")
    return (rng or random).random() < chance


def check_stat(value: int, dc: int, rng: "random.Random | None" = None) -> bool:
    """Проверка характеристики: 1d20 + модификатор >= DC."""
    return roll("1d20", rng) + value >= dc
