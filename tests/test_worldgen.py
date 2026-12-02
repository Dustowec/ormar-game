"""Тесты для генерации мира."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from systems import worldgen

def test_deterministic():
    locs = [
        {"id": 1, "name": "A", "connections": [2]},
        {"id": 2, "name": "B", "connections": [1]},
    ]
    w1 = worldgen.generate_world(locs, seed=42)
    w2 = worldgen.generate_world(locs, seed=42)
    assert w1 == w2, "Генерация должна быть детерминирована по seed"

def test_edges_created():
    locs = [
        {"id": 1, "name": "A", "connections": [2]},
        {"id": 2, "name": "B", "connections": [1]},
    ]
    w = worldgen.generate_world(locs, seed=42)
    assert len(w["edges"]) == 1, "Должно быть одно ребро"
    assert w["edges"][0]["from"] in [1, 2]
    assert w["edges"][0]["to"] in [1, 2]
