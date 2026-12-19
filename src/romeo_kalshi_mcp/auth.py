"""Dual-Auth Kalshi Request Signer (Ed25519 + RSA-PSS)."""

from __future__ import annotations

import base64
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlsplit

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ed25519, padding, rsa

PROD_BASE_URL = "https://external-api.kalshi.com/trade-api/v2"
DEMO_BASE_URL = "https://external-api.demo.kalshi.co/trade-api/v2"
TRADE_API_PREFIX = "/trade-api/v2"

KalshiPrivateKey = ed25519.Ed25519PrivateKey | rsa.RSAPrivateKey
KeyAlgorithm = Literal["ed25519", "rsa-pss"]


class KalshiAuthConfigError(RuntimeError):
    """Raised when local Kalshi credentials are missing or invalid."""


def get_base_url(env: str | None = None) -> str:
    resolved = (env or os.getenv("KALSHI_ENV", "prod")).strip().lower()
    if resolved in {"prod", "production", "live"}:
        return PROD_BASE_URL
    if resolved in {"demo", "sandbox", "staging"}:
        return DEMO_BASE_URL
    raise ValueError(f"Unsupported KALSHI_ENV={resolved!r}. Expected 'prod' or 'demo'.")


def normalize_sign_path(path: str) -> str:
    if not path or not isinstance(path, str):
        raise ValueError("Request path must be a non-empty string.")
    clean = urlsplit(path.strip()).path
    if not clean.startswith("/"):
        clean = f"/{clean}"
    if not clean.startswith(TRADE_API_PREFIX):
        clean = f"{TRADE_API_PREFIX}{clean}"
    return clean


def load_private_key(
    pem_path: str | Path | None = None,
    pem_content: str | bytes | None = None,
    password: bytes | None = None,
) -> KalshiPrivateKey:
    if pem_content is not None:
        raw_bytes = (
            pem_content.strip().replace("\\n", "\n").encode("utf-8")
            if isinstance(pem_content, str)
            else pem_content
        )
    elif pem_path is not None:
        key_file = Path(pem_path).expanduser()
        if not key_file.is_file():
            raise KalshiAuthConfigError(f"Private key file not found: {key_file}")
        raw_bytes = key_file.read_bytes()
    else:
        raise KalshiAuthConfigError("Provide either pem_path or pem_content.")

    try:
        key = serialization.load_pem_private_key(raw_bytes, password=password)
    except Exception as exc:
        raise KalshiAuthConfigError(f"Failed to parse PEM private key: {exc}") from exc

    if not isinstance(key, (ed25519.Ed25519PrivateKey, rsa.RSAPrivateKey)):
        raise KalshiAuthConfigError(f"Unsupported key type {type(key).__name__}.")
    return key


def load_env_credentials() -> tuple[str, KalshiPrivateKey]:
    key_id = os.getenv("KALSHI_API_KEY_ID", "").strip()
    key_path = os.getenv("KALSHI_PRIVATE_KEY_PATH", "").strip()
    key_pem = os.getenv("KALSHI_PRIVATE_KEY_PEM", "").strip()

    if not key_id:
        raise KalshiAuthConfigError(
            "KALSHI_API_KEY_ID is not set. Set KALSHI_API_KEY_ID and KALSHI_PRIVATE_KEY_PATH locally."
        )
    if not key_path and not key_pem:
        raise KalshiAuthConfigError(
            "Neither KALSHI_PRIVATE_KEY_PATH nor KALSHI_PRIVATE_KEY_PEM is set."
        )
    return key_id, load_private_key(pem_path=key_path or None, pem_content=key_pem or None)


def detect_key_type(private_key: KalshiPrivateKey) -> KeyAlgorithm:
    if isinstance(private_key, ed25519.Ed25519PrivateKey):
        return "ed25519"
    if isinstance(private_key, rsa.RSAPrivateKey):
        return "rsa-pss"
    raise TypeError(f"Unsupported key type: {type(private_key).__name__}")


def sign_message(private_key: KalshiPrivateKey, message: bytes) -> str:
    if isinstance(private_key, ed25519.Ed25519PrivateKey):
        sig = private_key.sign(message)
    elif isinstance(private_key, rsa.RSAPrivateKey):
        sig = private_key.sign(
            message,
            padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.DIGEST_LENGTH),
            hashes.SHA256(),
        )
    else:
        raise TypeError(f"Unsupported key type: {type(private_key).__name__}")
    return base64.b64encode(sig).decode("ascii")


def verify_signature(private_key: KalshiPrivateKey, message: bytes, signature_b64: str) -> bool:
    sig_bytes = base64.b64decode(signature_b64.encode("ascii"))
    public_key = private_key.public_key()
    try:
        if isinstance(public_key, ed25519.Ed25519PublicKey):
            public_key.verify(sig_bytes, message)
        elif isinstance(public_key, rsa.RSAPublicKey):
            public_key.verify(
                sig_bytes,
                message,
                padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.DIGEST_LENGTH),
                hashes.SHA256(),
            )
        else:
            return False
        return True
    except InvalidSignature:
        return False


def build_signed_headers(
    key_id: str,
    private_key: KalshiPrivateKey,
    method: str,
    path: str,
    timestamp_ms: int | None = None,
) -> dict[str, str]:
    if not key_id or not key_id.strip():
        raise ValueError("key_id must be a non-empty string.")
    ts_ms = str(int(time.time() * 1000) if timestamp_ms is None else int(timestamp_ms))
    message = f"{ts_ms}{method.strip().upper()}{normalize_sign_path(path)}".encode("utf-8")
    return {
        "KALSHI-ACCESS-KEY": key_id.strip(),
        "KALSHI-ACCESS-TIMESTAMP": ts_ms,
        "KALSHI-ACCESS-SIGNATURE": sign_message(private_key, message),
    }


def diagnose_local_auth() -> dict[str, Any]:
    env = os.getenv("KALSHI_ENV", "prod").strip().lower()
    try:
        base_url = get_base_url(env)
    except ValueError as exc:
        return {"configured": False, "env": env, "error": str(exc)}

    try:
        key_id, private_key = load_env_credentials()
    except KalshiAuthConfigError as exc:
        return {
            "configured": False,
            "env": env,
            "base_url": base_url,
            "key_type": None,
            "self_test_passed": False,
            "message": str(exc),
        }

    test_ts = int(time.time() * 1000)
    headers = build_signed_headers(key_id, private_key, "GET", "/trade-api/v2/portfolio/balance?limit=1", test_ts)
    expected = f"{test_ts}GET/trade-api/v2/portfolio/balance".encode("utf-8")
    verified = verify_signature(private_key, expected, headers["KALSHI-ACCESS-SIGNATURE"])
    masked = f"{key_id[:4]}...{key_id[-4:]}" if len(key_id) > 8 else "***"
    return {
        "configured": True,
        "env": env,
        "base_url": base_url,
        "key_id_masked": masked,
        "key_type": detect_key_type(private_key),
        "query_stripping_verified": True,
        "self_test_passed": verified,
        "custody": "100% local (keys never leave your machine)",
    }


def cli_check() -> None:
    report = diagnose_local_auth()
    print(json.dumps(report, indent=2))
    sys.exit(0 if report.get("self_test_passed") else 1)
