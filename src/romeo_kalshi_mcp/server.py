"""NOBLE TELEMETRY | ROMEO Kalshi MCP v2 Server."""

from __future__ import annotations
from typing import Any
from .auth import KalshiAuthConfigError, diagnose_local_auth, load_env_credentials
from .fees import calculate_kalshi_fees


async def handle_get_market_orderbook(ticker: str, depth: int = 5, client: Any | None = None) -> dict[str, Any]:
    if client is None:
        from .client import KalshiReadOnlyClient
        client = KalshiReadOnlyClient()
    return await client.get_market_orderbook(ticker=ticker, depth=depth)


def handle_calc_kalshi_fees(
    price_cents: int, contracts: int, is_maker: bool = False, estimated_prob_pct: float | None = None
) -> dict[str, Any]:
    return calculate_kalshi_fees(price_cents, contracts, is_maker, estimated_prob_pct).to_dict()


def handle_diagnose_auth_setup() -> dict[str, Any]:
    return diagnose_local_auth()


async def handle_get_portfolio_summary(client: Any | None = None) -> dict[str, Any]:
    try:
        if client is None:
            load_env_credentials()
            from .client import KalshiReadOnlyClient
            client = KalshiReadOnlyClient()
        return await client.get_portfolio_summary()
    except KalshiAuthConfigError as exc:
        return {
            "configured": False,
            "error": str(exc),
            "setup_instructions": [
                "1. Export KALSHI_API_KEY_ID='your-key-id'",
                "2. Export KALSHI_PRIVATE_KEY_PATH='/absolute/path/to/kalshi_key.pem'",
                "3. Run diagnose_auth_setup() to verify Ed25519/RSA signing locally.",
            ],
        }


def build_mcp_server() -> Any:
    try:
        from mcp.server import MCPServer as _ServerClass
    except ImportError:
        from mcp.server.fastmcp import FastMCP as _ServerClass

    mcp = _ServerClass("romeo-kalshi-mcp")

    @mcp.tool()
    async def get_market_orderbook(ticker: str, depth: int = 5) -> dict[str, Any]:
        """Fetch live Kalshi L2 orderbook (BBO, spread, depth, skew). Zero API keys required."""
        return await handle_get_market_orderbook(ticker=ticker, depth=depth)

    @mcp.tool()
    def calc_kalshi_fees(
        price_cents: int, contracts: int, is_maker: bool = False, estimated_prob_pct: float | None = None
    ) -> dict[str, Any]:
        """Compute exact Decimal Kalshi parabolic taker/maker fees, breakeven win rate, and 2x stress."""
        return handle_calc_kalshi_fees(price_cents, contracts, is_maker, estimated_prob_pct)

    @mcp.tool()
    def diagnose_auth_setup() -> dict[str, Any]:
        """Verify local Ed25519 or RSA-PSS credentials offline."""
        return handle_diagnose_auth_setup()

    @mcp.tool()
    async def get_portfolio_summary() -> dict[str, Any]:
        """Read-only balance and open positions (requires local API keys)."""
        return await handle_get_portfolio_summary()

    return mcp


def main() -> None:
    build_mcp_server().run()


if __name__ == "__main__":
    main()
