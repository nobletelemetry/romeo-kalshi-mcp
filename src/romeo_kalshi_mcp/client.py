"""Async Read-Only Kalshi HTTP Client (Zero Custody)."""

from __future__ import annotations
from typing import Any
import httpx
from .auth import build_signed_headers, get_base_url, load_env_credentials
from .orderbook import normalize_orderbook

DEFAULT_TIMEOUT = httpx.Timeout(connect=5.0, read=10.0, write=5.0, pool=5.0)
USER_AGENT = "romeo-kalshi-mcp/1.0.0 (+https://romeodesk.com)"


class KalshiAPIError(RuntimeError):
    pass


class KalshiReadOnlyClient:
    def __init__(self, env: str | None = None, http_client: httpx.AsyncClient | None = None) -> None:
        self.base_url = get_base_url(env)
        self._external_client = http_client

    def _build_client(self) -> httpx.AsyncClient:
        try:
            return httpx.AsyncClient(base_url=self.base_url, timeout=DEFAULT_TIMEOUT, http2=True,
                                     headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        except ImportError:
            return httpx.AsyncClient(base_url=self.base_url, timeout=DEFAULT_TIMEOUT,
                                     headers={"User-Agent": USER_AGENT, "Accept": "application/json"})

    async def _get(self, endpoint: str, params: dict[str, Any] | None = None, authenticated: bool = False) -> dict[str, Any]:
        headers: dict[str, str] = {}
        if authenticated:
            key_id, private_key = load_env_credentials()
            headers.update(build_signed_headers(key_id, private_key, "GET", endpoint))
        owns = self._external_client is None
        client = self._external_client or self._build_client()
        try:
            resp = await client.get(endpoint, params=params, headers=headers)
        except httpx.HTTPError as exc:
            raise KalshiAPIError(f"HTTP error on {endpoint}: {exc}") from exc
        finally:
            if owns:
                await client.aclose()
        if resp.status_code >= 400:
            raise KalshiAPIError(f"Kalshi HTTP {resp.status_code} on GET {endpoint}: {resp.text[:300]}")
        return resp.json()

    async def get_market_orderbook(self, ticker: str, depth: int = 5) -> dict[str, Any]:
        t = ticker.strip().upper()
        raw = await self._get(f"/markets/{t}/orderbook", params={"depth": max(1, min(int(depth), 50))})
        return normalize_orderbook(t, raw, depth=depth)

    async def get_portfolio_summary(self) -> dict[str, Any]:
        bal = await self._get("/portfolio/balance", authenticated=True)
        pos = await self._get("/portfolio/positions", params={"limit": 50}, authenticated=True)
        active = [
            {
                "ticker": p.get("ticker"),
                "position": p.get("position"),
                "market_exposure_dollars": round((p.get("market_exposure", 0) or 0) / 100.0, 2),
                "realized_pnl_dollars": round((p.get("realized_pnl", 0) or 0) / 100.0, 2),
            }
            for p in (pos.get("market_positions") or [])
            if p.get("position", 0) != 0
        ]
        return {
            "env_base_url": self.base_url,
            "cash_balance_dollars": round(bal.get("balance", 0) / 100.0, 2),
            "portfolio_value_dollars": round(bal.get("portfolio_value", 0) / 100.0, 2),
            "active_position_count": len(active),
            "active_positions": active,
            "custody": "read-only local query (no order execution)",
        }
