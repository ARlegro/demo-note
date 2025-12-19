"""보안 유틸리티 유닛 테스트"""

import time

import pytest

from app.core.security import (
    create_access_token,
    get_password_hash,
    verify_password,
    verify_token,
)


class TestPasswordHashing:
    def test_get_password_hash_and_verify_password(self) -> None:
        password = "my-secret-password"

        hashed = get_password_hash(password)
        assert isinstance(hashed, str)
        assert hashed != password

        assert verify_password(password, hashed) is True
        assert verify_password("wrong-password", hashed) is False


class TestJwtToken:
    def test_create_access_token_and_verify_token_round_trip(self) -> None:
        data = {"sub": "user-123"}
        token = create_access_token(data)

        assert isinstance(token, str)
        assert token.count(".") == 2

        payload = verify_token(token)
        assert payload["sub"] == "user-123"
        assert isinstance(payload["exp"], int)

    def test_verify_token_rejects_tampered_signature(self) -> None:
        token = create_access_token({"sub": "user-123"})
        header, payload, signature = token.split(".")

        tampered_signature = signature[:-1] + ("A" if signature[-1] != "A" else "B")
        tampered = ".".join([header, payload, tampered_signature])

        with pytest.raises(ValueError):
            verify_token(tampered)

    def test_verify_token_rejects_expired_token(self) -> None:
        expired_payload = {"sub": "user-123", "exp": int(time.time()) - 10}
        token = create_access_token(expired_payload)

        with pytest.raises(ValueError):
            verify_token(token)

