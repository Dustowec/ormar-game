"""Тесты кубиков и вероятностей."""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from systems import dice


def test_roll_formats():
    rng = random.Random(1)
    for _ in range(50):
        assert 1 <= dice.roll("d6", rng) <= 6
        assert 2 <= dice.roll("2d6", rng) <= 12
        assert 1 <= dice.roll("1d20", rng) <= 20
    assert dice.roll("3d1", random.Random(0)) == 3


def test_roll_bad_format():
    for bad in ("абракадабра", "2d", "d0", "0d6"):
        try:
            dice.roll(bad, random.Random(0))
            assert False, f"ожидался ValueError для {bad!r}"
        except ValueError:
            pass


def test_check_bounds():
    rng = random.Random(2)
    assert dice.check(0.0, rng) is False
    assert dice.check(1.0, rng) is True
    for _ in range(20):
        assert isinstance(dice.check(0.5, rng), bool)
    try:
        dice.check(1.5, rng)
        assert False
    except ValueError:
        pass


def test_check_stat():
    rng = random.Random(3)
    assert dice.check_stat(100, 5, rng) is True    # d20 + 100 >= 5 всегда
    assert dice.check_stat(0, 1000, rng) is False  # d20 + 0 < 1000 всегда
