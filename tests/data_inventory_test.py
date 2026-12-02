"""Тесты: загрузка всех видов оружия и модификаторов через Registry + валидация."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.loader import Registry, load_all
from core.validator import validate_all


# ---------- ID-списки создаваемого оружия ----------

ONE_HANDED_SWORDS = [1001, 1002, 1003, 1004, 1005]
AXES = [1011, 1012, 1013, 1014, 1015]
MACES = [1021, 1022, 1023, 1024, 1025]
SPEARS = [1031, 1032, 1033, 1034, 1035]
RANGED = [1041, 1042, 1043, 1044, 1045]
ALL_WEAPONS = ONE_HANDED_SWORDS + AXES + MACES + SPEARS + RANGED
ALL_MODIFIERS = [13001, 13002, 13003, 13004, 13005]

WEAPON_TYPES = {
    1001: "sword", 1002: "sword", 1003: "sword", 1004: "sword", 1005: "sword",
    1011: "axe", 1012: "axe", 1013: "axe", 1014: "axe", 1015: "axe",
    1021: "mace", 1022: "mace", 1023: "mace", 1024: "mace", 1025: "mace",
    1031: "spear", 1032: "spear", 1033: "spear", 1034: "spear", 1035: "spear",
    1041: "bow", 1042: "bow", 1043: "crossbow", 1044: "heavy_crossbow", 1045: "crossbow",
}

SLOTS = {
    1001: "main_hand", 1002: "main_hand", 1003: "main_hand", 1004: "main_hand", 1005: "main_hand",
    1011: "two_handed", 1012: "two_handed", 1013: "two_handed", 1014: "two_handed", 1015: "two_handed",
    1021: "two_handed", 1022: "two_handed", 1023: "two_handed", 1024: "two_handed", 1025: "two_handed",
    1031: "two_handed", 1032: "two_handed", 1033: "two_handed", 1034: "two_handed", 1035: "two_handed",
    1041: "ranged", 1042: "ranged", 1043: "ranged", 1044: "ranged", 1045: "ranged",
}

MAGICAL_WEAPONS = {1005, 1015, 1025, 1035}

KINDS = {
    13001: "blessing", 13002: "blessing",
    13003: "curse", 13004: "curse",
    13005: "enchantment",
}


# ---------- Валидация всего data/ ----------


def test_validate_all_passes():
    """Все JSON-файлы в data/ проходят валидацию."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    total, errors = validate_all(data_dir)
    assert not errors, f"Валидация провалена: {errors}"
    assert total > 0, "Не найдено ни одного JSON-файла"


# ---------- Registry: загрузка оружия ----------


def test_registry_loads_all_weapons():
    """Registry загружает все 25 видов оружия."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    weapons = reg.of_type("weapon")
    for wid in ALL_WEAPONS:
        assert wid in weapons, f"Оружие ID={wid} не загружено в Registry"


def test_registry_weapons_have_required_fields():
    """Каждое оружие содержит обязательные поля."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    for wid in ALL_WEAPONS:
        w = reg.get(wid)
        assert "name" in w, f"ID={wid}: нет name"
        assert "damage" in w, f"ID={wid}: нет damage"
        assert isinstance(w["damage"], list) and len(w["damage"]) == 2, f"ID={wid}: damage должен быть [min, max]"
        assert "visible" in w, f"ID={wid}: нет visible"
        assert "hidden" in w, f"ID={wid}: нет hidden"
        assert len(w["visible"]) > 0, f"ID={wid}: visible пустой"


def test_registry_weapons_have_correct_types():
    """Каждое оружие имеет правильный weapon_type и slot."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    for wid in ALL_WEAPONS:
        w = reg.get(wid)
        assert w["weapon_type"] == WEAPON_TYPES[wid], f"ID={wid}: weapon_type={w['weapon_type']}, ожидалось {WEAPON_TYPES[wid]}"
        assert w["slot"] == SLOTS[wid], f"ID={wid}: slot={w['slot']}, ожидалось {SLOTS[wid]}"


def test_registry_magical_weapons_have_tags():
    """Магическое оружие содержит тег 'magical'."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    for wid in MAGICAL_WEAPONS:
        w = reg.get(wid)
        tags = w.get("tags", [])
        assert "magical" in tags, f"ID={wid}: ожидаемый тег 'magical' отсутствует"


def test_registry_one_handed_swords():
    """Одноручные клинки: slot=main_hand, weapon_type=sword."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    for wid in ONE_HANDED_SWORDS:
        w = reg.get(wid)
        assert w["slot"] == "main_hand"
        assert w["weapon_type"] == "sword"


def test_registry_two_handed():
    """Двуручное оружие: slot=two_handed."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    for wid in AXES + MACES + SPEARS:
        w = reg.get(wid)
        assert w["slot"] == "two_handed"


def test_registry_ranged():
    """Дистанционное оружие: slot=ranged."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    for wid in RANGED:
        w = reg.get(wid)
        assert w["slot"] == "ranged"


def test_registry_ranged_weapons_have_reload():
    """Дистанционное оружие содержит reload_turns в hidden."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    for wid in RANGED:
        w = reg.get(wid)
        hidden = w.get("hidden", {})
        assert "reload_turns" in hidden, f"ID={wid}: нет reload_turns в hidden"


