"""Тесты травника, зелий и рецептов Ормара."""
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.validator import validate_all
from systems import crafting


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
UTF8 = {"encoding": "utf-8"}


# ======================== Травы ========================

HERB_IDS = list(range(12001, 12013))

HERB_EXPECTED = {
    12001: {"name": "Пырей и конский щавель", "category": "trash", "price_copper": 1},
    12002: {"name": "Горькая полынь", "category": "trash", "price_copper": 1},
    12003: {"name": "Лопух-репейник", "category": "trash", "price_copper": 1},
    12004: {"name": "Кровохлёбка", "category": "medicinal", "price_copper": 3},
    12005: {"name": "Серебряный мох", "category": "medicinal", "price_copper": 5},
    12006: {"name": "Золотой корень", "category": "medicinal", "price_copper": 25},
    12007: {"name": "Вороний глаз", "category": "poison", "price_copper": 8},
    12008: {"name": "Болиголов пятнистый", "category": "poison", "price_copper": 15},
    12009: {"name": "Огнецвет", "category": "poison", "price_copper": 30},
    12010: {"name": "Лунная росянка", "category": "arcane", "price_copper": 300},
    12011: {"name": "Пепельник (Трупоцвет)", "category": "arcane", "price_copper": 150},
    12012: {"name": "Слёзы Могрита (Чёрный папоротник)", "category": "arcane", "price_copper": 1000},
}


def test_all_herbs_exist():
    """Все 12 трав существуют и загружаются."""
    for herb_id in HERB_IDS:
        path = DATA_DIR / "herbs" / f"{herb_id}.json"
        assert path.exists(), f"Трава {herb_id} не найдена в {path}"
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["id"] == herb_id


def test_herb_fields():
    """Проверка полей и значений каждой травы."""
    for herb_id, expected in HERB_EXPECTED.items():
        path = DATA_DIR / "herbs" / f"{herb_id}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["name"] == expected["name"], f"{herb_id}: имя не совпадает"
        assert data["category"] == expected["category"], f"{herb_id}: категория не совпадает"
        assert data["price_copper"] == expected["price_copper"], f"{herb_id}: цена не совпадает"
        assert "visible" in data, f"{herb_id}: отсутствует visible"
        assert "hidden" in data, f"{herb_id}: отсутствует hidden"
        assert "effect" in data["hidden"], f"{herb_id}: отсутствует hidden.effect"


def test_herb_categories():
    """Проверка категорий трав."""
    trash_ids = [12001, 12002, 12003]
    medicinal_ids = [12004, 12005, 12006]
    poison_ids = [12007, 12008, 12009]
    arcane_ids = [12010, 12011, 12012]

    for hid in trash_ids:
        data = json.loads((DATA_DIR / "herbs" / f"{hid}.json").read_text(**UTF8))
        assert data["category"] == "trash"
    for hid in medicinal_ids:
        data = json.loads((DATA_DIR / "herbs" / f"{hid}.json").read_text(**UTF8))
        assert data["category"] == "medicinal"
    for hid in poison_ids:
        data = json.loads((DATA_DIR / "herbs" / f"{hid}.json").read_text(**UTF8))
        assert data["category"] == "poison"
    for hid in arcane_ids:
        data = json.loads((DATA_DIR / "herbs" / f"{hid}.json").read_text(**UTF8))
        assert data["category"] == "arcane"


def test_golden_root_wits_dc():
    """Золотой корень имеет hidden.wits_dc в hidden."""
    data = json.loads((DATA_DIR / "herbs" / "12006.json").read_text(**UTF8))
    assert "wits_dc" in data["hidden"], "Золотой корень должен иметь hidden.wits_dc"
    assert isinstance(data["hidden"]["wits_dc"], int)


def test_moon_rosary_phase():
    """Лунная росянка доступна только при фазе night."""
    data = json.loads((DATA_DIR / "herbs" / "12010.json").read_text(**UTF8))
    assert data["name"] == "Лунная росянка"
    # У травы есть скрытое описание, указывающее на ночной сбор
    assert "night" in data["hidden"]["effect"].lower()


def test_forbidden_herb_hint():
    """Слёзы Могрита имеют скрытый hint о риске у Инквизиции."""
    data = json.loads((DATA_DIR / "herbs" / "12012.json").read_text(**UTF8))
    assert "hint" in data["hidden"], "Слёзы Могрита должны иметь hidden.hint"
    hint = data["hidden"]["hint"].lower()
    assert "инквизици" in hint or "смертн" in hint or "запрет" in hint


# ======================== Расходники ========================

