"""Цены, наценки и комиссии. Все коэффициенты приходят из JSON (npc["trade"])."""


def _ceil_copper(value: float) -> int:
    whole = int(value)
    return whole + 1 if value > whole else whole


def buy_price(base_copper: int, npc: dict, player: dict) -> int:
    """Цена покупки: базовая цена предмета x наценка торговца (округление вверх)."""
    trade = npc.get("trade", {})
    return _ceil_copper(base_copper * float(trade.get("buy_mult", 1.0)))


def sell_price(base_copper: int, npc: dict, player: dict) -> int:
    """Цена продажи (скупки): базовая цена x коэффициент скупки, но не ниже минимума."""
    trade = npc.get("trade", {})
    price = int(base_copper * float(trade.get("sell_mult", 0.5)))
    if base_copper > 0:
        price = max(price, int(trade.get("sell_min", 0)))
    return price


def apply_guild_fee(copper: int, fee: float) -> int:
    """Комиссия Гильдии с суммы (например, 20% с контракта)."""
    return int(copper * fee)


def calculate_bank_deposit(amount_copper: int, fee_rate: float, min_fee_copper: int) -> dict:
    """Комиссия банка за депозит: max(min_fee_copper, ceil(amount * fee_rate)).

    Округление вверх в пользу банка (диздок).
    Если сумма меньше комиссии — депозит невозможен.
    """
    fee = max(min_fee_copper, _ceil_copper(amount_copper * fee_rate))
    if amount_copper <= fee:
        return {
            "ok": False,
            "reason": "сумма меньше минимальной комиссии банка",
            "net_copper": 0,
            "fee_copper": 0,
        }
    return {
        "ok": True,
        "reason": "",
        "net_copper": amount_copper - fee,
        "fee_copper": fee,
    }
