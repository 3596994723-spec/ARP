import hashlib
import pytest
from app.routers.auth import (
    verify_password,
    get_password_hash,
    create_access_token,
    user_to_dict,
)
from app.models.user import User


class TestGetPasswordHash:
    def test_returns_string(self):
        result = get_password_hash("testpass")
        assert isinstance(result, str)

    def test_bcrypt_format(self):
        result = get_password_hash("testpass")
        assert result.startswith("$2b$") or result.startswith("$2a$")

    def test_different_salts(self):
        h1 = get_password_hash("samepass")
        h2 = get_password_hash("samepass")
        assert h1 != h2

    def test_empty_password(self):
        result = get_password_hash("")
        assert isinstance(result, str)
        assert len(result) > 0


class TestVerifyPassword:
    def test_bcrypt_correct_password(self):
        hashed = get_password_hash("mypassword")
        is_valid, needs_upgrade = verify_password("mypassword", hashed)
        assert is_valid is True
        assert needs_upgrade is False

    def test_bcrypt_wrong_password(self):
        hashed = get_password_hash("correctpass")
        is_valid, needs_upgrade = verify_password("wrongpass", hashed)
        assert is_valid is False
        assert needs_upgrade is False

    def test_sha256_correct_password(self):
        old_hash = hashlib.sha256("oldpassword".encode()).hexdigest()
        is_valid, needs_upgrade = verify_password("oldpassword", old_hash)
        assert is_valid is True
        assert needs_upgrade is True

    def test_sha256_wrong_password(self):
        old_hash = hashlib.sha256("correctpass".encode()).hexdigest()
        is_valid, needs_upgrade = verify_password("wrongpass", old_hash)
        assert is_valid is False
        assert needs_upgrade is False

    def test_invalid_bcrypt_hash(self):
        is_valid, needs_upgrade = verify_password("test", "$2b$invalid_hash")
        assert is_valid is False
        assert needs_upgrade is False

    def test_empty_password_bcrypt(self):
        hashed = get_password_hash("")
        is_valid, needs_upgrade = verify_password("", hashed)
        assert is_valid is True
        assert needs_upgrade is False


class TestCreateAccessToken:
    def test_returns_string(self):
        token = create_access_token(data={"sub": "1"})
        assert isinstance(token, str)
        assert len(token) > 0

    def test_token_contains_payload(self):
        from jose import jwt
        from app.config import settings
        token = create_access_token(data={"sub": "123"})
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        assert payload["sub"] == "123"
        assert "exp" in payload
        assert "iat" in payload

    def test_custom_expiry(self):
        from datetime import timedelta
        from jose import jwt
        from app.config import settings
        import time
        token = create_access_token(
            data={"sub": "1"},
            expires_delta=timedelta(minutes=30)
        )
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        assert "exp" in payload

    def test_different_subjects(self):
        t1 = create_access_token(data={"sub": "1"})
        t2 = create_access_token(data={"sub": "2"})
        assert t1 != t2

    def test_same_subject_same_iat(self):
        from unittest.mock import patch
        from datetime import datetime
        fixed_time = datetime(2025, 1, 1, 12, 0, 0)
        with patch('app.routers.auth.datetime') as mock_dt:
            mock_dt.utcnow.return_value = fixed_time
            t1 = create_access_token(data={"sub": "1"})
            t2 = create_access_token(data={"sub": "1"})
            assert t1 == t2


class TestUserToDict:
    def test_full_user(self, db_session):
        from datetime import datetime
        user = User(
            id=1,
            username="testuser",
            email="test@example.com",
            password_hash="hashed",
            nickname="Test User",
            company="Test Corp",
            role="admin",
            avatar_url="http://example.com/avatar.png",
            is_active=True,
            last_login_at=datetime(2025, 1, 15, 10, 30),
            created_at=datetime(2025, 1, 1, 0, 0),
        )
        result = user_to_dict(user)
        assert result["id"] == 1
        assert result["username"] == "testuser"
        assert result["nickname"] == "Test User"
        assert result["email"] == "test@example.com"
        assert result["company"] == "Test Corp"
        assert result["role"] == "admin"
        assert result["avatar_url"] == "http://example.com/avatar.png"
        assert result["is_active"] is True
        assert result["last_login_at"] is not None
        assert result["created_at"] is not None
        assert "password_hash" not in result

    def test_user_without_nickname(self, db_session):
        user = User(
            id=2,
            username="john",
            email="",
            password_hash="hash",
            nickname=None,
            company=None,
            role="user",
            is_active=True,
        )
        result = user_to_dict(user)
        assert result["nickname"] == "john"
        assert result["email"] == ""
        assert result["company"] == ""

    def test_no_last_login(self, db_session):
        user = User(
            id=3,
            username="newuser",
            password_hash="hash",
            is_active=True,
            last_login_at=None,
        )
        result = user_to_dict(user)
        assert result["last_login_at"] is None

    def test_no_password_in_output(self, db_session):
        user = User(
            id=4,
            username="secure",
            password_hash="sensitive_data",
            is_active=True,
        )
        result = user_to_dict(user)
        assert "password_hash" not in result
