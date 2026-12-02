"""Тесты системы лояльности соратников."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from systems import loyalty


def test_loyalty_increase():
    """Повышение лояльности."""
    loyalty_dict = {"Гарт": 20, "Кайла": 10}
    result = loyalty.update_loyalty(loyalty_dict, "Кайла", 10, -50)
    assert result["loyalty"]["Кайла"] == 20
    assert result["loyalty"]["Гарт"] == 20  # не изменился
    assert result["left"] is False
    assert result["companion"] == "Кайла"


def test_loyalty_decrease():
    """Понижение лояльности."""
    loyalty_dict = {"Гарт": 20, "Кайла": 10}
    result = loyalty.update_loyalty(loyalty_dict, "Гарт", -5, -50)
    assert result["loyalty"]["Гарт"] == 15
    assert result["left"] is False


def test_loyalty_bounds_positive():
    """Ограничение сверху: 100."""
    loyalty_dict = {"Гарт": 95}
    result = loyalty.update_loyalty(loyalty_dict, "Гарт", 10, -50)
    assert result["loyalty"]["Гарт"] == 100


def test_loyalty_bounds_negative():
    """Ограничение снизу: -100."""
    loyalty_dict = {"Гарт": -95}
    result = loyalty.update_loyalty(loyalty_dict, "Гарт", -10, -50)
    assert result["loyalty"]["Гарт"] == -100


def test_loyalty_leave_at_threshold():
    """Соратник уходит при значении <= threshold (-50)."""
    loyalty_dict = {"Гарт": -45}
    result = loyalty.update_loyalty(loyalty_dict, "Гарт", -10, -50)
    assert result["loyalty"]["Гарт"] == -55
    assert result["left"] is True
    assert result["companion"] == "Гарт"


def test_loyalty_leave_at_exact_threshold():
    """Соратник уходит при значении ровно == threshold."""
    loyalty_dict = {"Гарт": -40}
    result = loyalty.update_loyalty(loyalty_dict, "Гарт", -10, -50)
    assert result["loyalty"]["Гарт"] == -50
    assert result["left"] is True


def test_loyalty_stays_above_threshold():
    """Соратник остаётся при значении > threshold."""
    loyalty_dict = {"Гарт": -45}
    result = loyalty.update_loyalty(loyalty_dict, "Гарт", -4, -50)
    assert result["loyalty"]["Гарт"] == -49
    assert result["left"] is False


def test_loyalty_new_companion():
    """Добавление лояльности нового соратника."""
    loyalty_dict = {"Гарт": 20}
    result = loyalty.update_loyalty(loyalty_dict, "Мира", 15, -50)
    assert result["loyalty"]["Мира"] == 15
    assert result["loyalty"]["Гарт"] == 20  # не изменился
    assert result["left"] is False


def test_loyalty_does_not_mutate_input():
    """Функция чистая: не мутирует входной словарь."""
    original = {"Гарт": 20, "Кайла": 10}
    original_copy = dict(original)
    result = loyalty.update_loyalty(original, "Кайла", 5, -50)
    assert original == original_copy  # входной словарь не изменился
