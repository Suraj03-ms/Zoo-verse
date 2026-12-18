"""Authoritative Zoo-Verse ticket and ride prices in Indian rupees."""

from decimal import Decimal, ROUND_HALF_UP

MONEY = Decimal("0.01")
COMBO_DISCOUNT_RATE = Decimal("0.15")

ENTRY_PRICES = {
    "domestic_adult": Decimal("60.00"),
    "domestic_child": Decimal("40.00"),
    "foreign_visitor": Decimal("180.00"),
}

RIDE_PRICES = {
    "BUGGY": {"domestic": Decimal("120.00"), "foreign": Decimal("360.00")},
    "ELEPHANT": {"domestic": Decimal("80.00"), "foreign": Decimal("240.00")},
    "CAMEL": {"domestic": Decimal("80.00"), "foreign": Decimal("240.00")},
}

RIDE_SLOT_BASE_PRICES = {
    ride_type: rates["domestic"] for ride_type, rates in RIDE_PRICES.items()
}


def round_money(amount: Decimal) -> Decimal:
    return amount.quantize(MONEY, rounding=ROUND_HALF_UP)


def entry_total(adults: int, children: int, foreign_visitors: int) -> Decimal:
    return round_money(
        adults * ENTRY_PRICES["domestic_adult"]
        + children * ENTRY_PRICES["domestic_child"]
        + foreign_visitors * ENTRY_PRICES["foreign_visitor"]
    )


def ride_total(ride_type: str, domestic_visitors: int, foreign_visitors: int) -> Decimal:
    rates = RIDE_PRICES[ride_type]
    return round_money(domestic_visitors * rates["domestic"] + foreign_visitors * rates["foreign"])

