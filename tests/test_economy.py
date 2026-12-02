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
