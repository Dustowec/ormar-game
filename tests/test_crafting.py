"""Тесты крафта: станция, компоненты, чистота функций."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from systems import crafting

RECIPE = {"id": 8001, "name": "Целебная мазь Кайлы",
          "inputs": {"12001": 2, "4003": 1},
          "output_id": 3003, "station": "hearth"}


def test_can_craft_ok():
    inv = {"12001": 2, "4003": 1}
    assert crafting.can_craft(RECIPE, inv, "hearth")["ok"] is True


def test_wrong_station():
    assert crafting.can_craft(RECIPE, {"12001": 2, "4003": 1}, "kitchen")["ok"] is False


def test_missing_ingredients():
    assert crafting.can_craft(RECIPE, {"12001": 1, "4003": 1}, "hearth")["ok"] is False
    assert crafting.can_craft(RECIPE, {"12001": 5}, "hearth")["ok"] is False
    assert crafting.can_craft(RECIPE, {}, "hearth")["ok"] is False


def test_craft_returns_consumed_and_produced():
    inv = {"12001": 5, "4003": 2}
    res = crafting.craft(RECIPE, inv, "hearth")
    assert res["ok"] is True
    assert res["consumed"] == {"12001": 2, "4003": 1}
    assert res["produced"] == {"3003": 1}


def test_craft_does_not_mutate_inventory():
    inv = {"12001": 5, "4003": 2}
    crafting.craft(RECIPE, inv, "hearth")
    assert inv == {"12001": 5, "4003": 2}


def test_craft_fails_cleanly():
    res = crafting.craft(RECIPE, {}, "hearth")
    assert res["ok"] is False
    assert res["consumed"] == {} and res["produced"] == {}
    assert res["log"]
