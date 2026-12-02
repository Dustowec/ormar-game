"""Тесты: валидация всех 80 предметов брони, ценовые пропорции, сетовые бонусы 5/5."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json
from core.loader import Registry, load_all
from core.validator import validate_all
from main import _check_set_bonus, _make_party


# ---------- ID-списки брони ----------

SHIELDS = [2001, 2002, 2003, 2004, 2005]

# Leather armor: 5 рангов × 5 слотов
LEATHER_T1 = [2101, 2102, 2103, 2104, 2105]
LEATHER_T2 = [2111, 2112, 2113, 2114, 2115]
LEATHER_T3 = [2121, 2122, 2123, 2124, 2125]
LEATHER_T4 = [2131, 2132, 2133, 2134, 2135]
LEATHER_T5 = [2141, 2142, 2143, 2144, 2145]
ALL_LEATHER = LEATHER_T1 + LEATHER_T2 + LEATHER_T3 + LEATHER_T4 + LEATHER_T5

# Medium armor: 5 рангов × 5 слотов
MEDIUM_T1 = [2201, 2202, 2203, 2204, 2205]
MEDIUM_T2 = [2211, 2212, 2213, 2214, 2215]
MEDIUM_T3 = [2221, 2222, 2223, 2224, 2225]
MEDIUM_T4 = [2231, 2232, 2233, 2234, 2235]
MEDIUM_T5 = [2241, 2242, 2243, 2244, 2245]
ALL_MEDIUM = MEDIUM_T1 + MEDIUM_T2 + MEDIUM_T3 + MEDIUM_T4 + MEDIUM_T5

# Heavy armor: 5 рангов × 5 слотов
HEAVY_T1 = [2301, 2302, 2303, 2304, 2305]
HEAVY_T2 = [2311, 2312, 2313, 2314, 2315]
HEAVY_T3 = [2321, 2322, 2323, 2324, 2325]
HEAVY_T4 = [2331, 2332, 2333, 2334, 2335]
HEAVY_T5 = [2341, 2342, 2343, 2344, 2345]
ALL_HEAVY = HEAVY_T1 + HEAVY_T2 + HEAVY_T3 + HEAVY_T4 + HEAVY_T5

ALL_ARMOR = SHIELDS + ALL_LEATHER + ALL_MEDIUM + ALL_HEAVY

# Slot mapping by ID last digit: x1=chest, x2=legs, x3=head, x4=boots, x5=gloves
SLOT_BY_LAST_DIGIT = {
    "1": "chest", "2": "legs", "3": "head", "4": "boots", "5": "gloves",
}

# Set IDs for each tier
SET_ID_MAP = {}
for sid in LEATHER_T1:
    SET_ID_MAP[sid] = "leather_t1"
for sid in LEATHER_T2:
    SET_ID_MAP[sid] = "leather_t2"
for sid in LEATHER_T3:
    SET_ID_MAP[sid] = "leather_t3"
for sid in LEATHER_T4:
    SET_ID_MAP[sid] = "leather_t4"
for sid in LEATHER_T5:
    SET_ID_MAP[sid] = "leather_t5"
for sid in MEDIUM_T1:
    SET_ID_MAP[sid] = "medium_t1"
for sid in MEDIUM_T2:
    SET_ID_MAP[sid] = "medium_t2"
for sid in MEDIUM_T3:
    SET_ID_MAP[sid] = "medium_t3"
for sid in MEDIUM_T4:
    SET_ID_MAP[sid] = "medium_t4"
for sid in MEDIUM_T5:
    SET_ID_MAP[sid] = "medium_t5"
for sid in HEAVY_T1:
    SET_ID_MAP[sid] = "heavy_t1"
for sid in HEAVY_T2:
    SET_ID_MAP[sid] = "heavy_t2"
for sid in HEAVY_T3:
    SET_ID_MAP[sid] = "heavy_t3"
for sid in HEAVY_T4:
    SET_ID_MAP[sid] = "heavy_t4"
for sid in HEAVY_T5:
    SET_ID_MAP[sid] = "heavy_t5"

# Shield hidden field specs
SHIELD_SPECS = {
    2001: {"agi_penalty": -1, "fire_vulnerable": True},
    2002: {"agi_penalty": -1},
    2003: {"agi_penalty": -2, "can_stun": True},
    2004: {"agi_penalty": -3, "req_str": 8, "blocks_crossbow": True},
    2005: {"agi_penalty": -2, "blocks_crossbow": True, "magic_resist": 0.25},
}

# Chest piece IDs (last digit = 1)
CHEST_IDS = {
    "leather_t1": 2101, "leather_t2": 2111, "leather_t3": 2121,
    "leather_t4": 2131, "leather_t5": 2141,
    "medium_t1": 2201, "medium_t2": 2211, "medium_t3": 2221,
    "medium_t4": 2231, "medium_t5": 2241,
    "heavy_t1": 2301, "heavy_t2": 2311, "heavy_t3": 2321,
    "heavy_t4": 2331, "heavy_t5": 2341,
}

# Expected set bonus fields for each chest piece
EXPECTED_SET_BONUSES = {
    "leather_t1": {"name": "Обноски"},
    "leather_t2": {"name": "Лёгкий шаг", "agi_bonus": 1},
    "leather_t3": {"name": "Увёртливость", "agi_bonus": 2},
    "leather_t4": {"name": "Тень дубравы", "agi_bonus": 3},
    "leather_t5": {"name": "Звериное чутьё", "agi_bonus": 4, "poison_resist": True, "acid_resist": True},
    "medium_t1": {"name": "Рваный стёпач с ржавыми кольцами"},
    "medium_t2": {"name": "Закалка наёмника", "con_bonus": 1},
    "medium_t3": {"name": "Крепкий хват", "str_bonus": 1, "con_bonus": 1},
    "medium_t4": {"name": "Ветеран Бастиона", "str_bonus": 2, "con_bonus": 2},
    "medium_t5": {"name": "Универсальный боец", "str_bonus": 3, "agi_bonus": 3, "con_bonus": 3},
    "heavy_t1": {"name": "Ржавое железо"},
    "heavy_t2": {"name": "Тяжёлая поступь"},
    "heavy_t3": {"name": "Железная стена", "armor_bonus": 3},
    "heavy_t4": {"name": "Несокрушимый", "armor_bonus": 5, "str_bonus": 2},
    "heavy_t5": {"name": "Живой бастион", "armor_bonus": 8, "str_bonus": 3, "magic_absorb": True},
}

# Heavy helmet IDs (slot=head, tier 3-5): last digit=3, tier 3-5
HEAVY_HELMETS = [2323, 2333, 2343]

# Magical items
MAGICAL_ARMOR = set(LEATHER_T5 + MEDIUM_T5 + HEAVY_T5) | {2005}

# Expected full set prices (for ratio verification)
# Leather: T1=3000, T2=10000, T3=30000, T4=80000, T5=250000
# Medium: T1=6000, T2=20000, T3=60000, T4=160000, T5=500000
# Heavy: T1=12000, T2=40000, T3=120000, T4=320000, T5=1000000
LEATHER_SET_PRICES = {1: 3000, 2: 10000, 3: 30000, 4: 80000, 5: 250000}
MEDIUM_SET_PRICES = {1: 6000, 2: 20000, 3: 60000, 4: 160000, 5: 500000}
HEAVY_SET_PRICES = {1: 12000, 2: 40000, 3: 120000, 4: 320000, 5: 1000000}


# ---------- Валидация ----------

def test_validate_all_armor_passes():
    """Все 80 JSON-файлов в data/armors/ проходят валидацию."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    total, errors = validate_all(data_dir)
    assert not errors, f"Валидация провалена: {errors}"
    armor_count = sum(1 for eid in range(2000, 3000) if Path(data_dir / "armors" / f"{eid}.json").exists())
    assert armor_count == 80, f"Ожидается 80 файлов брони, найдено {armor_count}"


