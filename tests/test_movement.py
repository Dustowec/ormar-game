"""Тесты для перемещения."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from systems import movement

def test_can_move():
    wm = {"edges": [{"from": 1, "to": 2, "km": 30.0}]}
    res = movement.can_move(wm, 1, 2)
    assert res["ok"] is True
    assert res["days"] == 1.0

def test_cannot_move():
    wm = {"edges": []}
    res = movement.can_move(wm, 1, 2)
    assert res["ok"] is False
