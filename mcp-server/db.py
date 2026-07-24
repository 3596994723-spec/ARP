"""
审报通 MCP Server - 数据库连接模块

提供 SQLite 数据库连接和通用查询接口，
用于从项目数据库读取真实财务数据。

注意：所有返回数据的字段名已与前端/Agent期望的格式对齐。
"""

import logging
import os
import sqlite3
from typing import Optional, List, Dict, Any, Tuple

logger = logging.getLogger(__name__)


def get_db_path() -> str:
    """
    获取数据库文件路径
    
    优先级：
    1. 环境变量 DATABASE_PATH
    2. 默认路径 ../../backend/data/shenbaotong.db
    """
    db_path = os.environ.get("DATABASE_PATH", "")
    if db_path and os.path.exists(db_path):
        return db_path
    
    # 默认路径（相对于 mcp-server 目录）
    default_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "backend",
        "data",
        "shenbaotong.db"
    )
    return default_path


def get_db_connection() -> sqlite3.Connection:
    """
    获取数据库连接
    
    Returns:
        SQLite 数据库连接对象，行格式为 dict
    """
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def query_one(query: str, params: Optional[Tuple] = None) -> Optional[Dict[str, Any]]:
    """
    查询单行数据
    
    Args:
        query: SQL 查询语句
        params: 查询参数元组
    
    Returns:
        单行数据字典，无结果时返回 None
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def query_all(query: str, params: Optional[Tuple] = None) -> List[Dict[str, Any]]:
    """
    查询多行数据
    
    Args:
        query: SQL 查询语句
        params: 查询参数元组
    
    Returns:
        数据字典列表
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def execute(query: str, params: Optional[Tuple] = None) -> int:
    """
    执行写操作（INSERT/UPDATE/DELETE）
    
    Args:
        query: SQL 语句
        params: 参数元组
    
    Returns:
        受影响的行数
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()


# ============ 业务查询函数 ============

def get_task_by_id(task_id: int) -> Optional[Dict[str, Any]]:
    """根据ID获取上传任务"""
    row = query_one(
        "SELECT * FROM upload_tasks WHERE id = ? AND is_deleted = 0",
        (task_id,)
    )
    if row:
        # 字段名转换：保持与前端期望一致
        return {
            "task_id": row.get("id"),
            "task_name": row.get("task_name", ""),
            "task_no": row.get("task_no", ""),
            "company_name": row.get("company_name", ""),
            "report_period": row.get("report_period", ""),
            "task_status": row.get("task_status", "pending"),
            "status": row.get("task_status", "pending"),
            "progress_percent": row.get("progress_percent", 0),
            "current_stage": row.get("current_stage", "pending"),
            "file_count": row.get("file_count", 0),
            "created_at": row.get("created_at", ""),
            "updated_at": row.get("updated_at", ""),
        }
    return None


def get_metrics_by_task(task_id: int, category: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    获取任务的财务指标
    
    Args:
        task_id: 任务ID
        category: 指标类别，None 表示全部
    
    Returns:
        指标列表，字段名已与Agent/前端期望对齐
    """
    query = """
        SELECT id, metric_code, metric_name, metric_category, metric_value,
               metric_unit, display_value, previous_value, yoy_change,
               industry_avg, evaluation_level, evaluation_text,
               formula_desc, is_key_metric, calculation_order
        FROM metrics_results
        WHERE task_id = ?
    """
    params = [task_id]
    
    if category:
        # 兼容两种字段名
        query += " AND (metric_category = ? OR metric_category = ?)"
        params.append(category)
        params.append(_get_category_english(category))
    
    query += " ORDER BY calculation_order, id"
    rows = query_all(query, tuple(params))
    
    # 字段名转换：与前端/Agent期望的格式对齐
    result = []
    for row in rows:
        result.append({
            "metric_id": row.get("id"),
            "metric_code": row.get("metric_code", ""),
            "metric_name": row.get("metric_name", ""),
            "category": row.get("metric_category", ""),
            "metric_category": row.get("metric_category", ""),
            "metric_category_key": _get_category_key(row.get("metric_category", "")),
            "metric_value": row.get("metric_value", 0),
            "value": row.get("metric_value", 0),
            "metric_unit": row.get("metric_unit", ""),
            "unit": row.get("metric_unit", ""),
            "display_value": row.get("display_value") or _format_value(row.get("metric_value"), row.get("metric_unit")),
            "previous_value": row.get("previous_value"),
            "yoy_change": row.get("yoy_change"),
            "trend": row.get("yoy_change"),
            "trend_direction": _get_trend_direction(row.get("yoy_change")),
            "industry_avg": row.get("industry_avg"),
            "health_status": row.get("evaluation_level", "unknown"),
            "health_score": _calc_health_score(row.get("evaluation_level", "unknown")),
            "evaluation": row.get("evaluation_level", "unknown"),
            "evaluation_text": row.get("evaluation_text", ""),
            "formula_desc": row.get("formula_desc", ""),
            "is_key_metric": row.get("is_key_metric", False),
        })
    
    return result


