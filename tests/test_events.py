"""Тесты случайных событий."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from systems import events


def test_guaranteed_ambush():
    loc = {"id": 7201, "encounters": [{"enemy_id": 5001, "chance": 1.0}]}
    for seed in range(10):
        assert events.roll_event(loc, {}, {}, seed) == {"type": "ambush", "enemy_id": 5001}


def test_no_encounters_returns_none():
    assert events.roll_event({"id": 7001}, {}, {}, 1) is None


def test_zero_chance_returns_none():
    loc = {"encounters": [{"enemy_id": 5001, "chance": 0.0}]}
    for seed in range(10):
        assert events.roll_event(loc, {}, {}, seed) is None


def test_first_successful_roll_wins():
    loc = {"encounters": [
        {"enemy_id": 5001, "chance": 1.0},
        {"enemy_id": 5002, "chance": 1.0},
    ]}
    assert events.roll_event(loc, {}, {}, 7)["enemy_id"] == 5001
