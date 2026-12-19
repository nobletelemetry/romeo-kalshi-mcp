"""Unit test suite for romeo-kalshi-mcp."""

from __future__ import annotations
import os, unittest
from unittest.mock import patch
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519, rsa

from romeo_kalshi_mcp.auth import (
    DEMO_BASE_URL, PROD_BASE_URL, build_signed_headers, detect_key_type,
    diagnose_local_auth, get_base_url, load_private_key, normalize_sign_path, verify_signature,
)
from romeo_kalshi_mcp.clob_recorder import CSV_FIELDS, snapshot_to_csv_row
from romeo_kalshi_mcp.fees import calculate_kalshi_fees
from romeo_kalshi_mcp.orderbook import normalize_orderbook
from romeo_kalshi_mcp.server import handle_get_portfolio_summary


def _pem(key) -> bytes:
    return key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())


class TestRomeoKalshiMCP(unittest.IsolatedAsyncioTestCase):
    def test_ed25519_and_rsa_signing(self) -> None:
        for key, expected_type in [
            (ed25519.Ed25519PrivateKey.generate(), "ed25519"),
            (rsa.generate_private_key(65537, 2048), "rsa-pss"),
        ]:
            loaded = load_private_key(pem_content=_pem(key))
            self.assertEqual(detect_key_type(loaded), expected_type)
            ts = 1797676567123
            hdrs = build_signed_headers("kid-1", loaded, "GET", "/trade-api/v2/portfolio/balance?limit=5", ts)
            msg = f"{ts}GET/trade-api/v2/portfolio/balance".encode("utf-8")
            self.assertTrue(verify_signature(loaded, msg, hdrs["KALSHI-ACCESS-SIGNATURE"]))

    def test_query_stripping_and_env(self) -> None:
        self.assertEqual(normalize_sign_path("/portfolio/orders?limit=5"), "/trade-api/v2/portfolio/orders")
        self.assertEqual(get_base_url("prod"), PROD_BASE_URL)
        self.assertEqual(get_base_url("demo"), DEMO_BASE_URL)

    def test_exact_parabolic_fees(self) -> None:
        self.assertEqual(calculate_kalshi_fees(50, 100, False).entry_fee_dollars, 1.75)
        self.assertEqual(calculate_kalshi_fees(75, 10, False).entry_fee_dollars, 0.14)
        self.assertEqual(calculate_kalshi_fees(85, 10, False).entry_fee_dollars, 0.09)
        self.assertEqual(calculate_kalshi_fees(92, 10, False).entry_fee_dollars, 0.06)
        self.assertEqual(calculate_kalshi_fees(50, 100, True).entry_fee_dollars, 0.44)

    def test_orderbook_and_csv(self) -> None:
        ob = normalize_orderbook("KXBTC15M-TEST", {"orderbook": {"yes": [[78, 10], [81, 40]], "no": [[17, 20]]}})
        self.assertEqual((ob["yes_bid_c"], ob["yes_ask_c"], ob["spread_c"]), (81, 83, 2))
        row = snapshot_to_csv_row(ob, ts_utc="2026-12-19T12:00:00.000Z")
        self.assertEqual(tuple(row.keys()), CSV_FIELDS)

    async def test_graceful_missing_keys(self) -> None:
        clean = {k: v for k, v in os.environ.items() if not k.startswith("KALSHI_")}
        with patch.dict(os.environ, clean, clear=True):
            res = await handle_get_portfolio_summary()
            self.assertFalse(res["configured"])
            self.assertFalse(diagnose_local_auth()["self_test_passed"])
