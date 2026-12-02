"""Тесты восприятия скрытого слоя (WITS, двухслойная система visible/hidden)."""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from systems import perception

RULES = {"perceive_base": 0.0, "perceive_wits_bonus": 0.1}


def entity():
    return {"id": 7001, "name": "Пещера", "visible": "Сыро и темно.",
            "hidden": {"hint": "Мох серебрится у воды.", "herbs": []}}


# ---------- legacy notice_chance ----------


def test_notice_chance_grows_with_wits():
    assert perception.notice_chance(0, RULES) == 0.0
    assert round(perception.notice_chance(6, RULES), 6) == 0.6
    assert round(perception.notice_chance(9, RULES), 6) == 0.9


def test_notice_chance_clamped_to_unit():
    assert perception.notice_chance(1000, RULES) == 1.0
    assert perception.notice_chance(-1000, RULES) == 0.0


def test_perceive_success_returns_hint():
    res = perception.perceive(entity(), 6, {"perceive_base": 1.0}, random.Random(0))
    assert res["revealed"] is True
    assert res["hint"] == "Мох серебрится у воды."


def test_perceive_failure_hides_hint():
    res = perception.perceive(entity(), 6, {"perceive_base": 0.0}, random.Random(0))
    assert res["revealed"] is False
    assert res["hint"] == ""


def test_perceive_without_hint_never_reveals():
    bare = {"id": 7002, "name": "Поляна", "visible": "Светло.", "hidden": {"herbs": []}}
    res = perception.perceive(bare, 99, {"perceive_base": 1.0, "perceive_wits_bonus": 1.0})
    assert res["revealed"] is False


def test_perceive_does_not_mutate_entity():
    e = entity()
    perception.perceive(e, 6, {"perceive_base": 1.0}, random.Random(0))
    assert e == entity()


# ---------- inspect_entity (DC-based) ----------


def test_inspect_success():
    enemy = {"id": 5001, "name": "Крыса", "visible": "Тварь.",
             "hidden": {"hint": "Мягкие швы на хребте.", "wits_dc": 10}}
    rules = {"default_wits_dc": 12}
    res = perception.inspect_entity(enemy, 12, rules, 42)
    assert res["revealed"] is True
    assert res["hint"] == "Мягкие швы на хребте."


def test_inspect_failure():
    enemy = {"id": 5001, "name": "Крыса", "visible": "Тварь.",
             "hidden": {"hint": "Мягкие швы на хребте.", "wits_dc": 10}}
    rules = {"default_wits_dc": 12}
    res = perception.inspect_entity(enemy, 3, rules, 42)
    assert res["revealed"] is False
    assert res["hint"] == ""


def test_inspect_uses_default_dc():
    enemy = {"id": 5001, "name": "Крыса", "visible": "Тварь.",
             "hidden": {"hint": "Скрытая деталь."}}
    rules = {"default_wits_dc": 8}
    res = perception.inspect_entity(enemy, 8, rules, 42)
    assert res["revealed"] is True


def test_inspect_no_hint_never_reveals():
    enemy = {"id": 5001, "name": "Крыса", "visible": "Тварь.",
             "hidden": {}}
    res = perception.inspect_entity(enemy, 99, {}, 42)
    assert res["revealed"] is False


def test_inspect_deterministic_mode():
    enemy = {"id": 5001, "name": "Крыса", "visible": "Тварь.",
             "hidden": {"hint": "Уязвимость.", "wits_dc": 10}}
    rules = {"deterministic": True}
    # WITS >= DC → всегда успешно
    assert perception.inspect_entity(enemy, 10, rules, 42)["revealed"] is True
    assert perception.inspect_entity(enemy, 15, rules, 42)["revealed"] is True
    # WITS < DC → всегда провал
    assert perception.inspect_entity(enemy, 9, rules, 42)["revealed"] is False
    assert perception.inspect_entity(enemy, 0, rules, 42)["revealed"] is False


def test_inspect_does_not_mutate_entity():
    e = {"id": 1, "hidden": {"hint": "test", "wits_dc": 5}}
    perception.inspect_entity(e, 10, {}, 42)
    assert e["hidden"] == {"hint": "test", "wits_dc": 5}


# ---------- estimate_enemy_threat ----------


def test_enemy_full_health():
    enemy = {"hp": 30, "hp_max": 30}
    result = perception.estimate_enemy_threat(enemy, 6, {})
    assert "полон сил" in result


def test_enemy_wounded():
    enemy = {"hp": 15, "hp_max": 30}
    result = perception.estimate_enemy_threat(enemy, 6, {})
    assert "ранен" in result


def test_enemy_heavily_wounded():
    enemy = {"hp": 6, "hp_max": 30}
    result = perception.estimate_enemy_threat(enemy, 6, {})
    # ratio = 0.2 → not > 0.2, falls to else: "тяжело хрипит и едва держится на ногах"
    assert "едва держится" in result


def test_enemy_near_death():
    enemy = {"hp": 1, "hp_max": 30}
    result = perception.estimate_enemy_threat(enemy, 6, {})
    assert "едва держится" in result


def test_enemy_threat_with_high_wits_hint():
    enemy = {"hp": 30, "hp_max": 30,
             "hidden": {"hint": "Уязвим в бок, где шкура тоньше."}}
    result = perception.estimate_enemy_threat(enemy, 8, {})
    assert "полон сил" in result
    assert "Смекалка подсказывает" in result
    assert "Уязвим в бок" in result


def test_enemy_threat_low_wits_no_hint():
    enemy = {"hp": 30, "hp_max": 30,
             "hidden": {"hint": "Уязвим в бок, где шкура тоньше."}}
    result = perception.estimate_enemy_threat(enemy, 3, {})
    assert "полон сил" in result
    assert "Смекалка" not in result


def test_enemy_dead():
    enemy = {"hp": 0, "hp_max": 30}
    result = perception.estimate_enemy_threat(enemy, 6, {})
    assert "мёртв" in result


# ---------- isolation ----------


def test_perception_isolation():
    """perception.py не импортирует другие системы."""
    import ast
    path = Path(__file__).resolve().parent.parent / "systems" / "perception.py"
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
