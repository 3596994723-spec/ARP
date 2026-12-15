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


def ensure_report_columns(target_engine=None):
    """为已存在的 reports 表自动添加新增列（SQLite 兼容）

    target_engine 仅用于测试注入临时库；运行时默认使用全局 engine。
    """
    target_engine = target_engine or engine
    inspector = inspect(target_engine)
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
        ("validity_status", "VARCHAR(20) NOT NULL DEFAULT 'valid'"),
        ("invalid_reason", "TEXT"),
        ("invalidated_at", "DATETIME"),
        ("superseded_by_report_id", "INTEGER"),
    ]

    with target_engine.connect() as conn:
        for col_name, col_def in new_columns:
            if col_name not in existing_columns:
                conn.execute(text(f"ALTER TABLE reports ADD COLUMN {col_name} {col_def}"))
                conn.commit()


def ensure_data_traceability_columns():
    """为已存在的 metrics_results、audit_results、conflict_items 表添加数据溯源相关列（SQLite 兼容）"""
    inspector = inspect(engine)

    tables_to_migrate = [
        ("metrics_results", [
            ("data_source_info", "JSON"),
            ("source_statements", "JSON"),
            ("source_items_detail", "JSON"),
            ("calculation_method", "VARCHAR(200)"),
            ("collected_at", "VARCHAR(50)"),
            ("responsible_person", "VARCHAR(100)"),
            ("data_quality_level", "VARCHAR(20) DEFAULT 'verified'"),
            ("verification_status", "VARCHAR(20) DEFAULT 'pending'"),
            ("verification_note", "TEXT"),
            ("verified_at", "VARCHAR(50)"),
            ("verified_by", "VARCHAR(100)"),
            ("data_trace_id", "VARCHAR(100)"),
        ]),
        ("audit_results", [
            ("data_source_info", "JSON"),
            ("source_statements", "JSON"),
            ("source_items_detail", "JSON"),
            ("check_method", "VARCHAR(200)"),
            ("collected_at", "VARCHAR(50)"),
            ("responsible_person", "VARCHAR(100)"),
            ("data_quality_level", "VARCHAR(20) DEFAULT 'verified'"),
            ("verification_status", "VARCHAR(20) DEFAULT 'pending'"),
            ("verification_note", "TEXT"),
            ("verified_at", "VARCHAR(50)"),
            ("verified_by", "VARCHAR(100)"),
            ("data_trace_id", "VARCHAR(100)"),
        ]),
        ("conflict_items", [
            ("data_source_info", "JSON"),
            ("source_statements", "JSON"),
            ("source_items_detail", "JSON"),
            ("detection_method", "VARCHAR(200)"),
            ("collected_at", "VARCHAR(50)"),
            ("responsible_person", "VARCHAR(100)"),
            ("data_quality_level", "VARCHAR(20) DEFAULT 'verified'"),
            ("verification_status", "VARCHAR(20) DEFAULT 'pending'"),
            ("verification_note", "TEXT"),
            ("verified_at", "VARCHAR(50)"),
            ("verified_by", "VARCHAR(100)"),
            ("data_trace_id", "VARCHAR(100)"),
        ]),
    ]

    with engine.connect() as conn:
        for table_name, new_columns in tables_to_migrate:
            if not inspector.has_table(table_name):
                continue
            existing_columns = {col["name"] for col in inspector.get_columns(table_name)}
            for col_name, col_def in new_columns:
                if col_name not in existing_columns:
                    conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_def}"))
                    conn.commit()


ensure_onboarding_columns()
ensure_report_columns()
ensure_data_traceability_columns()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
