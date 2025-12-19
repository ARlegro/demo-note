import base64
import hashlib
import hmac
import json
import time
from typing import Any

from passlib.context import CryptContext

from app.config import settings

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Generate password hash"""
    return pwd_context.hash(password)


def _base64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _base64url_decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode((encoded + padding).encode("ascii"))


def _sign(message: bytes, secret_key: str) -> bytes:
    return hmac.new(secret_key.encode("utf-8"), message, hashlib.sha256).digest()


def create_access_token(data: dict[str, Any]) -> str:
    """Create JWT access token"""
    secret_key = settings.SECRET_KEY
    if not secret_key:
        raise ValueError("SECRET_KEY가 설정되어 있지 않습니다.")

    header = {"alg": "HS256", "typ": "JWT"}

    payload = dict(data)
    payload.setdefault("exp", int(time.time()) + 60 * 60)

    header_b64 = _base64url_encode(
        json.dumps(header, separators=(",", ":"), sort_keys=True).encode("utf-8")
    )
    payload_b64 = _base64url_encode(
        json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    )

    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    signature_b64 = _base64url_encode(_sign(signing_input, secret_key))

    return f"{header_b64}.{payload_b64}.{signature_b64}"


def verify_token(token: str) -> dict[str, Any]:
    """Verify and decode JWT token"""
    try:
        header_b64, payload_b64, signature_b64 = token.split(".")
    except ValueError as e:
        raise ValueError("유효하지 않은 토큰 형식입니다.") from e

    try:
        header = json.loads(_base64url_decode(header_b64))
        payload = json.loads(_base64url_decode(payload_b64))
    except Exception as e:
        raise ValueError("토큰 디코딩에 실패했습니다.") from e

    if not isinstance(header, dict) or header.get("alg") != "HS256" or header.get("typ") != "JWT":
        raise ValueError("지원하지 않는 토큰 헤더입니다.")

    secret_key = settings.SECRET_KEY
    if not secret_key:
        raise ValueError("SECRET_KEY가 설정되어 있지 않습니다.")

    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_signature_b64 = _base64url_encode(_sign(signing_input, secret_key))

    if not hmac.compare_digest(expected_signature_b64, signature_b64):
        raise ValueError("토큰 서명이 유효하지 않습니다.")

    if isinstance(payload, dict) and "exp" in payload:
        exp = payload["exp"]
        if not isinstance(exp, int):
            raise ValueError("토큰 exp 클레임이 유효하지 않습니다.")
        if int(time.time()) >= exp:
            raise ValueError("토큰이 만료되었습니다.")

    if not isinstance(payload, dict):
        raise ValueError("토큰 페이로드가 유효하지 않습니다.")

    return payload
