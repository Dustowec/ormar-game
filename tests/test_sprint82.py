"""Тесты Спринта 8.2: empty_bottle, immune_physical, self_heal, all_enemies."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from systems import combat, spells


# ---------- empty_bottle (логика в main.py, но тестируем через data) ----------

def test_liquid_loot_requires_bottles():
    """Жидкий лут требует пустые склянки. Проверяем, что is_liquid=true."""
    import json
    loot = json.load(open(Path(__file__).resolve().parent.parent / "data" / "loot" / "11009.json", encoding="utf-8"))
    assert loot["is_liquid"] is True
    assert "химер" in loot["name"].lower()


def test_non_liquid_loot_no_bottle():
    """Нежидкий лут не требует склянок."""
    import json
    loot = json.load(open(Path(__file__).resolve().parent.parent / "data" / "loot" / "11001.json"))
    assert loot["is_liquid"] is False


def test_rules_have_empty_bottle_id():
    """В rules есть empty_bottle_id."""
    import json
    rules = json.load(open(Path(__file__).resolve().parent.parent / "data" / "new_game.json"))["rules"]
    assert "empty_bottle_id" in rules
    assert rules["empty_bottle_id"] == 3001


# ---------- immune_physical ----------


def test_immune_physical_blocks_normal_attack():
    """Обычная атака не бьёт immune_physical."""
    attacker = {
        "name": "Бурт",
        "stats": {"AGI": 6},
        "weapon": {"damage": [3, 6], "tags": []},
    }
    defender = {
        "name": "Призрак",
        "stats": {"AGI": 10},
        "hp": 50,
        "hp_max": 50,
        "tags": ["immune_physical", "incorporeal"],
        "armor": 5,
    }
    import random
    rng = random.Random(42)
    context = {"rules": {"hit_base": 0.65, "hit_agi": 0.03, "hit_min": 0.05, "hit_max": 0.95, "min_damage": 1, "defend_multiplier": 2}, "rng": rng}
    res = combat.resolve_attack(attacker, defender, attacker["weapon"], context)
    assert res["damage"] == 0, f"Обычная атака должна наносить 0 урона при免疫_physical, получено: {res['damage']}"


def test_immune_physical_allows_magical_attack():
    """Магическое оружие (magical) бьёт immune_physical."""
    attacker = {
        "name": "Бурт",
        "stats": {"AGI": 20},  # высокий AGI для гарантированного попадания
        "weapon": {"damage": [3, 6], "tags": ["magical"]},
    }
    defender = {
        "name": "Призрак",
        "stats": {"AGI": 1},
        "hp": 50,
        "hp_max": 50,
        "tags": ["immune_physical", "incorporeal"],
        "armor": 5,
    }
    import random
    rng = random.Random(1)
    context = {"rules": {"hit_base": 0.65, "hit_agi": 0.03, "hit_min": 0.05, "hit_max": 0.95, "min_damage": 1, "defend_multiplier": 2}, "rng": rng}
    res = combat.resolve_attack(attacker, defender, attacker["weapon"], context)
    assert res["damage"] > 0, f"Магическое оружие должно бить immune_physical, получено: {res['damage']}"


def test_immune_physical_allows_blessed_attack():
    """Благословлённое оружие (blessed) бьёт immune_physical."""
    attacker = {
        "name": "Бурт",
        "stats": {"AGI": 20},
        "weapon": {"damage": [3, 6], "tags": ["blessed"]},
    }
    defender = {
        "name": "Призрак",
        "stats": {"AGI": 1},
        "hp": 50,
        "hp_max": 50,
        "tags": ["immune_physical", "incorporeal"],
        "armor": 5,
    }
    import random
    rng = random.Random(1)
    context = {"rules": {"hit_base": 0.65, "hit_agi": 0.03, "hit_min": 0.05, "hit_max": 0.95, "min_damage": 1, "defend_multiplier": 2}, "rng": rng}
    res = combat.resolve_attack(attacker, defender, attacker["weapon"], context)
    assert res["damage"] > 0, f"Благословлённое оружие должно бить immune_physical, получено: {res['damage']}"


def test_no_immune_physical_takes_damage():
    """Цель без immune_physical получает урон normally."""
    attacker = {
        "name": "Бурт",
        "stats": {"AGI": 6},
        "weapon": {"damage": [5, 10], "tags": []},
    }
    defender = {
        "name": "Крыса",
        "stats": {"AGI": 3},
        "hp": 18,
        "hp_max": 18,
        "tags": ["has_blood"],
        "armor": 1,
    }
    import random
    rng = random.Random(1)  # фиксированный рандом для предсказуемости
    context = {"rules": {"hit_base": 0.65, "hit_agi": 0.03, "hit_min": 0.05, "hit_max": 0.95, "min_damage": 1, "defend_multiplier": 2}, "rng": rng}
    res = combat.resolve_attack(attacker, defender, attacker["weapon"], context)
    assert res["hit"] is True
    assert res["damage"] > 0, f"Обычная цель должна получать урон"


# ---------- self_heal (vampirism) ----------


def test_self_heal_in_resolve():
    """spells.resolve возвращает self_heal."""
    spell = {"name": "Вытягивание жизни", "cost": {"hp": 3}, "damage": 10, "self_heal": 5}
    caster = {"name": "Бурт", "mp": 20, "hp": 50}
    targets = [{"id": 1}]
    res = spells.resolve(spell, caster, targets, {})
    assert res["self_heal"] == 5
    assert res["damage"] == [10]


def test_self_heal_zero_for_non_blood():
    """Заклинания без self_heal возвращают 0."""
    spell = {"name": "Стрела огня", "cost": {"mp": 5}, "damage": 15}
    caster = {"name": "Бурт", "mp": 20, "hp": 50}
    targets = [{"id": 1}]
    res = spells.resolve(spell, caster, targets, {})
    assert res["self_heal"] == 0


# ---------- all_enemies (AoE) ----------


def test_all_enemies_resolve():
    """spells.resolve_all_enemies бьёт всех врагов."""
    spell = {"name": "Огненный шторм", "cost": {"mp": 25}, "damage": 30}
    caster = {"name": "Бурт", "mp": 20, "hp": 50}
    enemies = [
        {"id": 5001, "hp": 18},
        {"id": 5002, "hp": 14},
        {"id": 5003, "hp": 22},
    ]
    res = spells.resolve_all_enemies(spell, caster, enemies, {})
    assert len(res["damage"]) == 3
    assert all(d == 30 for d in res["damage"])
    assert res["cost_mp"] == 25


def test_all_enemies_target_type():
    """Заклинания с target_type=all_enemies существуют."""
    import json
    spell_data = json.load(open(Path(__file__).resolve().parent.parent / "data" / "spells" / "9004.json"))
    assert spell_data["target_type"] == "all_enemies"
    assert spell_data["school"] == "fire"


def test_all_enemies_multiple_spells():
    """Проверяем, что несколько AoE-заклинаний существуют."""
    import json
    aoe_ids = [9004, 9013, 9022, 9025, 9031, 9036, 9041, 9044, 9054, 9055, 9063, 9066, 9073, 9076, 9079]
    spells_dir = Path(__file__).resolve().parent.parent / "data" / "spells"
    for sid in aoe_ids:
        path = spells_dir / f"{sid}.json"
        assert path.exists(), f"Отсутствует AoE-заклинание {sid}"
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["target_type"] == "all_enemies", f"{sid} не является AoE"


# ---------- grimoire: 8 schools ----------


def test_gimme_8_schools():
    """Гримуар содержит заклинания 8 школ."""
    import json
    spells_dir = Path(__file__).resolve().parent.parent / "data" / "spells"
    schools = set()
    for path in spells_dir.glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        schools.add(data["school"])
    expected = {"fire", "water", "earth", "air", "lightning", "light", "blood", "necromancy"}
    assert expected.issubset(schools), f"Отсутствуют школы: {expected - schools}"


def test_gimme_40_plus_spells():
    """Гримуар содержит 40+ заклинаний."""
    import json
    spells_dir = Path(__file__).resolve().parent.parent / "data" / "spells"
    count = len(list(spells_dir.glob("*.json")))
    assert count >= 40, f"Ожидается 40+ заклинаний, получено: {count}"
