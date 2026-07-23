import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, StaticPool
from sqlalchemy.orm import sessionmaker
from app.database import Base, get_db
from app.main import app
from app.config import settings

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))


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


class TestHealthCheck:
    def test_health_check_success(self, client):
        response = client.get(f"{settings.API_PREFIX}/system/health")
        assert response.status_code == 200
        data = get_json(response)
        assert data["code"] == 0
        assert data["data"]["status"] == "healthy"
        assert data["data"]["version"] == settings.VERSION
        assert data["data"]["components"]["database"] == "connected"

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


class TestAuthRegister:
    def test_register_success(self, client):
        response = client.post(
            f"{settings.API_PREFIX}/auth/register",
            json={
                "username": "newuser",
                "password": "TestPass123",
                "email": "new@example.com",
                "nickname": "新用户",
                "company": "新公司",
            },
        )
        assert response.status_code == 200
        data = get_json(response)
        assert data["code"] == 0
        assert data["message"] == "注册成功"
        assert "access_token" in data["data"]
        assert data["data"]["token_type"] == "bearer"
        assert data["data"]["user"]["username"] == "newuser"
        assert data["data"]["user"]["email"] == "new@example.com"

    def test_register_duplicate_username(self, client):
        client.post(
            f"{settings.API_PREFIX}/auth/register",
            json={"username": "dupuser", "password": "TestPass123"},
        )
        response = client.post(
            f"{settings.API_PREFIX}/auth/register",
            json={"username": "dupuser", "password": "TestPass456"},
        )
        assert response.status_code == 400
        resp_data = get_json(response)
        assert resp_data["code"] == 1001
        assert "参数错误" in resp_data["message"]

    def test_register_duplicate_email(self, client):
        client.post(
            f"{settings.API_PREFIX}/auth/register",
            json={"username": "user1", "password": "TestPass123", "email": "same@example.com"},
        )
        response = client.post(
            f"{settings.API_PREFIX}/auth/register",
            json={"username": "user2", "password": "TestPass456", "email": "same@example.com"},
        )
        assert response.status_code == 400
        resp_data = get_json(response)
        assert resp_data["code"] == 1001
        assert "参数错误" in resp_data["message"]

    def test_register_minimal_data(self, client):
        response = client.post(
            f"{settings.API_PREFIX}/auth/register",
            json={"username": "minimal", "password": "TestPass123"},
        )
        assert response.status_code == 200
        data = get_json(response)
        assert data["data"]["user"]["username"] == "minimal"
        assert data["data"]["user"]["email"] == ""


class TestAuthLogin:
    def test_login_with_username(self, client):
        client.post(
            f"{settings.API_PREFIX}/auth/register",
            json={"username": "loginuser", "password": "TestPass123"},
        )
        response = client.post(
            f"{settings.API_PREFIX}/auth/login",
            json={"username": "loginuser", "password": "TestPass123"},
        )
        assert response.status_code == 200
        data = get_json(response)
        assert data["code"] == 0
        assert "access_token" in data["data"]

    def test_login_with_email(self, client):
        client.post(
            f"{settings.API_PREFIX}/auth/register",
            json={"username": "emailuser", "password": "TestPass123", "email": "email@test.com"},
        )
        response = client.post(
            f"{settings.API_PREFIX}/auth/login",
            json={"email": "email@test.com", "password": "TestPass123"},
        )
        assert response.status_code == 200
        data = get_json(response)
        assert data["code"] == 0
        assert data["data"]["user"]["email"] == "email@test.com"

    def test_login_wrong_password(self, client):
        client.post(
            f"{settings.API_PREFIX}/auth/register",
            json={"username": "wrongpass", "password": "CorrectPass123"},
        )
        response = client.post(
            f"{settings.API_PREFIX}/auth/login",
            json={"username": "wrongpass", "password": "WrongPass"},
        )
        assert response.status_code == 400
        resp_data = get_json(response)
        assert resp_data["code"] == 1001
        assert "参数错误" in resp_data["message"]

    def test_login_nonexistent_user_with_username(self, client):
        response = client.post(
            f"{settings.API_PREFIX}/auth/login",
            json={"username": "nonexistent", "password": "TestPass123"},
        )
        assert response.status_code == 200

    def test_login_no_credentials(self, client):
        response = client.post(
            f"{settings.API_PREFIX}/auth/login",
            json={"password": "TestPass123"},
        )
        assert response.status_code == 400
        resp_data = get_json(response)
        assert resp_data["code"] == 1001
        assert "参数错误" in resp_data["message"]


