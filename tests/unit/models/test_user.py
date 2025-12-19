"""User 모델 유닛 테스트"""

import pytest
from uuid import UUID
from datetime import datetime
from app.models.user import User


class TestUserModel:
    """User 모델 테스트"""

    def test_user_creation_with_required_fields(self):
        """필수 필드로 User 인스턴스 생성 테스트"""
        user = User(
            email="test@example.com",
            password_hash="hashed_password_123",
        )

        assert user.email == "test@example.com"
        assert user.password_hash == "hashed_password_123"

    def test_user_creation_with_all_fields(self):
        """모든 필드로 User 인스턴스 생성 테스트"""
        user = User(
            email="test@example.com",
            password_hash="hashed_password_123",
            name="Test User",
            is_active=True,
            is_verified=True,
        )

        assert user.email == "test@example.com"
        assert user.password_hash == "hashed_password_123"
        assert user.name == "Test User"
        assert user.is_active is True
        assert user.is_verified is True

    def test_user_default_values(self):
        """User 기본값 테스트"""
        user = User(
            email="test@example.com",
            password_hash="hashed_password_123",
        )

        # 기본값 확인
        assert user.is_active is True
        assert user.is_verified is False

    def test_user_optional_name_field(self):
        """name 필드가 선택 사항인지 테스트"""
        user = User(
            email="test@example.com",
            password_hash="hashed_password_123",
        )

        assert user.name is None

    def test_user_has_user_id_field(self):
        """user_id 필드가 존재하는지 테스트"""
        user = User(
            email="test@example.com",
            password_hash="hashed_password_123",
        )

        # user_id는 UUID 타입이어야 함 (DB 저장 후 자동 생성됨)
        # 여기서는 필드가 존재하는지만 확인
        assert hasattr(user, "user_id")

    def test_user_has_timestamp_fields(self):
        """created_at, updated_at 필드가 존재하는지 테스트"""
        user = User(
            email="test@example.com",
            password_hash="hashed_password_123",
        )

        assert hasattr(user, "created_at")
        assert hasattr(user, "updated_at")