CONSUMABLE_NEW_IDS = list(range(3007, 3020))

CONSUMABLE_EXPECTED = {
    3007: {"name": "Зелье исцеления ужасного качества", "kind": "potion", "price_copper": 700, "toxicity": 150, "hp": 30},
    3008: {"name": "Зелье исцеления среднего качества", "kind": "potion", "price_copper": 1000, "toxicity": 45, "hp": 35},
    3009: {"name": "Зелье исцеления высокого качества", "kind": "potion", "price_copper": 5000, "toxicity": 10, "hp": 65},
    3010: {"name": "Зелье здоровья высшего качества", "kind": "potion", "price_copper": 15000, "toxicity": 0, "hp": 100},
    3011: {"name": "Малый камень маны (синий)", "kind": "potion", "price_copper": 50, "mp": 15},
    3012: {"name": "Средний камень маны (жёлтый)", "kind": "potion", "price_copper": 100, "mp": 35},
    3013: {"name": "Большой камень маны (зелёный)", "kind": "potion", "price_copper": 500, "mp": 75},
    3014: {"name": "Малый аккумулятор маны (красный)", "kind": "mana_accumulator", "price_copper": 500, "mp": 15},
    3015: {"name": "Средний аккумулятор маны (белый)", "kind": "mana_accumulator", "price_copper": 1000, "mp": 35},
    3016: {"name": "Большой аккумулятор маны (фиолетовый)", "kind": "mana_accumulator", "price_copper": 5000, "mp": 75},
    3017: {"name": "Настой Золотого корня", "kind": "potion", "price_copper": 250, "mp": 35},
    3018: {"name": "Парализующая смазка для клинка", "kind": "potion", "price_copper": 80, "mp": 15},
    3019: {"name": "Огненная смола", "kind": "potion", "price_copper": 300, "hp": 10},
}


def test_all_consumables_exist():
    """Все 13 новых расходников существуют и загружаются."""
    for cid in CONSUMABLE_NEW_IDS:
        path = DATA_DIR / "consumables" / f"{cid}.json"
        assert path.exists(), f"Расходник {cid} не найден в {path}"
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["id"] == cid


def test_consumable_fields():
    """Проверка полей и значений каждого расходника."""
    for cid, expected in CONSUMABLE_EXPECTED.items():
        path = DATA_DIR / "consumables" / f"{cid}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["name"] == expected["name"], f"{cid}: имя не совпадает"
        assert data["kind"] == expected["kind"], f"{cid}: kind не совпадает"
        assert data["price_copper"] == expected["price_copper"], f"{cid}: цена не совпадает"
        assert "visible" in data
        assert "effects" in data
        # Проверка эффектов
        if "hp" in expected:
            assert data["effects"].get("hp") == expected["hp"], f"{cid}: hp эффект не совпадает"
        if "mp" in expected:
            assert data["effects"].get("mp") == expected["mp"], f"{cid}: mp эффект не совпадает"
        # Проверка токсичности
        if "toxicity" in expected:
            assert data.get("toxicity") == expected["toxicity"], f"{cid}: toxicity не совпадает"


def test_toxicity_hierarchy():
    """Иерархия токсичности зелий: ужасное > среднее > высокое > высшее."""
    tox = {}
    for cid in [3007, 3008, 3009, 3010]:
        data = json.loads((DATA_DIR / "consumables" / f"{cid}.json").read_text(**UTF8))
        tox[cid] = data.get("toxicity", 0)
    assert tox[3007] == 150, "Ужасное: toxicity должно быть 150"
    assert tox[3008] == 45, "Среднее: toxicity должно быть 45"
    assert tox[3009] == 10, "Высокое: toxicity должно быть 10"
    assert tox[3010] == 0, "Высшее: toxicity должно быть 0"
    assert tox[3007] > tox[3008] > tox[3009] > tox[3010]


def test_mana_accumulators():
    """Аккумуляторы имеют kind='mana_accumulator' и в 10 раз дороже камней."""
    # Камни
    stone_prices = {
        3011: 50,
        3012: 100,
        3013: 500,
    }
    # Аккумуляторы
    acc_prices = {
        3014: 500,
        3015: 1000,
        3016: 5000,
    }
    for cid, price in stone_prices.items():
        data = json.loads((DATA_DIR / "consumables" / f"{cid}.json").read_text(**UTF8))
        assert data["kind"] == "potion"
        assert data["price_copper"] == price
    for cid, price in acc_prices.items():
        data = json.loads((DATA_DIR / "consumables" / f"{cid}.json").read_text(**UTF8))
        assert data["kind"] == "mana_accumulator"
        assert data["price_copper"] == price


