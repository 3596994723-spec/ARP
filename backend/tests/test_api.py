import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, StaticPool
from sqlalchemy.orm import sessionmaker
from app.database import Base, get_db
from app.main import app
from app.config import settings
from app.models import User
from app.routers.auth import get_password_hash

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

TEST_PASSWORD = "Test@12345"


def get_json(response):
    if callable(response.json):
        return response.json()
    return response.json


@pytest.fixture(scope="function")
def test_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def client(test_db):
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="function")
def test_user(test_db):
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash=get_password_hash(TEST_PASSWORD),
        nickname="测试用户",
        company="测试公司",
        is_active=True,
        is_deleted=False,
        role="user",
    )
    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)
    return user


@pytest.fixture(scope="function")
def auth_headers(client, test_user):
    response = client.post(
        f"{settings.API_PREFIX}/auth/login",
        json={"username": "testuser", "password": TEST_PASSWORD},
    )
    token = get_json(response)["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


class TestHealthCheck:
    def test_health_check_success(self, client):
        response = client.get(f"{settings.API_PREFIX}/system/health")
        assert response.status_code == 200
        data = get_json(response)
        assert data["code"] == 0
        assert data["data"]["status"] == "healthy"
        assert data["data"]["version"] == settings.VERSION
        assert data["data"]["components"]["database"]["status"] == "healthy"
        assert data["data"]["components"]["storage"]["status"] == "healthy"

    def test_health_check_has_request_id(self, client):
        response = client.get(f"{settings.API_PREFIX}/system/health")
        data = get_json(response)
        assert "request_id" in data
        assert "timestamp" in data


class TestSystemConfig:
    def test_get_config_success(self, client):
        response = client.get(f"{settings.API_PREFIX}/system/config")
        assert response.status_code == 200
        data = get_json(response)
        assert data["code"] == 0
        assert data["data"]["max_file_size_mb"] == settings.MAX_FILE_SIZE_MB
        assert data["data"]["allowed_extensions"] == settings.ALLOWED_EXTENSIONS
        assert data["data"]["max_files_per_task"] == settings.MAX_FILES_PER_TASK
        assert len(data["data"]["industries"]) == 7
        assert len(data["data"]["statement_types"]) == 3

    def test_industries_structure(self, client):
        response = client.get(f"{settings.API_PREFIX}/system/config")
        industries = get_json(response)["data"]["industries"]
        for industry in industries:
            assert "code" in industry
            assert "name" in industry

    def test_statement_types_structure(self, client):
        response = client.get(f"{settings.API_PREFIX}/system/config")
        types = get_json(response)["data"]["statement_types"]
        for st in types:
            assert "code" in st
            assert "name" in st


class TestIndicators:
    def test_get_indicators_success(self, client):
        response = client.get(f"{settings.API_PREFIX}/system/indicators")
        assert response.status_code == 200
        data = get_json(response)
        assert data["code"] == 0
        assert data["data"]["total"] > 0
        assert len(data["data"]["indicators"]) == data["data"]["total"]

    def test_indicator_structure(self, client):
        response = client.get(f"{settings.API_PREFIX}/system/indicators")
        indicators = get_json(response)["data"]["indicators"]
        assert len(indicators) >= 32
        for ind in indicators:
            assert "metric_code" in ind
            assert "metric_name" in ind
            assert "category" in ind
            assert "formula" in ind
            assert "unit" in ind
            assert "threshold" in ind

    def test_indicator_categories(self, client):
        response = client.get(f"{settings.API_PREFIX}/system/indicators")
        indicators = get_json(response)["data"]["indicators"]
        categories = {ind["category"] for ind in indicators}
        expected_categories = {
            "偿债能力", "盈利能力", "营运效率",
            "成长能力", "现金流", "债务结构", "资产结构"
        }
        assert expected_categories.issubset(categories)


class TestAuthLogin:
    def test_login_with_username(self, client, test_user):
        response = client.post(
            f"{settings.API_PREFIX}/auth/login",
            json={"username": "testuser", "password": TEST_PASSWORD},
        )
        assert response.status_code == 200
        data = get_json(response)
        assert data["code"] == 0
        assert "access_token" in data["data"]
        assert data["data"]["user"]["username"] == "testuser"

    def test_login_with_email(self, client, test_user):
        response = client.post(
            f"{settings.API_PREFIX}/auth/login",
            json={"email": "test@example.com", "password": TEST_PASSWORD},
        )
        assert response.status_code == 200
        data = get_json(response)
        assert data["code"] == 0
        assert data["data"]["user"]["email"] == "test@example.com"

    def test_login_wrong_password(self, client, test_user):
        response = client.post(
            f"{settings.API_PREFIX}/auth/login",
            json={"username": "testuser", "password": "WrongPassword123"},
        )
        assert response.status_code != 200
        resp_data = get_json(response)
        assert resp_data["code"] != 0

    def test_login_nonexistent_user_returns_failure(self, client, test_db):
        response = client.post(
            f"{settings.API_PREFIX}/auth/login",
            json={"username": "nonexistent", "password": TEST_PASSWORD},
        )
        assert response.status_code != 200
        resp_data = get_json(response)
        assert resp_data["code"] != 0

        user_count = test_db.query(User).filter(User.username == "nonexistent").count()
        assert user_count == 0, "登录不存在的用户不应自动创建账号"

    def test_login_no_credentials(self, client):
        response = client.post(
            f"{settings.API_PREFIX}/auth/login",
            json={"password": TEST_PASSWORD},
        )
        assert response.status_code == 400
        resp_data = get_json(response)
        assert resp_data["code"] != 0


class TestAuthMe:
    def test_get_profile_authenticated(self, client, auth_headers):
        response = client.get(
            f"{settings.API_PREFIX}/auth/me",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = get_json(response)
        assert data["code"] == 0
        assert data["data"]["username"] == "testuser"
        assert data["data"]["email"] == "test@example.com"

    def test_get_profile_no_token(self, client):
        response = client.get(f"{settings.API_PREFIX}/auth/me")
        assert response.status_code in (401, 403)

    def test_get_profile_invalid_token(self, client):
        response = client.get(
            f"{settings.API_PREFIX}/auth/me",
            headers={"Authorization": "Bearer invalidtoken"},
        )
        assert response.status_code == 401


class TestChangePassword:
    def test_change_password_success(self, client, test_user, auth_headers):
        new_password = "New@Pass12345"
        response = client.put(
            f"{settings.API_PREFIX}/auth/password",
            headers=auth_headers,
            json={"old_password": TEST_PASSWORD, "new_password": new_password},
        )
        assert response.status_code == 200
        data = get_json(response)
        assert data["code"] == 0

        login_resp = client.post(
            f"{settings.API_PREFIX}/auth/login",
            json={"username": "testuser", "password": new_password},
        )
        assert login_resp.status_code == 200

    def test_change_password_wrong_old(self, client, auth_headers):
        response = client.put(
            f"{settings.API_PREFIX}/auth/password",
            headers=auth_headers,
            json={"old_password": "WrongOld123", "new_password": "New@Pass12345"},
        )
        assert response.status_code != 200
        resp_data = get_json(response)
        assert resp_data["code"] != 0

    def test_change_password_too_short(self, client, auth_headers):
        response = client.put(
            f"{settings.API_PREFIX}/auth/password",
            headers=auth_headers,
            json={"old_password": TEST_PASSWORD, "new_password": "12345"},
        )
        assert response.status_code != 200
        resp_data = get_json(response)
        assert resp_data["code"] != 0


class TestUpdateProfile:
    def test_update_nickname(self, client, auth_headers):
        response = client.put(
            f"{settings.API_PREFIX}/auth/profile",
            headers=auth_headers,
            json={"nickname": "新昵称"},
        )
        assert response.status_code == 200
        assert get_json(response)["data"]["nickname"] == "新昵称"

    def test_update_username(self, client, test_user, auth_headers):
        response = client.put(
            f"{settings.API_PREFIX}/auth/profile",
            headers=auth_headers,
            json={"username": "newname"},
        )
        assert response.status_code == 200
        assert get_json(response)["data"]["username"] == "newname"

    def test_update_duplicate_username(self, client, test_db, test_user, auth_headers):
        existing_user = User(
            username="existing",
            email="e********@example.com",
            password_hash=get_password_hash(TEST_PASSWORD),
            is_active=True,
            is_deleted=False,
            role="user",
        )
        test_db.add(existing_user)
        test_db.commit()

        response = client.put(
            f"{settings.API_PREFIX}/auth/profile",
            headers=auth_headers,
            json={"username": "existing"},
        )
        assert response.status_code == 400
        resp_data = get_json(response)
        assert resp_data["code"] != 0
