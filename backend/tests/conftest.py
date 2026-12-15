import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

# ============================================================================
# 测试环境隔离（必须在导入 app.config / app.database 之前完成）
#
# 顺序约束：
#   1) Settings 在类定义时读取 DATABASE_URL / KNOWLEDGE_BASE_PATH / FAISS_INDEX_PATH，
#      因此这些环境变量必须先于 app.config 导入设置；
#   2) app.database 导入时会执行 settings.init_dirs()，因此目录类属性必须先改写；
#   3) 工作目录切到 /tmp，避免相对路径落到仓库。
# 目标：测试全流程不读不写 backend/data、backend/uploads、backend/output。
# ============================================================================
_TEST_ROOT = Path("/tmp/arp-test")
for _sub in ("db", "upload", "output", "data", "faiss"):
    (_TEST_ROOT / _sub).mkdir(parents=True, exist_ok=True)

_DEFAULT_DB = _TEST_ROOT / "db" / "pytest.db"
# 外部未显式指定时就强制落到 /tmp 测试库，绝不使用仓库真实库
if not os.getenv("DATABASE_URL"):
    os.environ["DATABASE_URL"] = f"sqlite:///{_DEFAULT_DB}"
os.environ["KNOWLEDGE_BASE_PATH"] = str(_TEST_ROOT / "data" / "knowledge_base.json")
os.environ["FAISS_INDEX_PATH"] = str(_TEST_ROOT / "faiss" / "index.faiss")

os.chdir(str(_TEST_ROOT))

import pytest  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.config import Settings, settings  # noqa: E402

# UPLOAD_DIR/OUTPUT_DIR/DATA_DIR 是类属性：
# settings.init_dirs() 是 classmethod 读类属性，业务代码读实例属性，两处都要改写。
Settings.UPLOAD_DIR = _TEST_ROOT / "upload"
Settings.OUTPUT_DIR = _TEST_ROOT / "output"
Settings.DATA_DIR = _TEST_ROOT / "data"
settings.UPLOAD_DIR = Settings.UPLOAD_DIR
settings.OUTPUT_DIR = Settings.OUTPUT_DIR
settings.DATA_DIR = Settings.DATA_DIR

from app.database import Base  # noqa: E402
from app.models import *  # noqa: E402,F401,F403

# 保留启动日志：实际生效的四个关键路径
print(f"[conftest] DATABASE_URL = {settings.DATABASE_URL}")
print(f"[conftest] UPLOAD_DIR   = {settings.UPLOAD_DIR}")
print(f"[conftest] OUTPUT_DIR   = {settings.OUTPUT_DIR}")
print(f"[conftest] DATA_DIR     = {settings.DATA_DIR}")
print(f"[conftest] CWD          = {os.getcwd()}")

_REAL_DB = (BASE_DIR / "data" / "shenbaotong.db").resolve()
if str(settings.DATABASE_URL).startswith("sqlite"):
    _db_file = Path(
        str(settings.DATABASE_URL).replace("sqlite:///", "").replace("sqlite://", "")
    ).resolve()
    assert _db_file != _REAL_DB, f"拒绝在仓库真实库上运行测试: {_db_file}"
    assert str(_db_file).startswith(str(_TEST_ROOT)), (
        f"DATABASE_URL 必须位于 {_TEST_ROOT} 下，实际为 {_db_file}"
    )


@pytest.fixture(scope="function")
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def test_user_data():
    return {
        "username": "testuser",
        "email": "test@example.com",
        "password": "TestPass123",
        "nickname": "测试用户",
        "company": "测试公司",
    }
