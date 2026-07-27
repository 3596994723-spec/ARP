from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.config import settings

settings.init_dirs()

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass


def ensure_onboarding_columns():
    """为已存在的 users 表自动添加 onboarding_completed 和 onboarding_step 列（SQLite 兼容）"""
    inspector = inspect(engine)
    if not inspector.has_table("users"):
        return

    existing_columns = {col["name"] for col in inspector.get_columns("users")}

    with engine.connect() as conn:
        if "onboarding_completed" not in existing_columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN onboarding_completed BOOLEAN DEFAULT 0"))
            conn.commit()
        if "onboarding_step" not in existing_columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN onboarding_step INTEGER DEFAULT 0"))
            conn.commit()


def ensure_report_columns():
    """为已存在的 reports 表自动添加新增列（SQLite 兼容）"""
    inspector = inspect(engine)
    if not inspector.has_table("reports"):
        return

    existing_columns = {col["name"] for col in inspector.get_columns("reports")}

    new_columns = [
        ("report_type", "VARCHAR(20) DEFAULT 'standard'"),
        ("total_citations", "INTEGER DEFAULT 0"),
        ("generation_status", "VARCHAR(20) DEFAULT 'completed'"),
        ("is_llm_polished", "BOOLEAN DEFAULT 0"),
        ("llm_model_used", "VARCHAR(50)"),
        ("generation_error", "TEXT"),
        ("quality_score", "FLOAT"),
        ("quality_issues", "JSON"),
        ("report_summary", "TEXT"),
        ("report_content", "JSON"),
        ("generated_at", "DATETIME"),
        ("downloaded_count", "INTEGER DEFAULT 0"),
        ("last_downloaded_at", "DATETIME"),
    ]

    with engine.connect() as conn:
        for col_name, col_def in new_columns:
            if col_name not in existing_columns:
                conn.execute(text(f"ALTER TABLE reports ADD COLUMN {col_name} {col_def}"))
                conn.commit()


ensure_onboarding_columns()
ensure_report_columns()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