def test_empty_bottle_untouched():
    """Пустая склянка (3001) не изменена."""
    data = json.loads((DATA_DIR / "consumables" / "3001.json").read_text(**UTF8))
    assert data["id"] == 3001
    assert data["name"] == "Пустая склянка"
    assert data["kind"] == "bottle"
    assert data["price_copper"] == 2


# ======================== Рецепты ========================

RECIPE_IDS = [8001, 8002, 8003, 8004, 8005]

RECIPE_EXPECTED = {
    8001: {"name": "Целебная мазь Кайлы", "inputs": {"12004": 2, "4003": 1}, "output_id": 3003, "station": "hearth"},
    8002: {"name": "Отвар Серебряного мха", "inputs": {"12005": 2, "3001": 1}, "output_id": 3004, "station": "hearth"},
    8003: {"name": "Настой Золотого корня", "inputs": {"12006": 1, "12002": 1, "3001": 1}, "output_id": 3017, "station": "hearth"},
    8004: {"name": "Парализующая смазка для клинка", "inputs": {"12007": 2, "12003": 1, "3001": 1}, "output_id": 3018, "station": "hearth"},
    8005: {"name": "Огненная смола", "inputs": {"12009": 2, "3001": 1}, "output_id": 3019, "station": "hearth"},
}


def test_all_recipes_exist():
    """Все 5 рецептов существуют и загружаются."""
    for rid in RECIPE_IDS:
        path = DATA_DIR / "recipes" / f"{rid}.json"
        assert path.exists(), f"Рецепт {rid} не найден в {path}"
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["id"] == rid


def test_recipe_fields():
    """Проверка полей и значений каждого рецепта."""
    for rid, expected in RECIPE_EXPECTED.items():
        path = DATA_DIR / "recipes" / f"{rid}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["name"] == expected["name"], f"{rid}: имя не совпадает"
        assert data["station"] == expected["station"], f"{rid}: station не совпадает"
        assert data["output_id"] == expected["output_id"], f"{rid}: output_id не совпадает"
        # Проверка ингредиентов (ключи в inputs — строки)
        for key, val in expected["inputs"].items():
            assert str(key) in data["inputs"], f"{rid}: отсутствует ингредиент {key}"
            assert data["inputs"][str(key)] == val, f"{rid}: количество ингредиента {key} не совпадает"


def test_recipe_crafting_8001():
    """Рецепт 8001 крафтится с правильными ингредиентами."""
    recipe = RECIPE_EXPECTED[8001]
    inv = {"12004": 2, "4003": 1}
    res = crafting.can_craft(recipe, inv, "hearth")
    assert res["ok"] is True


def test_recipe_crafting_8002():
    """Рецепт 8002 крафтится с правильными ингредиентами."""
    recipe = RECIPE_EXPECTED[8002]
    inv = {"12005": 2, "3001": 1}
    res = crafting.can_craft(recipe, inv, "hearth")
    assert res["ok"] is True


def test_recipe_crafting_8003():
    """Рецепт 8003 крафтится с правильными ингредиентами."""
    recipe = RECIPE_EXPECTED[8003]
    inv = {"12006": 1, "12002": 1, "3001": 1}
    res = crafting.can_craft(recipe, inv, "hearth")
    assert res["ok"] is True


def test_recipe_crafting_8004():
    """Рецепт 8004 крафтится с правильными ингредиентами."""
    recipe = RECIPE_EXPECTED[8004]
    inv = {"12007": 2, "12003": 1, "3001": 1}
    res = crafting.can_craft(recipe, inv, "hearth")
    assert res["ok"] is True


def test_recipe_crafting_8005():
    """Рецепт 8005 крафтится с правильными ингредиентами."""
    recipe = RECIPE_EXPECTED[8005]
    inv = {"12009": 2, "3001": 1}
    res = crafting.can_craft(recipe, inv, "hearth")
    assert res["ok"] is True


# ======================== Расселение трав ========================

LOCATION_HERBS = {
    7001: {12005},  # Пещера — Серебряный мох
    7002: {12004},  # Лесная поляна — Кровохлёбка
    7003: {12001, 12003},  # Холм — Пырей, Лопух
    7105: {12005},  # Восточный тракт — Серебряный мох
    7106: {12008, 12005},  # Опушка дубравы — Болиголов, Серебряный мох
    7201: {12011},  # Глубокий овраг — Пепельник
    7301: {12010, 12012},  # Пограничный разлом — Лунная росянка, Слёзы Могрита
}


