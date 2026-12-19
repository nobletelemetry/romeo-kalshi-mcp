"""NOBLE TELEMETRY | romeo-kalshi-mcp"""

from .auth import (
    DEMO_BASE_URL,
    PROD_BASE_URL,
    KalshiAuthConfigError,
    build_signed_headers,
    detect_key_type,
    diagnose_local_auth,
    get_base_url,
    load_private_key,
    normalize_sign_path,
    verify_signature,
)
from .fees import KalshiFeeBreakdown, calculate_kalshi_fees
from .orderbook import normalize_orderbook

__version__ = "1.0.0"

__all__ = [
    "__version__",
    "PROD_BASE_URL",
    "DEMO_BASE_URL",
    "KalshiAuthConfigError",
    "build_signed_headers",
    "detect_key_type",
    "diagnose_local_auth",
    "get_base_url",
    "load_private_key",
    "normalize_sign_path",
    "verify_signature",
    "KalshiFeeBreakdown",
    "calculate_kalshi_fees",
    "normalize_orderbook",
]
