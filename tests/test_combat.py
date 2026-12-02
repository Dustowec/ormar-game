"""Тесты пошагового боя."""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from systems import combat

RULES = {
    "hit_base": 1.0, "hit_agi": 0.0, "hit_min": 0.0, "hit_max": 1.0,
    "min_damage": 1, "defend_multiplier": 2,
    "flee_base": 0.0, "flee_agi": 0.0, "flee_min": 0.0, "flee_max": 1.0,
}


def hero():
    return {"id": 1, "name": "Боец", "hp": 20, "hp_max": 20, "mp": 10, "mp_max": 10,
            "stats": {"STR": 8, "AGI": 6, "CON": 7, "WITS": 6},
            "armor": 2, "weapon": {"damage": [5, 5]}, "spells": [], "tags": ["has_blood"]}


def rat(hp=10):
    return {"id": 5001, "name": "Крыса", "hp": hp, "hp_max": 10, "mp": 0, "mp_max": 0,
            "stats": {"STR": 4, "AGI": 5, "CON": 4, "WITS": 3},
            "armor": 1, "weapon": {"damage": [5, 5]}, "spells": [], "tags": ["has_blood"]}


def ctx(spell_effects=None, rules=None):
    return {"rng": random.Random(0), "rules": rules or RULES, "spell_effects": spell_effects or {}}


def test_attack_hits_and_kills():
    weak = rat(hp=1)
    res = combat.run_round([hero()], [weak], {"1": {"type": "attack", "target": 5001}}, ctx())
    assert res["enemies"][0]["hp"] == 0
    assert res["finished"] is True
    assert res["victory"] is True


def test_defend_doubles_armor():
    # урон фиксированный 5, броня 2: без защиты 3, с защитой 1
    res_plain = combat.run_round(
        [hero()], [rat()], {"5001": {"type": "attack", "target": 1}}, ctx())
    res_defend = combat.run_round(
        [hero()], [rat()], {"1": {"type": "defend"}, "5001": {"type": "attack", "target": 1}}, ctx())
    # враг бьёт героя: урон по герою
    plain = 20 - res_plain["party"][0]["hp"]
    defended = 20 - res_defend["party"][0]["hp"]
    assert plain == 3
    assert defended == 1


def test_flee_success_ends_fight():
    rules = dict(RULES, flee_base=1.0, flee_min=1.0)
    res = combat.run_round([hero()], [rat()], {"1": {"type": "flee"}}, ctx(rules=rules))
    assert res["fled"] is True
    assert res["finished"] is True
    assert res["victory"] is False


def test_flee_failure_loses_turn():
    rules = dict(RULES, flee_base=0.0, flee_max=0.0)
    res = combat.run_round([hero()], [rat()], {"1": {"type": "flee"}}, ctx(rules=rules))
    assert res["fled"] is False
    assert res["finished"] is False  # герой и крыса живы


def test_cast_applies_spell_effects():
    effect = {"targets": [5001], "damage": [15], "heal": [],
              "cost_hp": 0, "cost_mp": 5, "log": ["Герой творит «Стрела огня»!"]}
    res = combat.run_round(
        [hero()], [rat()], {"1": {"type": "cast", "target": 5001}},
        ctx(spell_effects={"1": effect}))
    assert res["enemies"][0]["hp"] == 0
    assert res["victory"] is True
    assert res["party"][0]["mp"] == 5


def test_heal_effect_restores_party():
    hurt = hero()
    hurt["hp"] = 5
    effect = {"targets": [1], "damage": [], "heal": [7],
              "cost_hp": 0, "cost_mp": 3, "log": []}
    res = combat.run_round(
        [hurt], [rat()], {"1": {"type": "cast", "target": 1}},
        ctx(spell_effects={"1": effect}))
    # лечение: 5 + 7 = 12, затем крыса бьёт героя на 3 (5 - броня 2)
    assert res["party"][0]["hp"] == 9


def test_run_round_does_not_mutate_inputs():
    h, r = hero(), rat()
    combat.run_round([h], [r], {"1": {"type": "attack", "target": 5001}}, ctx())
    assert h["hp"] == 20
    assert r["hp"] == 10


def test_enemy_cast_through_spell_effects():
    # враг колдует по герою: магия игнорирует броню
    effect = {"targets": [1], "damage": [12], "heal": [],
              "cost_hp": 0, "cost_mp": 5, "log": ["Крыса швыряет камень!"]}
    res = combat.run_round(
        [hero()], [rat()], {"5001": {"type": "cast", "target": 1}},
        ctx(spell_effects={"5001": effect}))
    assert res["party"][0]["hp"] == 8  # 20 - 12, броня не помогла


def test_life_drain_heals_caster():
    # «Вытягивание жизни»: цель получает урон, кастер лечится (Магия Крови)
    hurt = hero()
    hurt["hp"] = 6
    effect = {"targets": [5001], "damage": [10], "heal": [], "self_heal": 5,
              "cost_hp": 3, "cost_mp": 0, "log": []}
    res = combat.run_round(
        [hurt], [rat()], {"1": {"type": "cast", "target": 5001}},
        ctx(spell_effects={"1": effect}))
    assert res["enemies"][0]["hp"] == 0
    assert res["victory"] is True
    # 6 - 3 (цена крови) + 5 (вытянутая жизнь) = 8
    assert res["party"][0]["hp"] == 8


def test_self_heal_capped_by_hp_max():
    hurt = hero()
    hurt["hp"] = 18
    effect = {"targets": [5001], "damage": [10], "heal": [], "self_heal": 9,
              "cost_hp": 0, "cost_mp": 0, "log": []}
    res = combat.run_round(
        [hurt], [rat()], {"1": {"type": "cast", "target": 5001}},
        ctx(spell_effects={"1": effect}))
    assert res["party"][0]["hp"] == 20  # не выше hp_max
