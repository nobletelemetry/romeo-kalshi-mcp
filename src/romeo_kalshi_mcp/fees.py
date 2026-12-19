"""Exact Decimal Kalshi Parabolic Fee & Microstructure Math."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal, ROUND_CEILING
from typing import Any

TAKER_RATE = Decimal("0.07")
MAKER_RATE = Decimal("0.0175")
ONE, HUNDRED, CENT = Decimal("1"), Decimal("100"), Decimal("0.01")


@dataclass(frozen=True)
class KalshiFeeBreakdown:
    price_cents: int
    contracts: int
    fee_schedule: str
    gross_cost_dollars: float
    entry_fee_dollars: float
    entry_fee_cents_per_contract: float
    total_capital_at_risk_dollars: float
    max_gross_profit_dollars: float
    max_net_profit_dollars: float
    net_roi_pct: float
    breakeven_win_rate_pct: float
    round_trip_fee_dollars: float
    stress_2x_fee_1c_slip_breakeven_pct: float
    estimated_prob_pct: float | None
    edge_cents_after_fee: float | None
    expected_value_dollars: float | None
    full_kelly_fraction: float | None
    quarter_kelly_fraction: float | None
    microstructure_note: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def calculate_kalshi_fees(
    price_cents: int,
    contracts: int,
    is_maker: bool = False,
    estimated_prob_pct: float | None = None,
) -> KalshiFeeBreakdown:
    if not isinstance(price_cents, int) or isinstance(price_cents, bool) or not (1 <= price_cents <= 99):
        raise ValueError(f"price_cents must be an integer between 1 and 99 (got {price_cents}).")
    if not isinstance(contracts, int) or isinstance(contracts, bool) or contracts < 1:
        raise ValueError(f"contracts must be a positive integer (got {contracts}).")
    if estimated_prob_pct is not None and not (0.0 <= estimated_prob_pct <= 100.0):
        raise ValueError(f"estimated_prob_pct must be between 0 and 100 (got {estimated_prob_pct}).")

    c = Decimal(contracts)
    p = Decimal(price_cents) / HUNDRED
    rate = MAKER_RATE if is_maker else TAKER_RATE

    entry_fee = (rate * c * p * (ONE - p)).quantize(CENT, rounding=ROUND_CEILING)
    gross_cost = (c * p).quantize(CENT)
    total_at_risk = (gross_cost + entry_fee).quantize(CENT)
    payout = (c * ONE).quantize(CENT)
    max_gross = (payout - gross_cost).quantize(CENT)
    max_net = (payout - total_at_risk).quantize(CENT)

    breakeven_pct = float((total_at_risk / payout) * HUNDRED)
    stressed_p = Decimal(min(99, price_cents + 1)) / HUNDRED
    stress_be = min(100.0, float(((c * stressed_p + entry_fee * Decimal("2")) / payout) * HUNDRED))

    edge_c = ev_dollars = full_kelly = quarter_kelly = None
    if estimated_prob_pct is not None:
        prob = Decimal(str(estimated_prob_pct)) / HUNDRED
        ev_dollars = round(float(prob * payout - total_at_risk), 4)
        edge_c = round(float(estimated_prob_pct) - breakeven_pct, 2)
        if max_net > 0 and total_at_risk > 0:
            b = max_net / total_at_risk
            k = max(Decimal("0"), min(ONE, (prob * b - (ONE - prob)) / b))
            full_kelly = round(float(k), 4)
            quarter_kelly = round(float(k / Decimal("4")), 4)
        else:
            full_kelly = quarter_kelly = 0.0

    if price_cents >= 86:
        note = "Payoff compression band (86c-99c): raw cent fees look small, but upside is capped while thin-bid pullbacks create sharp tail drag."
    elif price_cents <= 14:
        note = "Far-tail band (1c-14c): high payoff multiple, but spread and fee drag require substantial mispricing."
    else:
        note = "Core convexity band: check book depth and post-fill markouts before sizing."

    return KalshiFeeBreakdown(
        price_cents=price_cents,
        contracts=contracts,
        fee_schedule="maker" if is_maker else "taker",
        gross_cost_dollars=float(gross_cost),
        entry_fee_dollars=float(entry_fee),
        entry_fee_cents_per_contract=round(float((entry_fee * HUNDRED) / c), 3),
        total_capital_at_risk_dollars=float(total_at_risk),
        max_gross_profit_dollars=float(max_gross),
        max_net_profit_dollars=float(max_net),
        net_roi_pct=round(float((max_net / total_at_risk) * HUNDRED), 2) if total_at_risk > 0 else 0.0,
        breakeven_win_rate_pct=round(breakeven_pct, 2),
        round_trip_fee_dollars=float((entry_fee * Decimal("2")).quantize(CENT)),
        stress_2x_fee_1c_slip_breakeven_pct=round(stress_be, 2),
        estimated_prob_pct=estimated_prob_pct,
        edge_cents_after_fee=edge_c,
        expected_value_dollars=ev_dollars,
        full_kelly_fraction=full_kelly,
        quarter_kelly_fraction=quarter_kelly,
        microstructure_note=note,
    )
