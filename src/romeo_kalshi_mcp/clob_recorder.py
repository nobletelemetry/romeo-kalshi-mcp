"""Standalone 1-Second Kalshi CLOB Tick Recorder (romeo-clob-record)."""

from __future__ import annotations
import argparse, asyncio, csv, signal, sys, time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

CSV_FIELDS = ("ts_utc", "ticker", "yes_bid", "yes_ask", "no_bid", "no_ask", "spread_c", "bid_depth", "ask_depth", "imbalance_ratio")


def snapshot_to_csv_row(snapshot: dict[str, Any], ts_utc: str | None = None) -> dict[str, Any]:
    stamp = ts_utc or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    return {
        "ts_utc": stamp,
        "ticker": snapshot.get("ticker", ""),
        "yes_bid": "" if snapshot.get("yes_bid_c") is None else snapshot["yes_bid_c"],
        "yes_ask": "" if snapshot.get("yes_ask_c") is None else snapshot["yes_ask_c"],
        "no_bid": "" if snapshot.get("no_bid_c") is None else snapshot["no_bid_c"],
        "no_ask": "" if snapshot.get("no_ask_c") is None else snapshot["no_ask_c"],
        "spread_c": "" if snapshot.get("spread_c") is None else snapshot["spread_c"],
        "bid_depth": snapshot.get("bid_depth", 0),
        "ask_depth": snapshot.get("ask_depth", 0),
        "imbalance_ratio": snapshot.get("imbalance_ratio", 0.0),
    }


async def record_loop(tickers: Sequence[str], out_path: Path, interval_secs: float = 1.0, depth: int = 5, env: str | None = None) -> int:
    import httpx
    from .auth import get_base_url
    from .client import DEFAULT_TIMEOUT, USER_AGENT, KalshiReadOnlyClient

    clean = [t.strip().upper() for t in tickers if t.strip()]
    stop = asyncio.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            asyncio.get_running_loop().add_signal_handler(sig, stop.set)
        except NotImplementedError:
            pass

    exists = out_path.exists() and out_path.stat().st_size > 0
    rows = 0
    next_tick = time.monotonic()
    async with httpx.AsyncClient(base_url=get_base_url(env), timeout=DEFAULT_TIMEOUT, headers={"User-Agent": USER_AGENT}) as hc:
        client = KalshiReadOnlyClient(env=env, http_client=hc)
        with out_path.open("a", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
            if not exists:
                writer.writeheader()
                fh.flush()
            while not stop.is_set():
                ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
                results = await asyncio.gather(*(client.get_market_orderbook(t, depth=depth) for t in clean), return_exceptions=True)
                for t, res in zip(clean, results):
                    if isinstance(res, Exception):
                        print(f"[warn] {ts} {t}: {res}", file=sys.stderr)
                        continue
                    writer.writerow(snapshot_to_csv_row(res, ts_utc=ts))
                    rows += 1
                fh.flush()
                next_tick += interval_secs
                wait = next_tick - time.monotonic()
                if wait > 0:
                    try:
                        await asyncio.wait_for(stop.wait(), timeout=wait)
                    except asyncio.TimeoutError:
                        pass
                else:
                    next_tick = time.monotonic()
    return rows


def main(argv: Sequence[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="romeo-clob-record", description="Record 1-second Kalshi L2 orderbook snapshots to CSV.")
    p.add_argument("--tickers", nargs="+", required=True)
    p.add_argument("--out", default=None)
    p.add_argument("--interval", type=float, default=1.0)
    p.add_argument("--depth", type=int, default=5)
    p.add_argument("--env", choices=["prod", "demo"], default=None)
    args = p.parse_args(argv)
    out = Path(args.out or f"clob_ticks_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%SZ')}.csv")
    asyncio.run(record_loop(args.tickers, out, max(0.2, args.interval), args.depth, args.env))