def get_conflicts_by_task(task_id: int) -> List[Dict[str, Any]]:
    """获取任务的勾稽冲突列表"""
    rows = query_all(
        """
        SELECT id, conflict_type, severity_level, subject_name,
               expected_value, actual_value, deviation_rate,
               description, is_resolved, resolution_note
        FROM conflict_items
        WHERE task_id = ? AND is_deleted = 0
        ORDER BY 
            CASE severity_level 
                WHEN 'severe' THEN 1 
                WHEN 'high' THEN 1
                WHEN 'medium' THEN 2 
                WHEN 'mild' THEN 3 
                WHEN 'low' THEN 3
                ELSE 4 
            END,
            id
        """,
        (task_id,)
    )
    
    # 字段名转换
    result = []
    for row in rows:
        severity = row.get("severity_level", "medium")
        # 统一 severity 字段名（兼容 high/medium/low 和 severe/medium/mild）
        if severity == "severe":
            severity = "high"
        elif severity == "mild":
            severity = "low"
            
        result.append({
            "conflict_id": row.get("id"),
            "id": row.get("id"),
            "conflict_type": row.get("conflict_type", ""),
            "conflict_type_name": _get_conflict_type_name(row.get("conflict_type", "")),
            "severity": severity,
            "severity_level": row.get("severity_level", ""),
            "subject_name": row.get("subject_name", ""),
            "metric_name": row.get("subject_name", ""),
            "expected_value": row.get("expected_value"),
            "actual_value": row.get("actual_value"),
            "value_a": row.get("expected_value"),
            "value_b": row.get("actual_value"),
            "difference": abs((row.get("actual_value") or 0) - (row.get("expected_value") or 0)),
            "difference_display": _format_number(abs((row.get("actual_value") or 0) - (row.get("expected_value") or 0))),
            "deviation_rate": row.get("deviation_rate"),
            "deviation_ratio": row.get("deviation_rate"),
            "description": row.get("description", ""),
            "is_resolved": row.get("is_resolved", False),
            "status": "resolved" if row.get("is_resolved") else "pending",
            "resolution_note": row.get("resolution_note", ""),
        })
    
    return result


def get_report_by_task(task_id: int) -> Optional[Dict[str, Any]]:
    """获取任务的报告"""
    import json as _json
    row = query_one(
        """
        SELECT id, task_id, report_no, report_title, report_version,
               report_type, file_path, file_size, file_format,
               total_words, total_citations, generation_status,
               is_llm_polished, llm_model_used, quality_score,
               report_summary, content_markdown, chapters_json,
               generated_at, downloaded_count
        FROM reports
        WHERE task_id = ? AND is_deleted = 0
        ORDER BY created_at DESC
        LIMIT 1
        """,
        (task_id,)
    )
    
    if row:
        # 解析 chapters JSON
        chapters = []
        chapters_json_str = row.get("chapters_json")
        if chapters_json_str:
            try:
                chapters = _json.loads(chapters_json_str)
            except Exception:
                chapters = []

        return {
            "report_id": row.get("id"),
            "id": row.get("id"),
            "task_id": row.get("task_id"),
            "report_no": row.get("report_no", ""),
            "report_title": row.get("report_title", ""),
            "title": row.get("report_title", ""),
            "report_version": row.get("report_version", 1),
            "report_type": row.get("report_type", "standard"),
            "report_type_name": _get_report_type_name(row.get("report_type", "standard")),
            "file_path": row.get("file_path", ""),
            "file_size": row.get("file_size", 0),
            "file_format": row.get("file_format", "docx"),
            "word_count": row.get("total_words", 0),
            "total_words": row.get("total_words", 0),
            "total_citations": row.get("total_citations", 0),
            "status": row.get("generation_status", "completed"),
            "generation_status": row.get("generation_status", "completed"),
            "report_status": row.get("generation_status", "completed"),
            "is_llm_polished": row.get("is_llm_polished", False),
            "llm_model_used": row.get("llm_model_used", ""),
            "quality_score": row.get("quality_score"),
            "report_summary": row.get("report_summary", ""),
            "summary": row.get("report_summary", ""),
            "content_markdown": row.get("content_markdown", ""),
            "content": row.get("content_markdown", ""),
            "chapters_json": chapters_json_str,
            "chapters": chapters,
            "generated_at": row.get("generated_at", ""),
            "downloaded_count": row.get("downloaded_count", 0),
            "preview_url": f"/api/v1/report/{row.get('id')}/preview",
            "download_url": f"/api/v1/report/{row.get('id')}/download",
        }
    return None