class TestAuthMe:
    def test_get_profile_authenticated(self, client):
        register_resp = client.post(
            f"{settings.API_PREFIX}/auth/register",
            json={"username": "meuser", "password": "TestPass123", "email": "me@test.com"},
        )
        token = get_json(register_resp)["data"]["access_token"]

        response = client.get(
            f"{settings.API_PREFIX}/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        data = get_json(response)
        assert data["code"] == 0
        assert data["data"]["username"] == "meuser"
        assert data["data"]["email"] == "me@test.com"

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
    def test_change_password_success(self, client):
        register_resp = client.post(
            f"{settings.API_PREFIX}/auth/register",
            json={"username": "chgpass", "password": "OldPass123"},
        )
        token = get_json(register_resp)["data"]["access_token"]

        response = client.put(
            f"{settings.API_PREFIX}/auth/password",
            headers={"Authorization": f"Bearer {token}"},
            json={"old_password": "OldPass123", "new_password": "NewPass456"},
        )
        assert response.status_code == 200
        data = get_json(response)
        assert data["code"] == 0

        login_resp = client.post(
            f"{settings.API_PREFIX}/auth/login",
            json={"username": "chgpass", "password": "NewPass456"},
        )
        assert login_resp.status_code == 200

    def test_change_password_wrong_old(self, client):
        register_resp = client.post(
            f"{settings.API_PREFIX}/auth/register",
            json={"username": "wrongold", "password": "CorrectOld123"},
        )
        token = get_json(register_resp)["data"]["access_token"]

        response = client.put(
            f"{settings.API_PREFIX}/auth/password",
            headers={"Authorization": f"Bearer {token}"},
            json={"old_password": "WrongOld", "new_password": "NewPass456"},
        )
        assert response.status_code == 400
        resp_data = get_json(response)
        assert resp_data["code"] == 1001
        assert "参数错误" in resp_data["message"]

    def test_change_password_too_short(self, client):
        register_resp = client.post(
            f"{settings.API_PREFIX}/auth/register",
            json={"username": "shortpass", "password": "OldPass123"},
        )
        token = get_json(register_resp)["data"]["access_token"]

        response = client.put(
            f"{settings.API_PREFIX}/auth/password",
            headers={"Authorization": f"Bearer {token}"},
            json={"old_password": "OldPass123", "new_password": "12345"},
        )
        assert response.status_code == 400
        resp_data = get_json(response)
        assert resp_data["code"] == 1001
        assert "参数错误" in resp_data["message"]


class TestUpdateProfile:
    def test_update_nickname(self, client):
        register_resp = client.post(
            f"{settings.API_PREFIX}/auth/register",
            json={"username": "upduser", "password": "TestPass123"},
        )
        token = get_json(register_resp)["data"]["access_token"]

        response = client.put(
            f"{settings.API_PREFIX}/auth/profile",
            headers={"Authorization": f"Bearer {token}"},
            json={"nickname": "新昵称"},
        )
        assert response.status_code == 200
        assert get_json(response)["data"]["nickname"] == "新昵称"

    def test_update_username(self, client):
        register_resp = client.post(
            f"{settings.API_PREFIX}/auth/register",
            json={"username": "oldname", "password": "TestPass123"},
        )
        token = get_json(register_resp)["data"]["access_token"]

        response = client.put(
            f"{settings.API_PREFIX}/auth/profile",
            headers={"Authorization": f"Bearer {token}"},
            json={"username": "newname"},
        )
        assert response.status_code == 200
        assert get_json(response)["data"]["username"] == "newname"

    def test_update_duplicate_username(self, client):
        client.post(
            f"{settings.API_PREFIX}/auth/register",
            json={"username": "existing", "password": "TestPass123"},
        )
        register_resp = client.post(
            f"{settings.API_PREFIX}/auth/register",
            json={"username": "updater", "password": "TestPass123"},
        )
        token = get_json(register_resp)["data"]["access_token"]

        response = client.put(
            f"{settings.API_PREFIX}/auth/profile",
            headers={"Authorization": f"Bearer {token}"},
            json={"username": "existing"},
        )
        assert response.status_code == 400
        resp_data = get_json(response)
        assert resp_data["code"] == 1001
        assert "参数错误" in resp_data["message"]