def test_registry_ranged_weapons_have_armor_penetration():
    """Дистанционное оружие содержит armor_penetration в hidden."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    for wid in RANGED:
        w = reg.get(wid)
        hidden = w.get("hidden", {})
        assert "armor_penetration" in hidden, f"ID={wid}: нет armor_penetration в hidden"


def test_registry_heavy_crossbow_carapace_piercer():
    """Тяжёлый замковый арбалет (1044) пробивает панцирь."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    w = reg.get(1044)
    hidden = w.get("hidden", {})
    assert hidden.get("carapace_piercer") is True


def test_registry_concealed_crossbow():
    """Арбалет скрытого ношения (1045) имеет concealed=true."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    w = reg.get(1045)
    hidden = w.get("hidden", {})
    assert hidden.get("concealed") is True


# ---------- Registry: загрузка модификаторов ----------


def test_registry_loads_all_modifiers():
    """Registry загружает все 5 модификаторов."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    mods = reg.of_type("modifier")
    for mid in ALL_MODIFIERS:
        assert mid in mods, f"Модификатор ID={mid} не загружен в Registry"


def test_registry_modifiers_have_required_fields():
    """Каждый модификатор содержит обязательные поля."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    for mid in ALL_MODIFIERS:
        m = reg.get(mid)
        assert "name" in m, f"ID={mid}: нет name"
        assert "kind" in m, f"ID={mid}: нет kind"
        assert "effects" in m, f"ID={mid}: нет effects"
        assert "visible" in m, f"ID={mid}: нет visible"
        assert len(m["visible"]) > 0, f"ID={mid}: visible пустой"


def test_registry_modifiers_have_correct_kinds():
    """Модификаторы имеют правильные kind."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    for mid in ALL_MODIFIERS:
        m = reg.get(mid)
        assert m["kind"] == KINDS[mid], f"ID={mid}: kind={m['kind']}, ожидалось {KINDS[mid]}"


def test_registry_blessing_tags():
    """Благословения содержат тег 'blessed' в effects."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    for mid in [13001, 13002]:
        m = reg.get(mid)
        effects = m.get("effects", {})
        assert "tags" in effects, f"ID={mid}: нет tags в effects"
        assert "blessed" in effects["tags"], f"ID={mid}: ожидаемый тег 'blessed' отсутствует"


def test_registry_curse_tags():
    """Проклятия содержат тег 'cursed' в effects."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    for mid in [13003, 13004]:
        m = reg.get(mid)
        effects = m.get("effects", {})
        assert "tags" in effects, f"ID={mid}: нет tags в effects"
        assert "cursed" in effects["tags"], f"ID={mid}: ожидаемый тег 'cursed' отсутствует"


def test_registry_overloaded_steel_effects():
    """Перегруженная сталь (13005): damage_multiplier=1.4, unrepairable, explode_on_zero."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    m = reg.get(13005)
    effects = m.get("effects", {})
    assert effects.get("damage_multiplier") == 1.4
    assert effects.get("unrepairable") is True
    assert effects.get("explode_on_zero") is True
    assert effects.get("durability_drain_multiplier") == 3.0


def test_registry_lifesteal_modifier():
    """Кровожадный (13003): lifesteal_on_kill_has_blood=true."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    m = reg.get(13003)
    effects = m.get("effects", {})
    assert effects.get("lifesteal_on_kill_has_blood") is True


def test_registry_whispering_modifier():
    """Шепчущий (13004): крит-бонус, штраф к WITS и лояльности."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    m = reg.get(13004)
    effects = m.get("effects", {})
    assert effects.get("crit_chance_bonus") == 15
    assert effects.get("wits_penalty") == 2
    assert effects.get("loyalty_penalty_per_turn") == 0.5


def test_registry_solar_modifier_night_penalty():
    """Солнечный (13002): огненный урон днём, штраф ночью."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    m = reg.get(13002)
    effects = m.get("effects", {})
    assert effects.get("fire_damage_day") == 3
    assert effects.get("night_penalty") is True


def test_registry_holy_modifier_undead_bonus():
    """Освящённый (13001): бонус урона против нежити и призраков."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    m = reg.get(13001)
    effects = m.get("effects", {})
    assert effects.get("undead_damage_bonus") == 4
    assert effects.get("ghost_damage_bonus") == 4


# ---------- Счётчики ----------


def test_total_weapon_count():
    """Всего 25 видов оружия (5 категорий по 5)."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    weapons = reg.of_type("weapon")
    assert len(weapons) == 25, f"Ожидается 25 видов оружия, загружено {len(weapons)}"


def test_total_modifier_count():
    """Всего 5 модификаторов."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    mods = reg.of_type("modifier")
    assert len(mods) == 5, f"Ожидается 5 модификаторов, загружено {len(mods)}"


def test_no_duplicate_ids():
    """Нет дубликатов ID среди оружия и модификаторов."""
    data_dir = Path(__file__).resolve().parent.parent / "data"
    reg = load_all(data_dir)
    all_ids = list(reg.by_id.keys())
    assert len(all_ids) == len(set(all_ids)), f"Обнаружены дубликаты ID: {all_ids}"