def get_audit_results_by_task(task_id: int) -> List[Dict[str, Any]]:
    """获取任务的勾稽校验结果"""
    rows = query_all(
        """
        SELECT id, rule_code, rule_name, rule_category, check_status,
               severity_level, expected_value, actual_value,
               deviation_amount, deviation_rate, threshold_value,
               check_formula, is_blocking, analysis_conclusion,
               suggestion, related_items, checked_at
        FROM audit_results
        WHERE task_id = ?
        ORDER BY rule_code
        """,
        (task_id,)
    )
    
    # 字段名转换
    result = []
    for row in rows:
        status = row.get("check_status", "pending")
        severity = row.get("severity_level", "medium")
        if severity == "severe":
            severity = "high"
        elif severity == "mild":
            severity = "low"
            
        result.append({
            "audit_id": row.get("id"),
            "id": row.get("id"),
            "check_code": row.get("rule_code", ""),
            "rule_code": row.get("rule_code", ""),
            "check_name": row.get("rule_name", ""),
            "rule_name": row.get("rule_name", ""),
            "check_description": row.get("analysis_conclusion", ""),
            "status": status,
            "check_status": status,
            "severity": severity,
            "severity_level": row.get("severity_level", ""),
            "expected_value": row.get("expected_value"),
            "actual_value": row.get("actual_value"),
            "difference": row.get("deviation_amount"),
            "difference_display": _format_number(row.get("deviation_amount") or 0),
            "deviation_amount": row.get("deviation_amount"),
            "deviation_rate": row.get("deviation_rate"),
            "difference_ratio": row.get("deviation_rate"),
            "threshold_value": row.get("threshold_value"),
            "check_formula": row.get("check_formula", ""),
            "is_blocking": row.get("is_blocking", False),
            "message": row.get("analysis_conclusion", ""),
            "analysis_conclusion": row.get("analysis_conclusion", ""),
            "suggestion": row.get("suggestion", ""),
            "related_items": row.get("related_items", []),
            "checked_at": row.get("checked_at", ""),
        })
    
    return result


# ============ 辅助函数 ============

def _get_category_english(category: str) -> str:
    """将中文类别名转换为英文key"""
    mapping = {
        "偿债能力": "solvency",
        "盈利能力": "profitability",
        "营运能力": "operation",
        "营运效率": "operation",
        "成长能力": "growth",
        "发展能力": "growth",
        "现金流": "cashflow",
        "现金流量": "cashflow",
        "债务结构": "debt",
        "负债结构": "debt",
    }
    return mapping.get(category, category.lower())


def _get_category_key(category: str) -> str:
    """获取类别的英文key"""
    # 如果已经是英文，直接返回
    english_keys = ["solvency", "profitability", "operation", "growth", "cashflow", "debt"]
    if category.lower() in english_keys:
        return category.lower()
    return _get_category_english(category)


def _get_trend_direction(yoy_change: Optional[float]) -> str:
    """根据同比变化判断趋势方向"""
    if yoy_change is None:
        return "flat"
    if yoy_change > 0:
        return "up"
    elif yoy_change < 0:
        return "down"
    return "flat"


