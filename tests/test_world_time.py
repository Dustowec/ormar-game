"""Тесты мирового времени, сезонов и их влияния на среду."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from systems import world_time, events, spells


# ---------- advance_time ----------


def test_half_day_day_to_night():
    rules = {"days_per_season": 30, "seasons_order": ["spring", "summer", "autumn", "winter"]}
    t = {"day": 1, "season": "summer", "phase": "day"}
    result = world_time.advance_time(t, 0.5, rules)
    assert result["day"] == 1
    assert result["season"] == "summer"
    assert result["phase"] == "night"


def test_half_day_night_to_next_day():
    rules = {"days_per_season": 30, "seasons_order": ["spring", "summer", "autumn", "winter"]}
    t = {"day": 1, "season": "summer", "phase": "night"}
    result = world_time.advance_time(t, 0.5, rules)
    assert result["day"] == 2
    assert result["season"] == "summer"
    assert result["phase"] == "day"


def test_full_day_advances_correctly():
    rules = {"days_per_season": 30, "seasons_order": ["spring", "summer", "autumn", "winter"]}
    t = {"day": 1, "season": "summer", "phase": "day"}
    result = world_time.advance_time(t, 1.0, rules)
    assert result["day"] == 2
    assert result["season"] == "summer"
    assert result["phase"] == "day"


def test_season_change():
    rules = {"days_per_season": 30, "seasons_order": ["spring", "summer", "autumn", "winter"]}
    t = {"day": 30, "season": "summer", "phase": "day"}
    result = world_time.advance_time(t, 1.0, rules)
    assert result["season"] == "autumn"


def test_season_wrap_around():
    """При старте зимой цикл: winter→spring→summer→autumn→winter."""
    rules = {"days_per_season": 30, "seasons_order": ["spring", "summer", "autumn", "winter"]}
    t = {"day": 120, "season": "winter", "phase": "day"}
    result = world_time.advance_time(t, 1.0, rules)
    # winter (day 1-30) → spring (31-60) → summer (61-90) → autumn (91-120) → winter (121-150)
    assert result["season"] == "winter"
    assert result["day"] == 121


def test_multi_day_travel():
    rules = {"days_per_season": 30, "seasons_order": ["spring", "summer", "autumn", "winter"]}
    t = {"day": 1, "season": "summer", "phase": "day"}
    result = world_time.advance_time(t, 3.0, rules)
    assert result["day"] == 4
    assert result["phase"] == "day"


# ---------- effective_environment_tags ----------


def test_autumn_adds_damp_to_outdoor():
    t = {"day": 35, "season": "autumn", "phase": "day"}
    result = world_time.effective_environment_tags(["forest", "clearing"], t)
    assert "damp" in result


def test_autumn_no_damp_indoor():
    t = {"day": 35, "season": "autumn", "phase": "day"}
    result = world_time.effective_environment_tags(["cellar", "underground"], t)
    assert "damp" not in result


def test_autumn_no_damp_indoor_variant():
    t = {"day": 35, "season": "autumn", "phase": "day"}
    result = world_time.effective_environment_tags(["kitchen", "indoor"], t)
    assert "damp" not in result


def test_autumn_no_damp_summer():
    t = {"day": 10, "season": "summer", "phase": "day"}
    result = world_time.effective_environment_tags(["forest", "clearing"], t)
    assert "damp" not in result


def test_night_adds_night_tag():
    t = {"day": 1, "season": "summer", "phase": "night"}
    result = world_time.effective_environment_tags(["forest", "clearing"], t)
    assert "night" in result


def test_night_no_damp_day():
    t = {"day": 1, "season": "summer", "phase": "night"}
    result = world_time.effective_environment_tags(["forest", "clearing"], t)
    assert "damp" not in result


def test_no_duplicates():
    t = {"day": 35, "season": "autumn", "phase": "night"}
    result = world_time.effective_environment_tags(["damp", "forest"], t)
    assert result.count("damp") == 1
    assert result.count("night") == 1


def test_returns_new_list():
    base = ["forest"]
    t = {"day": 35, "season": "autumn", "phase": "day"}
    result = world_time.effective_environment_tags(base, t)
    assert "damp" in result
    assert "damp" not in base  # исходный список не мутирует


# ---------- events phase filtering ----------


def test_event_phase_night_only():
    loc = {
        "encounters": [
            {"enemy_id": 5001, "chance": 1.0, "phase": "night"},
        ]
    }
    # Днём — нет события
    assert events.roll_event(loc, {}, {"phase": "day"}, 1) is None
    # Ночью — событие есть
    assert events.roll_event(loc, {}, {"phase": "night"}, 1) == {"type": "ambush", "enemy_id": 5001}


def test_event_no_phase_always():
    loc = {
        "encounters": [
            {"enemy_id": 5001, "chance": 1.0},
        ]
    }
    assert events.roll_event(loc, {}, {"phase": "day"}, 1) == {"type": "ambush", "enemy_id": 5001}
    assert events.roll_event(loc, {}, {"phase": "night"}, 1) == {"type": "ambush", "enemy_id": 5001}


# ---------- spells !night restriction ----------


def test_can_cast_night_restriction():
    spell = {"id": 9010, "name": "Вспышка дня", "cost": {"mp": 10}, "restrictions": ["!night"]}
    caster = {"mp": 20, "hp": 100, "name": "Тест"}
    target = {"tags": [], "name": "Цель"}

    # Днём — можно
    ctx = {"environment_tags": [], "phase": "day"}
    assert spells.can_cast(spell, caster, target, ctx)["ok"] is True

    # Ночью — нельзя
    ctx = {"environment_tags": [], "phase": "night"}
    check = spells.can_cast(spell, caster, target, ctx)
    assert check["ok"] is False
    assert "ночью" in check["reason"].lower()


# ---------- isolation: world_time only uses allowed imports ----------


def test_world_time_isolation():
    """world_time.py не импортирует другие системы."""
    import ast
    path = Path(__file__).resolve().parent.parent / "systems" / "world_time.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    allowed = {"__future__", "dice", "typing", "dataclasses", "random", "re"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                assert root in allowed, f"{path.name}: запрещённый импорт {alias.name}"
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                modules = [alias.name for alias in node.names] if node.module is None else [node.module]
            else:
                modules = [node.module or ""]
            for module in modules:
                root = module.split(".")[0]
                assert root in allowed, f"{path.name}: запрещённый импорт from {module or node.module!r}"
