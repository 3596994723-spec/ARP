"""多文件上传 / 独立解析 / file_id 回填 —— 修复前复现用例（TDD 红）

适用范围（本阶段口径）：
- 同一任务、同一主体、同一报告期、多个报表文件；分别解析、合并汇总。
- 本阶段只验收：多文件上传、独立解析、文件级状态、Statement.file_id 来源回填、
  同类型冲突在汇总/报告前拦截。不含 report.py 多文件取数（C6，第二阶段）。

隔离要求（重要）：
- 必须通过环境变量指向临时库，例如：
    DATABASE_URL=sqlite:////tmp/arp-test/db/test.db \
    /tmp/arp-test/venv/bin/python -m pytest tests/test_upload_multi_file.py -v
- 上传目录 / 输出目录 / 数据目录由 _isolated_settings 夹具改写到 /tmp/arp-test/ 下，
  不读写真实 backend/uploads 与 backend/data。

已知契约缺口（用例中显式标注，需产品/后端确认后再作为验收依据）：
- C9  单文件重跑接口：POST /api/v1/upload/tasks/{task_id}/files/{file_id}/reparse
- C10 待确认信息返回位置：GET /upload/tasks/{task_id} 的 pending_confirmations
      或 GET /conflict/tasks/{task_id}（含 conflict_items 持久化）二选一即可
- C3  部分文件失败：任务可为 completed，但必须带 has_file_errors 与每文件 parse_status/parse_error

本文件在修复前预计失败（T1/T3/T4/T5），T2 为回归保护（应通过），
T6 因 C9（单文件重跑接口）暂缓而标记 skip（保留全部断言，待独立设计后启用）。
"""

import io
import json
import os
import sys
import time
from pathlib import Path

import pytest
from openpyxl import Workbook