def _calc_health_score(evaluation: str) -> int:
    """根据评价等级计算健康度分数（0-100）"""
    mapping = {
        "excellent": 95,
        "优秀": 95,
        "good": 80,
        "良好": 80,
        "normal": 65,
        "一般": 65,
        "warning": 50,
        "警告": 50,
        "danger": 30,
        "危险": 30,
        "poor": 30,
        "较差": 30,
        "unknown": 0,
        "未知": 0,
    }
    return mapping.get(evaluation, 60)


def _get_conflict_type_name(conflict_type: str) -> str:
    """获取冲突类型的中文名称"""
    mapping = {
        "identity": "恒等式校验失败",
        "arithmetic": "算术勾稽错误",
        "cross_table": "跨表勾稽不一致",
        "opening": "期初数不一致",
        "supplementary": "补充资料不符",
    }
    return mapping.get(conflict_type, conflict_type)


def _get_report_type_name(report_type: str) -> str:
    """获取报告类型的中文名称"""
    mapping = {
        "standard": "标准报告",
        "detailed": "详细报告",
        "brief": "简版报告",
    }
    return mapping.get(report_type, report_type)


def _format_value(value: Optional[float], unit: Optional[str]) -> str:
    """格式化指标值显示"""
    if value is None:
        return "-"
    if unit == "%" or unit == "percent":
        return f"{value:.2f}%"
    if unit == "倍":
        return f"{value:.2f}"
    if unit == "次":
        return f"{value:.2f}"
    if unit == "天":
        return f"{value:.1f}"
    return f"{value:,.2f}"


def _format_number(value: float) -> str:
    """格式化数字显示（千分位）"""
    try:
        return f"{value:,.2f}"
    except (TypeError, ValueError):
        return str(value)


# ============ 写入函数 ============