# ---------- Registry ----------

def test_armor_registry_loads_all():
    """Registry загружает все 80 предметов брони."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    armors = reg.of_type("armor")
    for aid in ALL_ARMOR:
        assert aid in armors, f"Броня ID={aid} не загружена в Registry"


def test_armor_count():
    """Всего 80 предметов: 5 offhand + 75 armor (3×5×5)."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    armors = reg.of_type("armor")
    assert len(armors) == 80, f"Ожидается 80 предметов брони, загружено {len(armors)}"


def test_armor_shields():
    """5 щитов: slot=offhand, set_id='shield'."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    for sid in SHIELDS:
        s = reg.get(sid)
        assert s["slot"] == "offhand", f"ID={sid}: slot={s['slot']}, ожидалось offhand"
        assert s["set_id"] == "shield", f"ID={sid}: set_id={s['set_id']}, ожидалось shield"
        assert "armor" in s and s["armor"] > 0, f"ID={sid}: armor должен быть > 0"


def test_armor_shield_hidden_fields():
    """Каждый щит содержит ожидаемые hidden поля."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    for sid, expected in SHIELD_SPECS.items():
        s = reg.get(sid)
        hidden = s.get("hidden", {})
        for key, val in expected.items():
            assert key in hidden, f"ID={sid}: нет поля {key} в hidden"
            assert hidden[key] == val, f"ID={sid}: hidden[{key}]={hidden[key]}, ожидалось {val}"


