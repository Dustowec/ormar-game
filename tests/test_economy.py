"""Тесты экономики: цены покупки/продажи и комиссия Гильдии."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from systems import economy

NPC = {"trade": {"buy_mult": 1.2, "sell_mult": 0.5, "fee": 0.2, "sell_min": 1}}
PLAYER = {}


def test_buy_price_rounds_up():
    assert economy.buy_price(10, NPC, PLAYER) == 12   # 10 * 1.2 = 12.0
    assert economy.buy_price(7, NPC, PLAYER) == 9     # 8.4 -> вверх


def test_sell_price_floors():
    assert economy.sell_price(10, NPC, PLAYER) == 5   # 10 * 0.5


def test_sell_price_respects_minimum():
    assert economy.sell_price(1, NPC, PLAYER) == 1     # 0.5, но минимум скупки 1
    assert economy.sell_price(0, NPC, PLAYER) == 0


def test_guild_fee():
    assert economy.apply_guild_fee(15, 0.2) == 3
    assert economy.apply_guild_fee(100, 0.2) == 20
    assert economy.apply_guild_fee(50, 0.0) == 0


# ---------- Банк Тарумна ----------


def test_bank_deposit_normal():
    """Обыдный депозит: 5% комиссия, округление вверх."""
    # 1000 * 0.05 = 50 -> ровно минимум
    res = economy.calculate_bank_deposit(1000, 0.05, 50)
    assert res["ok"] is True
    assert res["fee_copper"] == 50
    assert res["net_copper"] == 950


def test_bank_deposit_rounds_up():
    """Округление комиссии вверх в пользу банка."""
    # 1001 * 0.05 = 50.05 -> ceil = 51
    res = economy.calculate_bank_deposit(1001, 0.05, 50)
    assert res["ok"] is True
    assert res["fee_copper"] == 51
    assert res["net_copper"] == 950


def test_bank_deposit_min_fee():
    """Минимальная комиссия 50 медных."""
    # 500 * 0.05 = 25, но минимум 50
    res = economy.calculate_bank_deposit(500, 0.05, 50)
    assert res["ok"] is True
    assert res["fee_copper"] == 50
    assert res["net_copper"] == 450


def test_bank_deposit_below_min():
    """Сумма меньше комиссии — депозит невозможен."""
    # 50 * 0.05 = 2.5 -> ceil = 3, минимум 50, 50 <= 50 -> fail
    res = economy.calculate_bank_deposit(50, 0.05, 50)
    assert res["ok"] is False
    assert res["reason"] == "сумма меньше минимальной комиссии банка"
    assert res["net_copper"] == 0
    assert res["fee_copper"] == 0


def test_bank_deposit_zero():
    """Депозит 0 медных."""
    res = economy.calculate_bank_deposit(0, 0.05, 50)
    assert res["ok"] is False
