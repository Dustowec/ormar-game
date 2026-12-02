"""Восприятие скрытого слоя мира (двухслойная система visible/hidden, диздок §2).

Чем выше Смекалка (WITS), тем больше деталей персонаж замечает сам — без подсказок.
Подсказки лежат в данных: entity["hidden"]["hint"] — художественный текст без цифр;
дирижёр (main.py) показывает его игроку при успешной проверке и только один раз
на сущность. Модуль остаётся «чёрным ящиком»: чистые функции, без состояния.
"""
from __future__ import annotations
import random
from . import dice


# ---------- chance-based perception (legacy) ----------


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


# ---------- DC-based inspection (Фаза 7.2) ----------


def inspect_entity(entity: dict, wits: int, rules: dict, rng_seed: int | None = None) -> dict:
    """Осмотр сущности через проверку WITS vs wits_dc.

    Читает блок hidden у сущности. Если есть hint + wits_dc — делает бросок.
    Возвращает {"revealed": bool, "hint": str}.
    Сущность не мутируется.
    """
    hidden = entity.get("hidden") or {}
    hint = str(hidden.get("hint", "") or "")
    if not hint:
        return {"revealed": False, "hint": ""}

    dc = hidden.get("wits_dc")
    if dc is None:
        dc = rules.get("default_wits_dc", 12)

    deterministic = rules.get("deterministic", False)
    if deterministic:
        revealed = wits >= dc
    else:
        rng = random.Random(rng_seed) if rng_seed is not None else random.Random()
        # Шанс = WITS / DC, но не меньше 0 и не больше 1
        chance = max(0.0, min(1.0, wits / dc))
        revealed = dice.check(chance, rng)

    return {"revealed": revealed, "hint": hint if revealed else ""}


# ---------- threat estimation ----------


def estimate_enemy_threat(enemy: dict, wits: int, rules: dict) -> str:
    """Без точных цифр HP — текстовая оценка состояния врага.

    При высоком WITS добавляет намёк на уязвимость из hidden.hint.
    """
    hp = int(enemy.get("hp", 0))
    hp_max = int(enemy.get("hp_max", 1))
    if hp_max <= 0:
        return "мёртв"
    if hp <= 0:
        return "мёртв"

    ratio = hp / hp_max
    if ratio > 0.7:
        text = "полон сил"
    elif ratio > 0.4:
        text = "ранен, но ещё опасен"
    elif ratio > 0.2:
        text = "тяжело ранен, шатается"
    else:
        text = "тяжело хрипит и едва держится на ногах"

    # При WITS >= 8 — намёк на уязвимость
    if wits >= 8:
        hint = str((enemy.get("hidden") or {}).get("hint", "") or "")
        if hint:
            # Берём первое предложение как краткий намёк
            short = hint.split(".")[0].strip()
            if short:
                text += f" (Смекалка подсказывает: {short})"

    return text