def execute_transaction(operations: List[Tuple[str, Tuple]]) -> bool:
    """
    在一个事务中执行多条SQL写操作，全部成功则commit，失败则rollback

    Args:
        operations: [(sql1, params1), (sql2, params2), ...]

    Returns:
        是否全部成功
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        for sql, params in operations:
            if params:
                cursor.execute(sql, params)
            else:
                cursor.execute(sql)
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        logger.error(f"事务执行失败: {e}")
        return False
    finally:
        conn.close()


def create_task(
    task_name: str = "财务报表解析任务",
    company_name: Optional[str] = None,
    report_period: Optional[str] = None,
) -> Optional[int]:
    """
    创建上传任务记录

    Args:
        task_name: 任务名称
        company_name: 公司名称
        report_period: 报告期间

    Returns:
        新任务的ID，失败返回None
    """
    from datetime import datetime
    import uuid

    task_no = f"TASK{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:4].upper()}"
    now = datetime.now().isoformat()

    sql = """
        INSERT INTO upload_tasks
        (task_no, task_name, company_name, report_period, task_status,
         current_stage, progress_percent, is_deleted,
         created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
    """
    params = (
        task_no, task_name, company_name, report_period,
        "processing", "parsing", 5.0, now, now
    )

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()
        task_id = cursor.lastrowid
        return task_id
    except Exception as e:
        conn.rollback()
        logger.error(f"创建任务失败: {e}")
        return None
    finally:
        conn.close()


def update_task_status(
    task_id: int,
    stage: str,
    progress: float,
    status: str = "processing",
    error_message: Optional[str] = None,
) -> bool:
    """
    更新任务状态、阶段和进度

    Args:
        task_id: 任务ID
        stage: 当前阶段
        progress: 进度百分比 0-100
        status: 任务状态 pending/processing/completed/failed
        error_message: 错误信息（失败时）

    Returns:
        是否成功
    """
    from datetime import datetime
    now = datetime.now().isoformat()

    if error_message:
        sql = """
            UPDATE upload_tasks
            SET current_stage = ?, progress_percent = ?, task_status = ?,
                error_message = ?, updated_at = ?
            WHERE id = ?
        """
        params = (stage, progress, status, error_message, now, task_id)
    else:
        sql = """
            UPDATE upload_tasks
            SET current_stage = ?, progress_percent = ?, task_status = ?,
                updated_at = ?
            WHERE id = ?
        """
        params = (stage, progress, status, now, task_id)

    try:
        rows = execute(sql, params)
        return rows > 0
    except Exception as e:
        logger.error(f"更新任务状态失败: {e}")
        return False


def save_parse_result(task_id: int, parse_result: Any) -> Dict[str, Any]:
    """
    将解析结果写入 statements 和 financial_items 表

    Args:
        task_id: 任务ID
        parse_result: FinanceParser 返回的 ParseResult 对象

    Returns:
        {"success": bool, "statements_count": int, "items_count": int, "error": str}
    """
    from datetime import datetime
    now = datetime.now().isoformat()

    result = {
        "success": False,
        "statements_count": 0,
        "items_count": 0,
        "error": "",
    }

    if not parse_result or not parse_result.success:
        result["error"] = parse_result.error_message if parse_result else "解析结果为空"
        return result

    statements = parse_result.statements
    if not statements:
        result["error"] = "没有解析到任何报表"
        return result

    conn = get_db_connection()
    try:
        cursor = conn.cursor()

        # 先清理该 task_id 已有的解析数据（幂等性）
        cursor.execute(
            "DELETE FROM financial_items WHERE task_id = ? AND is_deleted = 0",
            (task_id,)
        )
        cursor.execute(
            "DELETE FROM statements WHERE task_id = ? AND is_deleted = 0",
            (task_id,)
        )

        total_items = 0

        for stmt in statements:
            # 插入 statement 记录
            stmt_sql = """
                INSERT INTO statements
                (task_id, statement_type, statement_name, sheet_name,
                 currency_unit, data_start_row, data_end_row,
                 total_items, parse_remark, is_deleted, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
            """
            stmt_params = (
                task_id,
                stmt.statement_type,
                stmt.statement_name,
                stmt.sheet_name,
                getattr(stmt, 'currency_unit', '元'),
                getattr(stmt, 'data_start_row', None),
                getattr(stmt, 'data_end_row', None),
                stmt.total_items,
                f"解析置信度: {stmt.parse_confidence:.2f}",
                now, now,
            )
            cursor.execute(stmt_sql, stmt_params)
            statement_id = cursor.lastrowid

            # 插入 financial_items（current 期）
            for item in stmt.items:
                # current 期数值
                if item.value is not None:
                    item_sql = """
                        INSERT INTO financial_items
                        (statement_id, task_id, subject_code, subject_name_raw,
                         subject_name_std, original_value, normalized_value,
                         period_value, row_number, col_number, cell_address,
                         mapping_source, mapping_confidence, is_calculated,
                         is_deleted, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?)
                    """
                    item_params = (
                        statement_id, task_id,
                        item.subject_code,
                        item.subject_name_raw,
                        item.subject_name,
                        item.value,
                        item.value,  # normalized_value 暂与 original_value 相同
                        "current",
                        getattr(item, 'row', None),
                        getattr(item, 'col', None),
                        getattr(item, 'cell_address', ''),
                        "auto",
                        item.confidence,
                        now, now,
                    )
                    cursor.execute(item_sql, item_params)
                    total_items += 1

                # previous 期数值（如果有）
                if getattr(item, 'previous_value', None) is not None:
                    item_sql = """
                        INSERT INTO financial_items
                        (statement_id, task_id, subject_code, subject_name_raw,
                         subject_name_std, original_value, normalized_value,
                         period_value, row_number, col_number, cell_address,
                         mapping_source, mapping_confidence, is_calculated,
                         is_deleted, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?)
                    """
                    prev_col = getattr(stmt, 'prev_value_col', None)
                    item_params = (
                        statement_id, task_id,
                        item.subject_code,
                        item.subject_name_raw,
                        item.subject_name,
                        item.previous_value,
                        item.previous_value,
                        "previous",
                        getattr(item, 'row', None),
                        prev_col,
                        getattr(item, 'cell_address', ''),
                        "auto",
                        item.confidence,
                        now, now,
                    )
                    cursor.execute(item_sql, item_params)
                    total_items += 1

        conn.commit()
        result["success"] = True
        result["statements_count"] = len(statements)
        result["items_count"] = total_items

    except Exception as e:
        conn.rollback()
        result["error"] = str(e)
        logger.error(f"保存解析结果失败: {e}")
    finally:
        conn.close()

    return result


# ============ 指标计算相关函数 ============

def get_statements_data(task_id: int) -> List[Dict[str, Any]]:
    """
    从数据库读取指定任务的报表数据，返回原始字典列表（用于重建 ParsedStatement）

    Args:
        task_id: 任务ID

    Returns:
        报表列表，每个报表包含 statement_type/statement_name/sheet_name/items
        items 中每个 item 包含 subject_name/subject_code/value/previous_value/confidence/cell_address/row/col
    """
    # 读取 statements
    stmts = query_all(
        "SELECT id, statement_type, statement_name, sheet_name, currency_unit, total_items "
        "FROM statements WHERE task_id = ? AND is_deleted = 0 ORDER BY id",
        (task_id,)
    )
    if not stmts:
        return []

    result = []
    for stmt_row in stmts:
        stmt_id = stmt_row["id"]
        # 读取该报表的所有科目
        items_raw = query_all(
            "SELECT subject_code, subject_name_raw, subject_name_std, original_value, "
            "                   period_value, row_number, col_number, cell_address, mapping_confidence "
            "FROM financial_items "
            "WHERE statement_id = ? AND is_deleted = 0 "
            "ORDER BY row_number, col_number",
            (stmt_id,)
        )

        # 按 subject_name_std 分组，合并 current 和 previous 值
        items_dict: Dict[str, Dict[str, Any]] = {}
        for item_row in items_raw:
            std_name = item_row["subject_name_std"]
            if std_name not in items_dict:
                items_dict[std_name] = {
                    "subject_name": std_name,
                    "subject_name_raw": item_row["subject_name_raw"],
                    "subject_code": item_row["subject_code"],
                    "value": None,
                    "previous_value": None,
                    "confidence": item_row["mapping_confidence"],
                    "cell_address": item_row["cell_address"],
                    "row": item_row["row_number"],
                    "col": item_row["col_number"],
                }
            if item_row["period_value"] == "current":
                items_dict[std_name]["value"] = item_row["original_value"]
            elif item_row["period_value"] == "previous":
                items_dict[std_name]["previous_value"] = item_row["original_value"]

        # 转为列表，按 row 排序
        items_list = sorted(items_dict.values(), key=lambda x: (x.get("row") or 0, x.get("col") or 0))

        result.append({
            "statement_id": stmt_id,
            "statement_type": stmt_row["statement_type"],
            "statement_name": stmt_row["statement_name"],
            "sheet_name": stmt_row["sheet_name"],
            "currency_unit": stmt_row["currency_unit"],
            "total_items": stmt_row["total_items"],
            "items": items_list,
        })

    return result


def save_metrics_results(task_id: int, metrics: List[Any]) -> Dict[str, Any]:
    """
    将指标计算结果写入 metrics_results 表

    Args:
        task_id: 任务ID
        metrics: CalculatedMetric 对象列表

    Returns:
        {"success": bool, "count": int, "error": str}
    """
    from datetime import datetime
    now = datetime.now().isoformat()

    result = {"success": False, "count": 0, "error": ""}

    if not metrics:
        result["error"] = "指标列表为空"
        return result

    conn = get_db_connection()
    try:
        cursor = conn.cursor()

        # 先清理已有的指标数据（幂等性）
        cursor.execute(
            "UPDATE metrics_results SET is_deleted = 1 WHERE task_id = ?",
            (task_id,)
        )

        count = 0
        for m in metrics:
            # 提取字段值（兼容 CalculatedMetric 对象和字典）
            if hasattr(m, 'metric_code'):
                code = m.metric_code
                name = m.metric_name
                category = m.metric_category
                value = m.metric_value
                unit = m.metric_unit
                prev_value = getattr(m, 'previous_value', None)
                yoy = getattr(m, 'yoy_change', None)
                score = getattr(m, 'health_score', None)
                status = getattr(m, 'health_status', 'unknown')
                formula = getattr(m, 'calculation_formula', '')
                is_key = getattr(m, 'is_key_metric', False)
                order = getattr(m, 'calculation_order', 0)
                error_msg = getattr(m, 'error_message', None)
            else:
                code = m.get("metric_code", "")
                name = m.get("metric_name", "")
                category = m.get("metric_category", "")
                value = m.get("metric_value")
                unit = m.get("metric_unit", "")
                prev_value = m.get("previous_value")
                yoy = m.get("yoy_change")
                score = m.get("health_score")
                status = m.get("health_status", "unknown")
                formula = m.get("calculation_formula", "")
                is_key = m.get("is_key_metric", False)
                order = m.get("calculation_order", 0)
                error_msg = m.get("error_message")

            # 格式化显示值
            display_value = _format_value(value, unit) if value is not None else None

            # 计算状态
            calc_status = "failed" if error_msg else "success"

            # evaluation_text
            eval_text = ""
            if error_msg:
                eval_text = error_msg
            elif score is not None:
                if status in ("excellent", "good"):
                    eval_text = f"表现{ '优秀' if status == 'excellent' else '良好' }"
                elif status == "normal":
                    eval_text = "表现一般"
                elif status == "warning":
                    eval_text = "需要关注"
                elif status in ("poor", "danger"):
                    eval_text = "存在风险"

            # evaluation_level: 将 health_status 映射到 evaluation_level
            evaluation_level = status if status else "unknown"

            sql = """
                INSERT INTO metrics_results
                (task_id, metric_code, metric_name, metric_category, metric_value,
                 metric_unit, display_value, previous_value, yoy_change,
                 evaluation_level, evaluation_text, formula_desc,
                 calculation_status, calc_error_msg, calculation_order,
                 is_key_metric, is_deleted, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
            """
            params = (
                task_id, code, name, category, value,
                unit, display_value, prev_value, yoy,
                evaluation_level, eval_text, formula,
                calc_status, error_msg, order,
                1 if is_key else 0,
                now, now,
            )
            cursor.execute(sql, params)
            count += 1

        conn.commit()
        result["success"] = True
        result["count"] = count

    except Exception as e:
        conn.rollback()
        result["error"] = str(e)
        logger.error(f"保存指标结果失败: {e}")
    finally:
        conn.close()

    return result


# ============ 勾稽校验相关函数 ============

def save_audit_results(task_id: int, audit_result: Any) -> Dict[str, Any]:
    """
    将勾稽校验结果写入 audit_results 和 conflict_items 表

    Args:
        task_id: 任务ID
        audit_result: ArticulationChecker 返回的 ArticulationResult 对象

    Returns:
        {"success": bool, "total_checked": int, "passed": int, "failed": int, "warning": int, "error": str}
    """
    from datetime import datetime
    import json
    now = datetime.now().isoformat()

    result = {
        "success": False,
        "total_checked": 0,
        "passed": 0,
        "warning": 0,
        "failed": 0,
        "error": ""
    }

    if not audit_result:
        result["error"] = "校验结果为空"
        return result

    checks = getattr(audit_result, 'checks', [])
    if not checks:
        result["error"] = "没有校验结果"
        return result

    conn = get_db_connection()
    try:
        cursor = conn.cursor()

        # 幂等性：软删除该 task_id 已有校验数据
        cursor.execute("UPDATE audit_results SET is_deleted = 1 WHERE task_id = ?", (task_id,))
        cursor.execute("UPDATE conflict_items SET is_deleted = 1 WHERE task_id = ?", (task_id,))

        passed = 0
        warning = 0
        failed = 0

        for check in checks:
            # 提取字段（兼容对象和字典）
            if hasattr(check, 'check_code'):
                code = check.check_code
                name = check.check_name
                category = check.check_category
                status = check.status
                severity = check.severity
                expected = check.expected_value
                actual = check.actual_value
                diff = check.difference
                diff_ratio = check.difference_ratio
                threshold = check.threshold_value
                formula = check.check_formula
                blocking = check.is_blocking
                msg = check.message
                items_a = check.source_items_a
                items_b = check.source_items_b
                suggestion = check.suggestion
            else:
                code = check.get("check_code", "")
                name = check.get("check_name", "")
                category = check.get("check_category", "")
                status = check.get("status", "pending")
                severity = check.get("severity", "medium")
                expected = check.get("expected_value")
                actual = check.get("actual_value")
                diff = check.get("difference")
                diff_ratio = check.get("difference_ratio")
                threshold = check.get("threshold_value")
                formula = check.get("check_formula", "")
                blocking = check.get("is_blocking", False)
                msg = check.get("message", "")
                items_a = check.get("source_items_a", [])
                items_b = check.get("source_items_b", [])
                suggestion = check.get("suggestion", "")

            # 统计
            if status == "passed":
                passed += 1
            elif status == "warning":
                warning += 1
            elif status == "failed":
                failed += 1

            # 关联科目
            related_items = list(items_a) + list(items_b) if items_a or items_b else []

            # severity 映射：checker 返回 high/medium/low，DB 使用 high/medium/low
            severity_db = severity if severity in ("high", "medium", "low") else "medium"

            sql = """
                INSERT INTO audit_results
                (task_id, rule_code, rule_name, rule_category, check_status,
                 severity_level, expected_value, actual_value, deviation_amount,
                 deviation_rate, threshold_value, check_formula, is_blocking,
                 analysis_conclusion, suggestion, related_items, checked_at,
                 is_deleted, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
            """
            params = (
                task_id, code, name, category, status,
                severity_db, expected, actual, diff,
                diff_ratio, threshold, formula, 1 if blocking else 0,
                msg, suggestion,
                json.dumps(related_items, ensure_ascii=False) if related_items else None,
                now, now, now,
            )
            cursor.execute(sql, params)

            # 对于 failed/warning 的校验，同时写入 conflict_items
            if status in ("failed", "warning"):
                conflict_type = category if category else "other"
                subject = related_items[0] if related_items else ""
                conf_sql = """
                    INSERT INTO conflict_items
                    (task_id, conflict_type, severity_level, subject_name,
                     expected_value, actual_value, deviation_rate, description,
                     is_resolved, is_deleted, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?)
                """
                conf_params = (
                    task_id, conflict_type, severity_db, subject,
                    expected, actual, diff_ratio, msg,
                    now, now,
                )
                cursor.execute(conf_sql, conf_params)

        conn.commit()
        result["success"] = True
        result["total_checked"] = len(checks)
        result["passed"] = passed
        result["warning"] = warning
        result["failed"] = failed

    except Exception as e:
        conn.rollback()
        result["error"] = str(e)
        logger.error(f"保存校验结果失败: {e}")
    finally:
        conn.close()

    return result


# ============ 报告生成相关函数 ============

def save_report_result(task_id: int, report: Any, content_markdown: str, chapters_json: str = "") -> Dict[str, Any]:
    """
    将生成的报告保存到 reports 表

    Args:
        task_id: 任务ID
        report: GeneratedReport 对象
        content_markdown: 序列化后的 Markdown 文本内容
        chapters_json: 结构化章节的 JSON 字符串

    Returns:
        {"success": bool, "report_id": int, "error": str}
    """
    from datetime import datetime
    now = datetime.now().isoformat()

    result = {"success": False, "report_id": None, "error": ""}

    if not report:
        result["error"] = "报告对象为空"
        return result

    conn = get_db_connection()
    try:
        cursor = conn.cursor()

        # 幂等性：软删除已有报告
        cursor.execute("UPDATE reports SET is_deleted = 1 WHERE task_id = ?", (task_id,))

        if hasattr(report, 'report_no'):
            report_no = report.report_no
            report_title = report.report_title
            report_type = report.report_type
            total_words = report.total_words
            total_citations = report.total_citations
            quality_score = report.quality_score
            summary = report.summary
        else:
            report_no = report.get("report_no", "")
            report_title = report.get("report_title", "")
            report_type = report.get("report_type", "standard")
            total_words = report.get("total_words", 0)
            total_citations = report.get("total_citations", 0)
            quality_score = report.get("quality_score", 0)
            summary = report.get("summary", "")

        sql = """
            INSERT INTO reports
            (task_id, report_no, report_title, report_version, report_type,
             file_path, file_size, file_format, total_words, total_citations,
             generation_status, is_llm_polished, quality_score, report_summary,
             content_markdown, chapters_json,
             generated_at, downloaded_count, is_deleted, created_at, updated_at)
            VALUES (?, ?, ?, 1, ?, NULL, NULL, 'markdown', ?, ?, 'completed', 0, ?, ?, ?, ?, ?, 0, 0, ?, ?)
        """
        params = (
            task_id, report_no, report_title, report_type,
            total_words, total_citations,
            quality_score, summary,
            content_markdown, chapters_json,
            now, now, now,
        )
        cursor.execute(sql, params)
        report_id = cursor.lastrowid

        conn.commit()
        result["success"] = True
        result["report_id"] = report_id

    except Exception as e:
        conn.rollback()
        result["error"] = str(e)
        logger.error(f"保存报告失败: {e}")
    finally:
        conn.close()

    return result
