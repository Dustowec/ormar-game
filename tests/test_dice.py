"""Тесты для кубиков."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from systems import dice

def test_roll_range():
    for _ in range(100):
        res = dice.roll("2d6")
        assert 2 <= res <= 12, f"Выпало {res}, что вне диапазона 2..12"
