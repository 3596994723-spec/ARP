"""报告失效 / 待确认（方案 A）验收用例：R1-R6 + 迁移幂等 + 任务隔离。

前置：backend/tests/conftest.py 已在 import app.* 之前完成数据库/上传目录隔离。
本文件只使用临时库，不读写真实库。
"""

import sys
import time
import uuid
from pathlib import Path

import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
TESTS_DIR = Path(__file__).resolve().parent
for p in (str(BASE_DIR), str(TESTS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import inspect  # noqa: E402

from app.database import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models import (  # noqa: E402
    AuditResult,
    ConflictItem,
    FinancialItem,
    MetricsResult,
    Report,
    Statement,
    UploadFile,
    UploadTask,
    User,
)
from app.routers.auth import create_access_token, get_password_hash  # noqa: E402

from test_upload_multi_file import (  # noqa: E402
    build_statement_file,
    create_task,
    get_task,
    process_and_wait,
    upload,
    upload_three_valid,
)

REQUIRED_COLUMNS = (
    "validity_status",
    "invalid_reason",
    "invalidated_at",
    "superseded_by_report_id",
)


# ============================================================================
# 夹具（本文件独立，不改动既有测试）
# ============================================================================


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:  # 触发 startup（隔离库上建表）
        yield c


@pytest.fixture()
def clean_db(client):
    from app.routers import upload as upload_router

    upload_router.processing_tasks.clear()
    yield
    upload_router.processing_tasks.clear()
    with SessionLocal() as db:
        for model in (
            ConflictItem,
            FinancialItem,
            Statement,
            MetricsResult,
            Report,
            AuditResult,
            UploadFile,
            UploadTask,
            User,
        ):
            db.query(model).delete()
        db.commit()


@pytest.fixture()
def auth_headers(clean_db):
    import time

    with SessionLocal() as db:
        username = f"report_validity_{time.time_ns()}"
        user = User(
            username=username,
            email=f"{username}@example.com",
            password_hash=get_password_hash("Test@12345"),
            nickname="report-validity",
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        token = create_access_token({"sub": str(user.id)})
    return {"Authorization": f"Bearer {token}"}


# ============================================================================
# 查询辅助
# ============================================================================


def report_rows(task_id: int) -> list:
    with SessionLocal() as db:
        rows = db.query(Report).filter(Report.task_id == task_id).order_by(Report.id).all()
        return [
            {
                "id": r.id,
                "report_no": r.report_no,
                "report_version": r.report_version,
                "generation_status": r.generation_status,
                "validity_status": getattr(r, "validity_status", None),
                "invalid_reason": getattr(r, "invalid_reason", None),
                "invalidated_at": getattr(r, "invalidated_at", None),
                "superseded_by_report_id": getattr(r, "superseded_by_report_id", None),
                "created_at": str(r.created_at),
            }
            for r in rows
        ]


def report_items(client, headers) -> list:
    resp = client.get("/api/v1/report", params={"page": 1, "page_size": 100}, headers=headers)
    assert resp.status_code == 200, resp.text
    return resp.json()["data"]["items"]


def items_for(client, headers, task_id: int) -> list:
    return [i for i in report_items(client, headers) if i.get("task_id") == task_id]


def report_detail(client, headers, report_id: int):
    return client.get(f"/api/v1/report/{report_id}", headers=headers)


def current_items(items: list) -> list:
    return [i for i in items if i.get("is_current")]


def upload_duplicate_balance_sheets(client, headers, task_id: int) -> list:
    ids = []
    for filename, offset in (
        ("资产负债表_A.xlsx", 0),
        ("资产负债表_B.xlsx", 10_000_000),
    ):
        resp = upload(
            client, headers, task_id, filename,
            build_statement_file("balance_sheet", offset),
        )
        assert resp.status_code == 200, resp.text
        ids.append(resp.json()["data"]["file_id"])
    return ids


# ============================================================================
# R1 成功重跑：新 report_id、旧报告保留并标 superseded、版本递增
# ============================================================================


def test_r1_successful_rerun_supersedes_old_report(client, auth_headers):
    task_id = create_task(client, auth_headers, "R1 成功重跑")
    upload_three_valid(client, auth_headers, task_id)
    process_and_wait(client, auth_headers, task_id)

    first = report_rows(task_id)
    assert len(first) == 1, f"首轮应只有 1 份报告，实际 {first}"
    old = first[0]
    assert old["validity_status"] == "valid", f"首轮报告应为 valid，实际 {old}"
    old_id, old_version = old["id"], old["report_version"]

    process_and_wait(client, auth_headers, task_id)
    rows = report_rows(task_id)
    assert len(rows) == 2, f"重跑后应保留旧报告并新增 1 份（共 2 份），实际 {rows}"

    old_row = next(r for r in rows if r["id"] == old_id)
    new_row = next(r for r in rows if r["id"] != old_id)
    assert old_row["validity_status"] == "superseded", (
        f"旧当前报告应标记 superseded，实际 {old_row}"
    )
    assert old_row["invalid_reason"], f"旧报告必须写失效原因，实际 {old_row}"
    assert old_row["superseded_by_report_id"] == new_row["id"], (
        f"superseded_by_report_id 应指向新报告，实际 {old_row}"
    )
    assert new_row["validity_status"] == "valid", f"新报告应为 valid，实际 {new_row}"
    assert new_row["id"] != old_id, "新报告必须使用新的 report_id，不得复用旧 id"
    assert new_row["report_version"] == old_version + 1, (
        f"新报告版本应递增，旧={old_version}，实际 {new_row['report_version']}"
    )

    items = items_for(client, auth_headers, task_id)
    current = current_items(items)
    assert len(current) == 1, f"同一任务只能有 1 份 is_current 报告，实际 {current}"
    assert current[0]["report_id"] == new_row["id"]

    old_item = next(i for i in items if i["report_id"] == old_id)
    assert old_item.get("validity_status") == "superseded"
    assert old_item.get("is_current") is False
    assert old_item.get("read_only") is True

    detail = report_detail(client, auth_headers, old_id)
    assert detail.status_code == 200, f"旧报告必须保留审计访问，实际 {detail.status_code}"
    data = detail.json()["data"]
    assert data.get("is_current") is False
    assert data.get("read_only") is True
    assert data.get("counts_source") == "snapshot", (
        f"旧报告计数应来自生成时快照，实际 {data.get('counts_source')}"
    )


# ============================================================================
# R2 冲突重跑：旧报告 pending_confirmation、generate 拒绝、计数一致
# ============================================================================


def test_r2_conflict_marks_pending_and_generate_rejected(client, auth_headers):
    task_id = create_task(client, auth_headers, "R2 冲突重跑")
    upload_three_valid(client, auth_headers, task_id)
    process_and_wait(client, auth_headers, task_id)

    first = report_rows(task_id)
    assert len(first) == 1
    old_id = first[0]["id"]

    upload_duplicate_balance_sheets(client, auth_headers, task_id)
    detail = process_and_wait(client, auth_headers, task_id)

    rows = report_rows(task_id)
    assert len(rows) == 1, f"冲突拦截不得新增报告，实际 {rows}"
    row = rows[0]
    assert row["validity_status"] == "pending_confirmation", (
        f"冲突后旧报告应为 pending_confirmation，实际 {row}"
    )
    assert row["invalid_reason"], f"必须记录待确认原因，实际 {row}"

    assert detail.get("task_status") == "completed", detail
    assert detail.get("current_stage") == "awaiting_confirmation", (
        f"任务应处于待确认阶段，实际 {detail.get('current_stage')}"
    )
    assert detail.get("pending_confirmations"), "任务详情必须返回待确认冲突"

    items = items_for(client, auth_headers, task_id)
    assert len(items) == 1, f"同一任务不应出现多份报告，实际 {items}"
    item = items[0]
    assert item.get("validity_status") == "pending_confirmation"
    assert item.get("is_current") is False
    assert item.get("read_only") is True
    assert item.get("counts_source") == "snapshot", (
        f"待确认报告计数应来自快照，实际 {item.get('counts_source')}"
    )
    assert item.get("metric_count") == 32, (
        f"快照指标应为生成时的 32，实际 {item.get('metric_count')}"
    )

    data = report_detail(client, auth_headers, old_id).json()["data"]
    assert data.get("counts_source") == "snapshot"
    assert data.get("metric_count") == item.get("metric_count"), "列表与详情计数必须一致"
    assert data.get("conflict_count") == item.get("conflict_count")

    with SessionLocal() as db:
        assert db.query(MetricsResult).filter(MetricsResult.task_id == task_id).count() == 0
        assert db.query(ConflictItem).filter(ConflictItem.task_id == task_id).count() == 1

    resp = client.post(f"/api/v1/report/tasks/{task_id}/generate", headers=auth_headers)
    assert resp.status_code == 409, (
        f"待确认期间 generate 必须被拒绝（409），实际 {resp.status_code}: {resp.text[:300]}"
    )
    body = resp.json()
    assert body.get("code") == 4005, f"应沿用统一错误码 4005，实际 {body}"


# ============================================================================
# R2b 失效报告无快照：返回 null + counts_source=unavailable，禁止 32/9 兜底
# ============================================================================


def test_r2b_invalid_report_without_snapshot_returns_unavailable(client, auth_headers):
    task_id = create_task(client, auth_headers, "R2b 无快照")
    upload_three_valid(client, auth_headers, task_id)
    process_and_wait(client, auth_headers, task_id)
    report_id = report_rows(task_id)[0]["id"]

    # 模拟历史报告：清空快照并标记待确认（仅测试库数据）
    with SessionLocal() as db:
        report = db.query(Report).filter(Report.id == report_id).first()
        report.report_content = {"chapters": [], "citations": [], "metadata": {}}
        report.validity_status = "pending_confirmation"
        report.invalid_reason = "历史数据无快照"
        db.commit()

    item = next(i for i in items_for(client, auth_headers, task_id) if i["report_id"] == report_id)
    assert item.get("metric_count") is None, f"无快照时不得用固定值兜底，实际 {item}"
    assert item.get("conflict_count") is None, f"无快照时不得用固定值兜底，实际 {item}"
    assert item.get("counts_source") == "unavailable"

    data = report_detail(client, auth_headers, report_id).json()["data"]
    assert data.get("metric_count") is None
    assert data.get("conflict_count") is None
    assert data.get("counts_source") == "unavailable"


# ============================================================================
# R3 任务隔离：一个任务重跑/冲突不影响另一个任务
# ============================================================================


def test_r3_other_task_reports_unaffected(client, auth_headers):
    task_a = create_task(client, auth_headers, "R3 任务A")
    upload_three_valid(client, auth_headers, task_a)
    process_and_wait(client, auth_headers, task_a)
    time.sleep(1.05)  # task_no 精确到秒，避免两个任务同秒创建触发唯一约束
    task_b = create_task(client, auth_headers, "R3 任务B")
    upload_three_valid(client, auth_headers, task_b)
    process_and_wait(client, auth_headers, task_b)

    b_before = report_rows(task_b)

    upload_duplicate_balance_sheets(client, auth_headers, task_a)
    process_and_wait(client, auth_headers, task_a)

    assert report_rows(task_b) == b_before, "任务 B 的报告不得被任务 A 的冲突/重跑影响"


# ============================================================================
# R4 preview_url 不再返回无效地址
# ============================================================================


def test_r4_preview_url_is_not_invalid(client, auth_headers):
    task_id = create_task(client, auth_headers, "R4 preview")
    upload_three_valid(client, auth_headers, task_id)
    process_and_wait(client, auth_headers, task_id)

    items = items_for(client, auth_headers, task_id)
    assert items, "应至少返回 1 份报告"
    for item in items:
        assert item.get("preview_url") in ("", None), (
            f"未实现预览前不得返回无效 preview_url，实际 {item.get('preview_url')}"
        )


# ============================================================================
# R5 恢复路径：删除重复文件 → 重新处理（真实接口，不做直连 DB 状态机）
# ============================================================================


def test_r5_remove_duplicates_and_reprocess_recovers(client, auth_headers):
    task_id = create_task(client, auth_headers, "R5 冲突恢复")
    upload_three_valid(client, auth_headers, task_id)
    process_and_wait(client, auth_headers, task_id)
    old = report_rows(task_id)[0]

    duplicate_ids = upload_duplicate_balance_sheets(client, auth_headers, task_id)
    process_and_wait(client, auth_headers, task_id)
    pending = report_rows(task_id)[0]
    assert pending["validity_status"] == "pending_confirmation"
    assert pending["id"] == old["id"]

    # 真实接口删除两份重复资产负债表
    for file_id in duplicate_ids:
        resp = client.delete(f"/api/v1/upload/files/{file_id}", headers=auth_headers)
        assert resp.status_code == 200, resp.text

    detail = process_and_wait(client, auth_headers, task_id)
    assert detail.get("task_status") == "completed", detail
    assert detail.get("current_stage") == "complete", (
        f"恢复后任务应回到完成阶段，实际 {detail.get('current_stage')}"
    )
    assert not detail.get("pending_confirmations"), detail

    rows = report_rows(task_id)
    assert len(rows) == 2, f"恢复后应保留冲突前报告并新增成功报告，实际 {rows}"
    old_row = next(r for r in rows if r["id"] == old["id"])
    new_row = next(r for r in rows if r["id"] != old["id"])
    assert old_row["validity_status"] == "superseded", (
        f"恢复成功后旧待确认报告应转为 superseded，实际 {old_row}"
    )
    assert old_row["superseded_by_report_id"] == new_row["id"]
    assert new_row["validity_status"] == "valid"
    assert new_row["report_version"] == old["report_version"] + 1

    items = items_for(client, auth_headers, task_id)
    current = current_items(items)
    assert len(current) == 1, f"恢复后只能有 1 份当前报告，实际 {current}"
    assert current[0]["report_id"] == new_row["id"]


# ============================================================================
# R6 迁移幂等 + 历史多份 valid 只认最新为 current
# ============================================================================


def test_r6_migration_is_idempotent(client, tmp_path):
    from sqlalchemy import create_engine, text

    from app.database import ensure_report_columns

    migrate_engine = create_engine(f"sqlite:///{tmp_path / 'migrate.db'}")
    with migrate_engine.begin() as conn:
        conn.execute(text("CREATE TABLE reports (id INTEGER PRIMARY KEY, task_id INTEGER)"))
        conn.execute(text("INSERT INTO reports (id, task_id) VALUES (1, 1)"))

    # 连续执行两次，验证幂等
    ensure_report_columns(migrate_engine)
    ensure_report_columns(migrate_engine)

    columns = {col["name"] for col in inspect(migrate_engine).get_columns("reports")}
    for name in REQUIRED_COLUMNS:
        assert name in columns, f"reports 表缺少列 {name}，实际列={sorted(columns)}"

    # 历史行不执行 UPDATE，仅靠列默认值读为 valid
    with migrate_engine.connect() as conn:
        legacy = conn.execute(
            text("SELECT validity_status FROM reports WHERE id=1")
        ).scalar()
    assert legacy == "valid", f"历史行应按默认值读为 valid，实际 {legacy}"
    migrate_engine.dispose()


def test_r6_multiple_valid_rows_only_latest_is_current(client, auth_headers):
    task_id = create_task(client, auth_headers, "R6 历史多版本")
    upload_three_valid(client, auth_headers, task_id)
    process_and_wait(client, auth_headers, task_id)

    with SessionLocal() as db:
        for version in (3, 5):
            db.add(Report(
                task_id=task_id,
                report_no=f"RPT-LEGACY-{uuid.uuid4().hex[:8]}",
                report_title=f"历史报告 v{version}",
                report_version=version,
                generation_status="completed",
                validity_status="valid",
                report_content={"chapters": [], "citations": [], "metadata": {
                    "metric_count": version, "conflict_count": 0,
                }},
            ))
        db.commit()

    items = items_for(client, auth_headers, task_id)
    current = current_items(items)
    assert len(current) == 1, f"历史多份 valid 时也只能有 1 份 current，实际 {current}"
    assert current[0]["version"] == 5

    rows = report_rows(task_id)
    assert all(r["validity_status"] == "valid" for r in rows), (
        "仅查询不得批量改写历史 valid 状态"
    )
