"""Kalshi L2 Orderbook Normalizer."""

from __future__ import annotations
from typing import Any


def _parse_levels(raw_levels: Any, is_dollars: bool = False) -> list[tuple[int, int]]:
    if not raw_levels or not isinstance(raw_levels, list):
        return []
    parsed: list[tuple[int, int]] = []
    for entry in raw_levels:
        if not isinstance(entry, (list, tuple)) or len(entry) < 2:
            continue
        try:
            price_f, qty_i = float(entry[0]), int(round(float(entry[1])))
        except (TypeError, ValueError):
            continue
        price_c = int(round(price_f * 100)) if is_dollars else int(round(price_f))
        if 1 <= price_c <= 99 and qty_i > 0:
            parsed.append((price_c, qty_i))
    parsed.sort(key=lambda item: item[0], reverse=True)
    return parsed


def normalize_orderbook(ticker: str, payload: dict[str, Any], depth: int = 5) -> dict[str, Any]:
    depth = max(1, min(int(depth), 50))
    ob = payload.get("orderbook") if isinstance(payload, dict) else None
    ob_fp = payload.get("orderbook_fp") if isinstance(payload, dict) else None

    yes_bids: list[tuple[int, int]] = []
    no_bids: list[tuple[int, int]] = []
    if isinstance(ob, dict) and (ob.get("yes") or ob.get("no")):
        yes_bids = _parse_levels(ob.get("yes"), False)
        no_bids = _parse_levels(ob.get("no"), False)
    elif isinstance(ob_fp, dict) and (ob_fp.get("yes_dollars") or ob_fp.get("no_dollars")):
        yes_bids = _parse_levels(ob_fp.get("yes_dollars"), True)
        no_bids = _parse_levels(ob_fp.get("no_dollars"), True)

    yes_bid = yes_bids[0][0] if yes_bids else None
    no_bid = no_bids[0][0] if no_bids else None
    yes_ask = (100 - no_bid) if no_bid is not None else None
    no_ask = (100 - yes_bid) if yes_bid is not None else None
    spread_c = (yes_ask - yes_bid) if (yes_ask is not None and yes_bid is not None) else None
    mid_c = round((yes_ask + yes_bid) / 2.0, 2) if spread_c is not None else None

    top_yes, top_no = yes_bids[:depth], no_bids[:depth]
    bid_d, ask_d = sum(q for _, q in top_yes), sum(q for _, q in top_no)
    imb = round((bid_d - ask_d) / (bid_d + ask_d), 4) if (bid_d + ask_d) > 0 else 0.0

    return {
        "ticker": ticker.upper(),
        "yes_bid_c": yes_bid,
        "yes_ask_c": yes_ask,
        "no_bid_c": no_bid,
        "no_ask_c": no_ask,
        "spread_c": spread_c,
        "mid_c": mid_c,
        "bid_depth": bid_d,
        "ask_depth": ask_d,
        "imbalance_ratio": imb,
        "top_yes_bids": [{"price_c": p, "contracts": q} for p, q in top_yes],
        "top_no_bids": [{"price_c": p, "contracts": q} for p, q in top_no],
    }