def test_armor_slot_mapping():
    """Правильное распределение слотов: x1=chest, x2=legs, x3=head, x4=boots, x5=gloves."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    for aid in ALL_LEATHER + ALL_MEDIUM + ALL_HEAVY:
        a = reg.get(aid)
        last_digit = str(aid)[-1]
        expected_slot = SLOT_BY_LAST_DIGIT[last_digit]
        assert a["slot"] == expected_slot, (
            f"ID={aid}: slot={a['slot']}, ожидалось {expected_slot} (last_digit={last_digit})"
        )


def test_armor_set_ids():
    """Каждый предмет имеет правильный set_id."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    for aid, expected_set_id in SET_ID_MAP.items():
        a = reg.get(aid)
        assert a["set_id"] == expected_set_id, (
            f"ID={aid}: set_id={a['set_id']}, ожидалось {expected_set_id}"
        )


def test_armor_all_have_required_fields():
    """Каждый предмет брони содержит все обязательные поля."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    required = {"id", "name", "set_id", "slot", "armor", "price_copper", "visible", "hidden"}
    for aid in ALL_ARMOR:
        a = reg.get(aid)
        for field in required:
            assert field in a, f"ID={aid}: нет поля {field}"
        assert len(a["visible"]) > 0, f"ID={aid}: visible пустой"
        assert isinstance(a["hidden"], dict), f"ID={aid}: hidden должен быть dict"


# ---------- Ценовые пропорции ----------

def _set_price_for_tier(tier_type, tier_num, reg):
    """Суммирует price_copper всех 5 слотов для заданного set_id."""
    prefix_map = {
        "leather": 2100, "medium": 2200, "heavy": 2300,
    }
    prefix = prefix_map[tier_type]
    total = 0
    for slot_digit in range(1, 6):
        aid = prefix + (tier_num - 1) * 10 + slot_digit
        a = reg.get(aid)
        assert a is not None, f"ID={aid} не найден"
        total += a["price_copper"]
    return total


def test_armor_price_ratios():
    """
    Ценовые пропорции полного сета:
    - medium = ×2 от leather
    - heavy = ×4 от leather
    для каждого ранга (T1–T5).
    """
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)

    for tier_num in range(1, 6):
        leather_total = _set_price_for_tier("leather", tier_num, reg)
        medium_total = _set_price_for_tier("medium", tier_num, reg)
        heavy_total = _set_price_for_tier("heavy", tier_num, reg)

        assert medium_total == leather_total * 2, (
            f"T{tier_num}: medium set price={medium_total}, expected={leather_total * 2} (leather={leather_total})"
        )
        assert heavy_total == leather_total * 4, (
            f"T{tier_num}: heavy set price={heavy_total}, expected={leather_total * 4} (leather={leather_total})"
        )


def test_armor_individual_price_ratios():
    """
    Каждая часть кожаной брони имеет соответствующую часть
    комбинированной (×2) и стальной (×4) брони с тем же рангом и слотом.
    """
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)

    prefix_map = {"leather": 2100, "medium": 2200, "heavy": 2300}
    for tier_num in range(1, 6):
        for slot_digit in range(1, 6):
            leather_id = prefix_map["leather"] + (tier_num - 1) * 10 + slot_digit
            medium_id = prefix_map["medium"] + (tier_num - 1) * 10 + slot_digit
            heavy_id = prefix_map["heavy"] + (tier_num - 1) * 10 + slot_digit

            leather = reg.get(leather_id)
            medium = reg.get(medium_id)
            heavy = reg.get(heavy_id)

            assert medium["price_copper"] == leather["price_copper"] * 2, (
                f"T{tier_num} slot {slot_digit}: medium={medium['price_copper']}, "
                f"expected={leather['price_copper'] * 2} (leather={leather['price_copper']})"
            )
            assert heavy["price_copper"] == leather["price_copper"] * 4, (
                f"T{tier_num} slot {slot_digit}: heavy={heavy['price_copper']}, "
                f"expected={leather['price_copper'] * 4} (leather={leather['price_copper']})"
            )


# ---------- Сетовые бонусы ----------

def test_armor_chest_set_bonuses():
    """Каждая chest-часть (ID x1) содержит set_bonus с корректными полями."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)

    for set_id, chest_id in CHEST_IDS.items():
        chest = reg.get(chest_id)
        assert chest["slot"] == "chest", f"ID={chest_id}: slot={chest['slot']}, ожидалось chest"
        hidden = chest.get("hidden", {})
        assert "set_bonus" in hidden, f"ID={chest_id}: нет set_bonus в hidden"
        assert "set_pieces" in hidden, f"ID={chest_id}: нет set_pieces в hidden"
        assert hidden["set_pieces"] == 5, f"ID={chest_id}: set_pieces={hidden['set_pieces']}, ожидалось 5"

        bonus = hidden["set_bonus"]
        expected = EXPECTED_SET_BONUSES[set_id]
        for key, val in expected.items():
            assert key in bonus, f"ID={chest_id}: set_bonus.{key} отсутствует"
            assert bonus[key] == val, (
                f"ID={chest_id}: set_bonus.{key}={bonus[key]}, ожидалось {val}"
            )