def test_herb_distribution():
    """Травы расселены по правильным локациям."""
    for loc_id, expected_herbs in LOCATION_HERBS.items():
        path = DATA_DIR / "locations" / f"{loc_id}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        found_herbs = {h["id"] for h in (data.get("hidden") or {}).get("herbs", [])}
        assert expected_herbs.issubset(found_herbs), (
            f"Локация {loc_id}: ожидаемые травы {expected_herbs} не найдены. "
            f"Есть: {found_herbs}"
        )


def test_moon_rosary_night_phase_in_location():
    """Лунная росянка в Пограничном разломе имеет шанс сбора."""
    path = DATA_DIR / "locations" / "7301.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    herbs = (data.get("hidden") or {}).get("herbs", [])
    moon_rosary = next((h for h in herbs if h["id"] == 12010), None)
    assert moon_rosary is not None, "Лунная росянка должна быть в Пограничном разломе"
    assert "chance" in moon_rosary
    assert moon_rosary["chance"] > 0


# ======================== NPC торговля ========================


def test_npc_trades_updated():
    """NPC имеют новые товары в торговле."""
    # Приказчик
    data = json.loads((DATA_DIR / "npcs" / "6001.json").read_text(**UTF8))
    stock = set(data.get("trade", {}).get("stock", []))
    assert 3008 in stock, "Приказчик должен продавать зелье среднего качества"
    assert 3011 in stock, "Приказчик должен продавать малый камень маны"

    # Трактирщик
    data = json.loads((DATA_DIR / "npcs" / "6002.json").read_text(**UTF8))
    stock = set(data.get("trade", {}).get("stock", []))
    assert 3008 in stock, "Трактирщик должен продавать зелье среднего качества"
    assert 3010 in stock, "Трактирщик должен продавать зелье высшего качества"

    # Маг
    data = json.loads((DATA_DIR / "npcs" / "6007.json").read_text(**UTF8))
    stock = set(data.get("trade", {}).get("stock", []))
    assert 3014 in stock, "Маг должен продавать малый аккумулятор маны"
    assert 12010 in stock, "Маг должен продавать Лунную росянку"

    # Некромант
    data = json.loads((DATA_DIR / "npcs" / "6009.json").read_text(**UTF8))
    stock = set(data.get("trade", {}).get("stock", []))
    assert 12007 in stock, "Некромант должен продавать Вороний глаз"
    assert 12012 in stock, "Некромант должен продавать Слёзы Могрита"


# ======================== Валидатор ========================


def test_validator_all_data():
    """Все данные проходят валидатор core.validator."""
    total, errors = validate_all(DATA_DIR)
    assert not errors, f"Валидатор нашёл {len(errors)} ошибок:\n" + "\n".join(errors)


def test_validator_herb_ids_in_range():
    """Все ID трав в диапазоне 12000–12999."""
    for hid in HERB_IDS:
        path = DATA_DIR / "herbs" / f"{hid}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        assert 12000 <= data["id"] <= 12999, f"{hid} вне диапазона"


def test_validator_consumable_ids_in_range():
    """Все ID расходников в диапазоне 3000–3999."""
    for cid in CONSUMABLE_NEW_IDS:
        path = DATA_DIR / "consumables" / f"{cid}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        assert 3000 <= data["id"] <= 3999, f"{cid} вне диапазона"


def test_validator_recipe_ids_in_range():
    """Все ID рецептов в диапазоне 8000–8999."""
    for rid in RECIPE_IDS:
        path = DATA_DIR / "recipes" / f"{rid}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        assert 8000 <= data["id"] <= 8999, f"{rid} вне диапазона"


def test_no_duplicate_ids():
    """Нет дубликатов ID среди трав, расходников и рецептов."""
    all_ids = set()
    for folder in ["herbs", "consumables", "recipes"]:
        for path in (DATA_DIR / folder).glob("*.json"):
            data = json.loads(path.read_text(encoding="utf-8"))
            assert data["id"] not in all_ids, f"Дубликат ID {data['id']}: {path.name}"
            all_ids.add(data["id"])


def test_new_game_untouched():
    """new_game.json не изменён: empty_bottle_id=3001, стартовый инвентарь."""
    data = json.loads((DATA_DIR / "new_game.json").read_text(**UTF8))
    rules = data.get("rules", {})
    assert rules.get("empty_bottle_id") == 3001
    inv = data.get("player", {}).get("inventory", {})
    assert inv.get("3001") == 3, "Стартовый инвентарь должен содержать 3 пустые склянки"
