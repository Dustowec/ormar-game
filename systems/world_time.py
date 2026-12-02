"""Мировое время и сезоны. Чистые функции.

Формат time_state: {"day": int, "season": str, "phase": str}
  phase — "day" или "night".
  season — один из seasons_order из правил.

Формат rules:
  days_per_season — дней на один сезон
  seasons_order — список имён сезонов по порядку
  winter_provisions_mult — множитель провизии зимой (по умолчанию 2)
"""
from __future__ import annotations


def advance_time(time_state: dict, days_passed: float, rules: dict) -> dict:
    """Возвращает НОВОЕ состояние времени после прохождения days_passed дней.

    Каждый день состоит из фазы «день» и фазы «ночь».
    Продвижение на 0.5 — смена фазы.
    Переход через полночь (night + 0.5) увеличивает day на 1 и сбрасывает фазу на «day».

    Сезон меняется каждые days_per_season дней.
    """
    day = int(time_state.get("day", 1))
    season = time_state.get("season", "summer")
    phase = time_state.get("phase", "day")

    seasons_order = rules.get("seasons_order", ["spring", "summer", "autumn", "winter"])
    days_per_season = int(rules.get("days_per_season", 30))

    # Считаем текущую фазу как 0 = день, 1 = ночь
    phase_idx = 0 if phase == "day" else 1

    # Общее число полудневных фаз, прошедших ДО текущего состояния
    # День 1 фаза "day" = 0 фаз пройдено
    phases_before = (day - 1) * 2 + phase_idx

    # Полудневные фазы, которые проходят за days_passed
    phases_added = int(days_passed * 2)

    phases_after = phases_before + phases_added
    new_day = phases_after // 2 + 1
    new_phase_idx = phases_after % 2

    # Сезон считается относительно начального сезона
    initial_season_idx = seasons_order.index(season) if season in seasons_order else 0
    new_season_idx = (initial_season_idx + (new_day - 1) // days_per_season) % len(seasons_order)
    new_season = seasons_order[new_season_idx]

    return {
        "day": new_day,
        "season": new_season,
        "phase": "night" if new_phase_idx == 1 else "day",
    }


def effective_environment_tags(base_tags: list[str], time_state: dict) -> list[str]:
    """Возвращает НОВЫЙ список тегов среды с учётом времени и сезона.

    - Осенью на открытые локации (нет тегов «underground» и «indoor»)
      добавляется тег «damp» (затяжные дожди гасят магию Огня).
    - Ночью добавляется тег «night» (блокирует Магию Света).
    - Без дублей.
    """
    tags = list(base_tags)
    season = time_state.get("season", "summer")
    phase = time_state.get("phase", "day")

    has_underground = "underground" in tags
    has_indoor = "indoor" in tags

    if season == "autumn" and not has_underground and not has_indoor:
        if "damp" not in tags:
            tags.append("damp")

    if phase == "night":
        if "night" not in tags:
            tags.append("night")

    return tags
