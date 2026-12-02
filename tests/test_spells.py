"""Тесты заклинаний: проверки can_cast и расчёт resolve."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from systems import spells


def fire():
    return {"id": 9001, "name": "Стрела огня", "cost": {"mp": 5},
            "damage": 15, "restrictions": ["!damp"]}


def blood_spike():
    return {"id": 9101, "name": "Кровавый шип", "cost": {"hp": 8},
            "damage": 8, "restrictions": ["target:has_blood"]}


def stone_bullet():
    return {"id": 9011, "name": "Каменная пуля", "cost": {"mp": 5},
            "damage": 12, "restrictions": ["!target_airborne"]}


def caster(mp=10, hp=20):
    return {"name": "Бурт", "hp": hp, "mp": mp, "stats": {"WITS": 6}, "tags": ["has_blood"]}


def rat():
    return {"id": 5001, "name": "Крыса", "hp": 10, "tags": ["has_blood", "grounded"]}


def ghost():
    return {"id": 5009, "name": "Призрак", "hp": 10, "tags": ["incorporeal", "no_blood", "airborne"]}


def ctx(env=("forest",), phase="day"):
    return {"environment_tags": list(env), "phase": phase}


def test_can_cast_ok():
    assert spells.can_cast(fire(), caster(), rat(), ctx())["ok"] is True


def test_damp_blocks_fire():
    assert spells.can_cast(fire(), caster(), rat(), ctx(env=("gorge", "damp")))["ok"] is False


def test_not_enough_mana():
    assert spells.can_cast(fire(), caster(mp=4), rat(), ctx())["ok"] is False


def test_blood_magic_needs_target_blood():
    assert spells.can_cast(blood_spike(), caster(), rat(), ctx())["ok"] is True
    assert spells.can_cast(blood_spike(), caster(), ghost(), ctx())["ok"] is False


def test_blood_magic_needs_caster_hp():
    assert spells.can_cast(blood_spike(), caster(hp=8), rat(), ctx())["ok"] is False


def test_earth_needs_grounded_target():
    assert spells.can_cast(stone_bullet(), caster(), rat(), ctx())["ok"] is True
    assert spells.can_cast(stone_bullet(), caster(), ghost(), ctx())["ok"] is False


def test_night_restriction():
    light = {"id": 9201, "name": "Вспышка дня", "cost": {"mp": 10},
             "damage": 15, "restrictions": ["!night"]}
    assert spells.can_cast(light, caster(), rat(), ctx(phase="day"))["ok"] is True
    assert spells.can_cast(light, caster(), rat(), ctx(phase="night"))["ok"] is False


def test_resolve_returns_costs_and_damage():
    res = spells.resolve(fire(), caster(), [rat()], ctx())
    assert res["cost_mp"] == 5 and res["cost_hp"] == 0
    assert res["damage"] == [15]
    assert res["heal"] == [0]
    assert res["self_heal"] == 0  # обычное заклинание не лечит кастера
    assert any("творит" in line for line in res["log"])


def life_drain():
    return {"id": 9021, "name": "Вытягивание жизни", "cost": {"hp": 3},
            "damage": 10, "self_heal": 5, "restrictions": ["target:has_blood"]}


def test_life_drain_resolve_returns_self_heal():
    res = spells.resolve(life_drain(), caster(hp=10), [rat()], ctx())
    assert res["cost_hp"] == 3
    assert res["damage"] == [10]
    assert res["heal"] == [0]  # лечит кастера, а не цель
    assert res["self_heal"] == 5


def test_life_drain_needs_target_blood():
    # Магия Крови бесполезна против тех, у кого нет крови (диздок §6)
    assert spells.can_cast(life_drain(), caster(hp=10), rat(), ctx())["ok"] is True
    assert spells.can_cast(life_drain(), caster(hp=10), ghost(), ctx())["ok"] is False
