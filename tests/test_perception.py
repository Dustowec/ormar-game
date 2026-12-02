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