BASE_DIR = Path(__file__).resolve().parent.parent
TESTS_DIR = Path(__file__).resolve().parent
for p in (str(BASE_DIR), str(TESTS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from fastapi.testclient import TestClient  # noqa: E402
from app.config import settings  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import (  # noqa: E402
    ConflictItem,
    MetricsResult,
    Report,
    Statement,
    UploadFile,
    User,
)
from app.routers.auth import create_access_token, get_password_hash  # noqa: E402

# 复用既有数据集构造器（仅函数定义，导入不会写文件）
from generate_upload_dataset import (  # noqa: E402
    _write_sheet,
    build_balance_sheet,
    build_cash_flow_statement,
    build_income_statement,
)

TRACK = "/tmp/arp-test"
UPLOAD_DIR = Path(TRACK) / "upload"
OUTPUT_DIR = Path(TRACK) / "output"
DATA_DIR = Path(TRACK) / "data"


# ============================================================================
# 夹具
# ============================================================================


@pytest.fixture(scope="session", autouse=True)
def _isolated_settings():
    """核对实际生效配置（隔离动作已在 conftest 导入前完成，此处只验证不重复改写）。

    隔离必须在 import app.database 之前完成，因此真正的环境变量与目录改写
    放在 backend/tests/conftest.py 顶部；这里只做断言与打印，避免两处配置打架。
    """
    for d in (UPLOAD_DIR, OUTPUT_DIR, DATA_DIR):
        d.mkdir(parents=True, exist_ok=True)

    db_url = str(settings.DATABASE_URL)
    print(f"\n[env] DATABASE_URL      = {db_url}")
    print(f"[env] UPLOAD_DIR        = {settings.UPLOAD_DIR}")
    print(f"[env] OUTPUT_DIR        = {settings.OUTPUT_DIR}")
    print(f"[env] DATA_DIR          = {settings.DATA_DIR}")

    # 硬保护：绝不允许指向仓库真实库
    real_db = (BASE_DIR / "data" / "shenbaotong.db").resolve()
    if db_url.startswith("sqlite"):
        db_file = Path(db_url.replace("sqlite:///", "").replace("sqlite://", "")).resolve()
        assert db_file != real_db, f"拒绝在真实库上运行测试: {db_file}"
        assert str(db_file).startswith(TRACK), (
            f"DATABASE_URL 必须位于 {TRACK} 下，实际为 {db_file}；"
            f"请用 DATABASE_URL=sqlite:////tmp/arp-test/db/test.db 运行"
        )
    assert str(Path(settings.UPLOAD_DIR)).startswith(TRACK), "上传目录未隔离"
    assert str(Path(settings.DATA_DIR)).startswith(TRACK), "数据目录未隔离"


@pytest.fixture(scope="session")
def client(_isolated_settings):
    with TestClient(app) as c:  # 触发 startup（在隔离库上建表）
        yield c


@pytest.fixture()
def clean_db(client):
    """每个用例前后清空业务表，保证用例独立。

    额外清理 upload.processing_tasks：该模块级 dict 是进程内单例，
    清理后 SQLite 自增 id 可能复用，会让下一个用例误判 already_processing，
    属于测试隔离措施，不改变业务代码。
    """
    from app.routers import upload as upload_router

    upload_router.processing_tasks.clear()
    yield
    upload_router.processing_tasks.clear()
    with SessionLocal() as db:
        for model in (
            ConflictItem,
            MetricsResult,
            Report,
            Statement,
            UploadFile,
        ):
            db.query(model).delete()
        from app.models import AuditResult, UploadTask

        db.query(AuditResult).delete()
        db.query(UploadTask).delete()
        from app.models import User as _User

        db.query(_User).delete()
        db.commit()


@pytest.fixture()
def auth_headers(clean_db):
    with SessionLocal() as db:
        user = User(
            username=f"tester_{int(time.time() * 1000)}",
            email=f"tester_{int(time.time() * 1000)}@example.com",
            password_hash=get_password_hash("Test@12345"),
            nickname="tester",
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        token = create_access_token({"sub": str(user.id)})
    return {"Authorization": f"Bearer {token}"}


# ============================================================================
# 构造与调用辅助
# ============================================================================

STATEMENT_META = {
    "balance_sheet": ("资产负债表", "期初数", "期末数", build_balance_sheet),
    "income_statement": ("利润表", "上期数", "本期数", build_income_statement),
    "cash_flow_statement": ("现金流量表", "上期数", "本期数", build_cash_flow_statement),
}


def build_statement_file(kind: str, offset: float = 0.0) -> bytes:
    """生成单 Sheet 的报表文件（资产负债表/利润表/现金流量表 各一）。"""
    title, b_header, c_header, builder = STATEMENT_META[kind]
    rows = []
    builder(rows)
    if offset:
        rows = [(name, prev + offset, cur + offset) for name, prev, cur in rows]

    wb = Workbook()
    wb.remove(wb.active)
    _write_sheet(wb, title, title, "2025年度", b_header, c_header, rows)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def build_broken_file() -> bytes:
    """合法的 .xlsx，但没有任何可识别报表结构（无表头、无科目）。"""
    wb = Workbook()
    ws = wb.active
    ws.title = "说明"
    ws["A1"] = "附件说明"
    ws["A2"] = "本文件仅包含文字说明，不包含财务报表数据。"
    ws["A3"] = "请以另外上传的报表为准。"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def create_task(client, headers, name="多文件测试任务") -> int:
    resp = client.post("/api/v1/upload/tasks", params={"task_name": name}, headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["code"] == 0, body
    return body["data"]["task_id"]


def upload(client, headers, task_id, filename, content, mime=None):
    mime = mime or "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return client.post(
        f"/api/v1/upload/tasks/{task_id}/files",
        headers=headers,
        files={"file": (filename, content, mime)},
    )


def get_task(client, headers, task_id) -> dict:
    resp = client.get(f"/api/v1/upload/tasks/{task_id}", headers=headers)
    assert resp.status_code == 200, resp.text
    return resp.json()["data"]


def get_files(client, headers, task_id) -> list:
    resp = client.get(f"/api/v1/upload/tasks/{task_id}/files", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    return data["files"] if isinstance(data, dict) else data


def get_statements(client, headers, task_id) -> list:
    resp = client.get(f"/api/v1/parse/tasks/{task_id}/statements", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    return data.get("statements", [])


def process_and_wait(client, headers, task_id, timeout=180) -> dict:
    resp = client.post(f"/api/v1/upload/tasks/{task_id}/process", headers=headers)
    assert resp.status_code == 200, resp.text
    deadline = time.time() + timeout
    while time.time() < deadline:
        detail = get_task(client, headers, task_id)
        if detail.get("task_status") in ("completed", "failed"):
            return detail
        time.sleep(0.5)
    raise AssertionError(f"任务 {task_id} 在 {timeout}s 内未结束")


def count_rows(model, task_id) -> int:
    with SessionLocal() as db:
        return db.query(model).filter(model.task_id == task_id).count()


def pending_confirmation_blob(client, headers, task_id) -> str:
    """把「待确认」可能出现的两个位置序列化为文本，供断言检索。

    C10：契约未定，以下两处任一命中即可：
      1) GET /upload/tasks/{id} 中的 pending_confirmations 等字段
      2) GET /conflict/tasks/{id}（含 conflict_items 持久化）
    """
    blobs = [json.dumps(get_task(client, headers, task_id), ensure_ascii=False)]

    resp = client.get(f"/api/v1/conflict/tasks/{task_id}", headers=headers)
    if resp.status_code == 200:
        blobs.append(json.dumps(resp.json(), ensure_ascii=False))

    with SessionLocal() as db:
        rows = db.query(ConflictItem).filter(ConflictItem.task_id == task_id).all()
        blobs.append(
            json.dumps(
                [
                    {
                        "conflict_type": r.conflict_type,
                        "description": r.description,
                        "statement_id": r.statement_id,
                        "source_statements": r.source_statements,
                        "source_items_detail": r.source_items_detail,
                        "data_source_info": r.data_source_info,
                    }
                    for r in rows
                ],
                ensure_ascii=False,
            )
        )
    return "\n".join(blobs)


def upload_three_valid(client, headers, task_id) -> dict:
    """上传 BS/IS/CF 三个单表文件，返回 kind -> file_id。"""
    ids = {}
    for kind, filename in (
        ("balance_sheet", "资产负债表_2025.xlsx"),
        ("income_statement", "利润表_2025.xlsx"),
        ("cash_flow_statement", "现金流量表_2025.xlsx"),
    ):
        resp = upload(client, headers, task_id, filename, build_statement_file(kind))
        assert resp.status_code == 200, resp.text
        ids[kind] = resp.json()["data"]["file_id"]
    return ids


# ============================================================================
# T1 三个有效文件：分别解析 + 文件级状态 + file_id 回填
# ============================================================================


def test_t1_three_valid_files_parsed_independently(client, auth_headers):
    task_id = create_task(client, auth_headers)
    ids = upload_three_valid(client, auth_headers, task_id)

    files = get_files(client, auth_headers, task_id)
    assert len(files) == 3, f"期望 3 个文件，实际 {len(files)}"
    assert {f["file_id"] for f in files} == set(ids.values())
    assert all(f["parse_status"] == "pending" for f in files), "上传后应为 pending"

    detail = process_and_wait(client, auth_headers, task_id)
    assert detail["task_status"] == "completed", detail

    # 断言顺序刻意从「最核心缺陷」开始：先暴露只解析了第一个文件
    files = get_files(client, auth_headers, task_id)
    pending = [f for f in files if f["parse_status"] != "parsed"]
    assert not pending, (
        f"3 个文件都应进入解析流程，实际仍有 {len(pending)} 个未解析: "
        f"{[(f['original_filename'], f['parse_status']) for f in pending]}"
    )
    for f in files:
        assert not f.get("parse_error"), f"成功文件不应有 parse_error: {f}"
        assert f.get("sheet_count") in (1, None), f"单表文件 sheet_count 期望 1: {f}"

    statements = get_statements(client, auth_headers, task_id)
    assert len(statements) == 3, (
        f"期望 3 条 Statement（每个文件各 1 条），实际 {len(statements)}："
        f"{[s['statement_type'] for s in statements]}"
    )
    assert {s["statement_type"] for s in statements} == set(STATEMENT_META), (
        f"应覆盖三类报表，实际 {[s['statement_type'] for s in statements]}"
    )
    missing = [s for s in statements if not s.get("file_id")]
    assert not missing, f"C1：Statement 必须回填 file_id，实际缺失 {len(missing)} 条"
    assert {s["file_id"] for s in statements} == set(ids.values()), (
        f"file_id 应与上传文件一一对应，实际 {[s.get('file_id') for s in statements]}"
    )

    assert detail.get("has_file_errors") is False, (
        "C3：全部成功时必须显式返回 has_file_errors=False，"
        f"实际 detail={json.dumps(detail, ensure_ascii=False)[:500]}"
    )


# ============================================================================
# T2 不支持文件：接口 400，任务仍只有 3 个有效文件（回归保护，应通过）
# ============================================================================


def test_t2_unsupported_file_rejected_task_keeps_valid(client, auth_headers):
    task_id = create_task(client, auth_headers)
    ids = upload_three_valid(client, auth_headers, task_id)

    resp = upload(client, auth_headers, task_id, "说明.txt", b"not a report", "text/plain")
    assert resp.status_code == 400, f"不支持格式应返回 400，实际 {resp.status_code}: {resp.text}"
    body = resp.json()
    assert body["code"] != 0, f"错误响应码应为业务错误，实际 {body}"

    files = get_files(client, auth_headers, task_id)
    assert len(files) == 3, f"任务应仍只有 3 个有效文件，实际 {len(files)}"
    assert {f["file_id"] for f in files} == set(ids.values())
    assert all(f["file_type"] != "txt" for f in files)
    with SessionLocal() as db:
        assert db.query(UploadFile).filter(UploadFile.task_id == task_id).count() == 3


# ============================================================================
# T3 单个解析失败文件：失败隔离 + 失败原因可见 + 不产生语句
# ============================================================================


def test_t3_failed_file_isolated_and_visible(client, auth_headers):
    task_id = create_task(client, auth_headers)

    bs = upload(client, auth_headers, task_id, "资产负债表_2025.xlsx", build_statement_file("balance_sheet"))
    broken = upload(client, auth_headers, task_id, "附件说明.xlsx", build_broken_file())
    is_ = upload(client, auth_headers, task_id, "利润表_2025.xlsx", build_statement_file("income_statement"))
    for r in (bs, broken, is_):
        assert r.status_code == 200, r.text
    broken_id = broken.json()["data"]["file_id"]

    detail = process_and_wait(client, auth_headers, task_id)

    assert detail["task_status"] == "completed", (
        f"C3：单文件失败不阻断流程，任务可为 completed，实际 {detail['task_status']}"
    )

    files = {f["file_id"]: f for f in get_files(client, auth_headers, task_id)}
    broken_row = files[broken_id]
    assert broken_row["parse_status"] == "failed", f"失败文件状态应为 failed，实际 {broken_row}"
    assert broken_row.get("parse_error"), f"失败文件必须带 parse_error，实际 {broken_row}"

    ok_rows = [f for fid, f in files.items() if fid != broken_id]
    assert len(ok_rows) == 2
    for f in ok_rows:
        assert f["parse_status"] == "parsed", f"其余文件应继续解析成功: {f}"

    statements = get_statements(client, auth_headers, task_id)
    assert len(statements) == 2, f"失败文件不应产生 Statement，实际 {len(statements)} 条"
    assert all(s.get("file_id") != broken_id for s in statements)
    assert all(s.get("file_id") for s in statements), "成功文件仍须回填 file_id"

    assert detail.get("has_file_errors") is True, (
        "C3：存在失败文件时必须返回 has_file_errors=True，"
        f"实际 detail={json.dumps(detail, ensure_ascii=False)[:500]}"
    )


# ============================================================================
# T4 同类型重复（两份资产负债表，数值不同）：汇总/报告前拦截为待确认
# ============================================================================


def test_t4_duplicate_statement_type_blocked_before_summary(client, auth_headers):
    task_id = create_task(client, auth_headers)

    bs_a = upload(client, auth_headers, task_id, "资产负债表_A.xlsx", build_statement_file("balance_sheet", 0))
    bs_b = upload(client, auth_headers, task_id, "资产负债表_B.xlsx", build_statement_file("balance_sheet", 10_000_000))
    is_ = upload(client, auth_headers, task_id, "利润表_2025.xlsx", build_statement_file("income_statement"))
    for r in (bs_a, bs_b, is_):
        assert r.status_code == 200, r.text
    id_a = bs_a.json()["data"]["file_id"]
    id_b = bs_b.json()["data"]["file_id"]

    process_and_wait(client, auth_headers, task_id)

    # 1) 不得静默取第一个：不能产出指标与报告
    assert count_rows(MetricsResult, task_id) == 0, (
        "C4：同类型报表冲突必须在汇总前拦截，metrics_results 不应有记录"
    )
    assert count_rows(Report, task_id) == 0, (
        "C4：同类型报表冲突必须在报告生成前拦截，reports 不应有记录"
    )

    # 2) 必须返回待确认的文件与原因（C10：两处任一）
    blob = pending_confirmation_blob(client, auth_headers, task_id)
    assert str(id_a) in blob and str(id_b) in blob, (
        "C4：待确认信息中必须同时列出两份冲突文件 id，"
        f"实际待确认内容={blob[:800]}"
    )
    assert any(k in blob for k in ("待确认", "冲突", "重复", "同类型", "duplicate", "conflict")), (
        f"C4：必须给出可读的冲突原因，实际={blob[:800]}"
    )


# ============================================================================
# T5 整任务重跑：按任务清理一次；历史 file_id=NULL 的语句不得重复混入
# ============================================================================


def test_t5_task_rerun_cleans_once_and_drops_legacy_null_file_id(client, auth_headers):
    task_id = create_task(client, auth_headers)
    ids = upload_three_valid(client, auth_headers, task_id)
    process_and_wait(client, auth_headers, task_id)

    first = get_statements(client, auth_headers, task_id)
    assert len(first) == 3, f"首轮应 3 条语句，实际 {len(first)}"

    # 模拟历史数据：一条 file_id 为 NULL 的旧语句
    with SessionLocal() as db:
        db.add(
            Statement(
                task_id=task_id,
                file_id=None,
                statement_type="balance_sheet",
                statement_name="历史资产负债表（file_id 为空）",
                currency_unit="元",
                total_items=0,
            )
        )
        db.commit()
        assert (
            db.query(Statement)
            .filter(Statement.task_id == task_id, Statement.file_id.is_(None))
            .count()
            == 1
        )

    # 第二轮触发：整轮开始前应按任务清理一次旧结果
    process_and_wait(client, auth_headers, task_id)

    after = get_statements(client, auth_headers, task_id)
    assert len(after) == 3, (
        f"重跑后应仍为 3 条（旧结果被清理），实际 {len(after)} 条；"
        f"types={[s['statement_type'] for s in after]}"
    )
    null_rows = [s for s in after if not s.get("file_id")]
    assert not null_rows, f"重跑后不得残留 file_id=NULL 的旧语句，实际 {null_rows}"
    assert {s["file_id"] for s in after} == set(ids.values())


# ============================================================================
# T6 单文件重跑：只清理该文件相关结果，其他文件语句不受影响
# ============================================================================


@pytest.mark.skip(reason="deferred：待 C9 独立设计和验证（本轮不新增/修改 reparse 接口）")
def test_t6_single_file_reparse_only_clears_that_file(client, auth_headers):
    task_id = create_task(client, auth_headers)
    ids = upload_three_valid(client, auth_headers, task_id)
    process_and_wait(client, auth_headers, task_id)

    before = {s["statement_id"]: s for s in get_statements(client, auth_headers, task_id)}

    # C9：单文件重跑接口契约（需确认后实现）——先验证契约存在，再验证清理范围
    resp = client.post(
        f"/api/v1/upload/tasks/{task_id}/files/{ids['balance_sheet']}/reparse",
        headers=auth_headers,
    )
    assert resp.status_code in (200, 202), (
        "C9：缺少单文件重跑接口 POST /upload/tasks/{task_id}/files/{file_id}/reparse，"
        f"实际 {resp.status_code}: {resp.text[:300]}"
    )

    assert len(before) == 3, f"前置：应 3 条语句，实际 {len(before)}"

    bs_statement = next(s for s in before.values() if s["statement_type"] == "balance_sheet")
    others = [s for s in before.values() if s["statement_type"] != "balance_sheet"]

    # 等待该文件重跑结束（沿用 task_status 轮询，宽松处理）
    deadline = time.time() + 120
    while time.time() < deadline:
        detail = get_task(client, auth_headers, task_id)
        if detail.get("task_status") in ("completed", "failed"):
            break
        time.sleep(0.5)

    after = get_statements(client, auth_headers, task_id)
    after_ids = {s["statement_id"] for s in after}
    for other in others:
        assert other["statement_id"] in after_ids, (
            f"单文件重跑不得删除其他文件语句: {other['statement_type']} "
            f"(statement_id={other['statement_id']}) 丢失"
        )

    bs_after = [s for s in after if s["statement_type"] == "balance_sheet"]
    assert len(bs_after) == 1, (
        f"重跑文件的语句应被替换而非累加，实际 {len(bs_after)} 条：{bs_after}"
    )
    assert bs_after[0]["file_id"] == ids["balance_sheet"]
    assert bs_after[0]["statement_id"] != bs_statement["statement_id"], (
        "期望该文件语句被重新生成（statement_id 变化），实际未重建"
    )
    assert len(after) == 3, f"整体仍应为 3 条，实际 {len(after)}"