def test_armor_non_chest_no_set_bonus():
    """Только chest-части содержат set_bonus; остальные — только set_pieces."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)

    for aid in ALL_LEATHER + ALL_MEDIUM + ALL_HEAVY:
        if str(aid)[-1] == "1":
            continue  # chest pieces have set_bonus
        a = reg.get(aid)
        hidden = a.get("hidden", {})
        assert "set_bonus" not in hidden, (
            f"ID={aid} (slot={a['slot']}): не должен содержать set_bonus"
        )
        assert "set_pieces" in hidden, f"ID={aid}: должен содержать set_pieces"


def test_armor_heavy_helmets_face_protected():
    """Шлемы heavy_t3–t5 (2323, 2333, 2343) имеют face_protected=true и wits_penalty=-1."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)

    for hid in HEAVY_HELMETS:
        h = reg.get(hid)
        assert h["slot"] == "head", f"ID={hid}: slot={h['slot']}, ожидалось head"
        hidden = h.get("hidden", {})
        assert hidden.get("face_protected") is True, f"ID={hid}: face_protected не True"
        assert hidden.get("wits_penalty") == -1, f"ID={hid}: wits_penalty={hidden.get('wits_penalty')}, ожидалось -1"


def test_armor_t5_magical_tags():
    """T5 предметы и щит 2005 имеют тег 'magical'."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)

    for aid in MAGICAL_ARMOR:
        a = reg.get(aid)
        tags = a.get("tags", [])
        assert "magical" in tags, f"ID={aid}: отсутствует тег 'magical'"


def test_armor_non_t5_no_magical_tag():
    """Предметы ниже T5 не имеют тега 'magical' (кроме щитов, которые определяются отдельно)."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)

    non_magical = (
        ALL_LEATHER[:20] + ALL_MEDIUM[:20] + ALL_HEAVY[:20]
    )  # T1-T4 все слоты
    for aid in non_magical:
        a = reg.get(aid)
        tags = a.get("tags", [])
        assert "magical" not in tags, f"ID={aid}: не должен иметь тег 'magical'"


# ---------- Сетовые бонусы в бою ----------

def _mock_state(equipment_ids):
    """Создаёт mock state с заданным оборудованием."""
    class MockState:
        def __init__(self):
            self.player = {
                "id": 1, "name": "Бурт", "hp": 100, "hp_max": 100,
                "mp": 20, "mp_max": 20,
                "stats": {"STR": 8, "AGI": 6, "CON": 7, "WITS": 6},
                "equipment": equipment_ids,
                "spells": [], "tags": ["has_blood", "grounded"],
            }
            self.data = {
                "rules": {
                    "fists_damage": [1, 3],
                },
            }
    return MockState()


def test_set_bonus_detection_no_set():
    """Без собранного сета _check_set_bonus возвращает None."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    # Экипируем случайные предметы без совпадающего set_id
    equip = {"chest": 2101, "legs": 2202, "boots": 2303}
    state = _mock_state(equip)
    result = _check_set_bonus(state, reg)
    assert result is None, f"Ожидается None, получено {result}"


def test_set_bonus_detection_5x5_leather():
    """Сбор leather_t5 5/5 активирует бонус."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    equip = {
        "chest": 2141, "legs": 2142, "boots": 2144,
        "gloves": 2145, "head": 2143,
    }
    state = _mock_state(equip)
    result = _check_set_bonus(state, reg)
    assert result is not None, "Ожидается активация set bonus для leather_t5 5/5"
    assert result["set_id"] == "leather_t5"
    assert result["bonus"]["name"] == "Звериное чутьё"
    assert result["bonus"]["agi_bonus"] == 4


def test_set_bonus_detection_5x5_medium():
    """Сбор medium_t3 5/5 активирует бонус."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    equip = {
        "chest": 2221, "legs": 2222, "boots": 2224,
        "gloves": 2225, "head": 2223,
    }
    state = _mock_state(equip)
    result = _check_set_bonus(state, reg)
    assert result is not None
    assert result["set_id"] == "medium_t3"
    assert result["bonus"]["str_bonus"] == 1
    assert result["bonus"]["con_bonus"] == 1


def test_set_bonus_detection_5x5_heavy():
    """Сбор heavy_t4 5/5 активирует бонус."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    equip = {
        "chest": 2331, "legs": 2332, "boots": 2334,
        "gloves": 2335, "head": 2333,
    }
    state = _mock_state(equip)
    result = _check_set_bonus(state, reg)
    assert result is not None
    assert result["set_id"] == "heavy_t4"
    assert result["bonus"]["armor_bonus"] == 5
    assert result["bonus"]["str_bonus"] == 2


def test_set_bonus_detection_partial():
    """Частичный сбор (4/5) НЕ активирует бонус."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    equip = {
        "chest": 2131, "legs": 2132, "boots": 2134,
        "gloves": 2135,
        # нет head (2133)
    }
    state = _mock_state(equip)
    result = _check_set_bonus(state, reg)
    assert result is None, f"Ожидается None для 4/5, получено {result}"


def test_set_bonus_stat_application():
    """_make_party применяет бонусы set_bonus к stats и armor."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)

    # Экипируем leather_t5 5/5
    equip = {
        "chest": 2141, "legs": 2142, "boots": 2144,
        "gloves": 2145, "head": 2143,
    }
    state = _mock_state(equip)
    party = _make_party(state, reg)

    fighter = party[0]
    # Базовые stats: STR=8, AGI=6, CON=7
    # leather_t5 bonus: +4 AGI
    assert fighter["stats"]["AGI"] == 10, (
        f"Ожидается AGI=10 (6+4), получено {fighter['stats']['AGI']}"
    )
    assert fighter["stats"]["STR"] == 8, f"STR не должен меняться, получено {fighter['stats']['STR']}"
    assert fighter["stats"]["CON"] == 7, f"CON не должен меняться, получено {fighter['stats']['CON']}"
    # set_name должен быть установлен
    assert fighter["set_name"] == "Звериное чутьё", (
        f"Ожидается 'Звериное чутьё', получено {fighter['set_name']}"
    )


def test_set_bonus_armor_application():
    """_player_armor суммирует armor предметов + armor_bonus из set_bonus."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)

    # Экипируем heavy_t5 5/5: armor = 7×5 = 35 + armor_bonus 8 = 43
    equip = {
        "chest": 2341, "legs": 2342, "boots": 2344,
        "gloves": 2345, "head": 2343,
    }
    state = _mock_state(equip)

    from main import _player_armor, _check_set_bonus
    # Явная проверка: set bonus обнаруживается
    set_info = _check_set_bonus(state, reg)
    assert set_info is not None, f"_check_set_bonus вернул None для heavy_t5 5/5"
    assert set_info["bonus"].get("armor_bonus") == 8, (
        f"armor_bonus в set_bonus: {set_info['bonus'].get('armor_bonus')}"
    )
    total_armor = _player_armor(state, reg)
    # 5 предметов × armor=7 = 35 + armor_bonus=8 = 43
    assert total_armor == 43, f"Ожидается armor=43, получено {total_armor}"


def test_set_bonus_medium_full_stats():
    """medium_t5 5/5: +3 STR, +3 AGI, +3 CON."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)

    equip = {
        "chest": 2241, "legs": 2242, "boots": 2244,
        "gloves": 2245, "head": 2243,
    }
    state = _mock_state(equip)
    party = _make_party(state, reg)
    fighter = party[0]

    assert fighter["stats"]["STR"] == 11, f"STR: ожидалось 11 (8+3), получено {fighter['stats']['STR']}"
    assert fighter["stats"]["AGI"] == 9, f"AGI: ожидалось 9 (6+3), получено {fighter['stats']['AGI']}"
    assert fighter["stats"]["CON"] == 10, f"CON: ожидалось 10 (7+3), получено {fighter['stats']['CON']}"
    assert fighter["set_name"] == "Универсальный боец"


def test_set_bonus_heavy_full_stats():
    """heavy_t5 5/5: +8 armor, +3 STR."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)

    equip = {
        "chest": 2341, "legs": 2342, "boots": 2344,
        "gloves": 2345, "head": 2343,
    }
    state = _mock_state(equip)

    from main import _player_armor, _check_set_bonus
    # Явная проверка: set bonus обнаруживается
    set_info = _check_set_bonus(state, reg)
    assert set_info is not None, f"_check_set_bonus вернул None для heavy_t5 5/5"

    party = _make_party(state, reg)
    fighter = party[0]

    assert fighter["stats"]["STR"] == 11, f"STR: ожидалось 11 (8+3), получено {fighter['stats']['STR']}"
    assert fighter["set_name"] == "Живой бастион"

    total_armor = _player_armor(state, reg)
    assert total_armor == 43, f"armor: ожидалось 43 (35+8), получено {total_armor}"


# ---------- new_game.json consistency ----------

def test_new_game_chest_equipment_is_valid():
    """new_game.json chest equipment ссылается на валидный chest armor, не на щит."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)

    with open(data_dir / "new_game.json") as f:
        ng = json.load(f)

    chest_id = ng["player"]["equipment"]["chest"]
    chest_item = reg.get(chest_id)
    assert chest_item is not None, f"new_game.json chest ID={chest_id} не найден в Registry"
    assert chest_item["slot"] == "chest", (
        f"new_game.json chest ID={chest_id} имеет slot={chest_item['slot']}, ожидалось chest"
    )
    assert chest_item["set_id"] == "leather_t1", (
        f"new_game.json chest ID={chest_id} set_id={chest_item['set_id']}, ожидалось leather_t1"
    )


def test_no_duplicate_armor_ids():
    """Нет дубликатов ID среди всех предметов брони."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    all_ids = list(reg.by_id.keys())
    armor_ids = [aid for aid in all_ids if 2000 <= aid <= 2999]
    assert len(armor_ids) == len(set(armor_ids)), (
        f"Обнаружены дубликаты ID в диапазоне 2000-2999: {[x for x in armor_ids if armor_ids.count(x) > 1]}"
    )
