import json
from datetime import datetime, timedelta
import bcrypt
from app.database import Base, engine, SessionLocal
from app.models import (
    User, UploadTask, UploadFile, Statement, FinancialItem,
    MetricsResult, AuditResult, ConflictItem, Report, Citation,
    Conversation, ChatMessage, RiskReport, RiskCategory, RiskItem
)
from app.config import settings

def get_password_hash(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')


def _migrate_user_columns():
    """为已存在的 users 表添加新增列（SQLite 兼容的增量迁移）"""
    from sqlalchemy import text
    from app.database import engine

    new_columns = [
        ("company", "VARCHAR(100)"),
        ("role", "VARCHAR(20) DEFAULT 'user'"),
        ("avatar_url", "VARCHAR(255)"),
        ("last_login_at", "DATETIME"),
    ]

    with engine.connect() as conn:
        # 获取现有列名
        result = conn.execute(text("PRAGMA table_info(users)"))
        cols_info = result.fetchall()
        existing_cols = {row[1]: row for row in cols_info}

        for col_name, col_def in new_columns:
            if col_name not in existing_cols:
                try:
                    conn.execute(text(f"ALTER TABLE users ADD COLUMN {col_name} {col_def}"))
                    conn.commit()
                    print(f"  迁移：已添加 users.{col_name} 列")
                except Exception as e:
                    print(f"  迁移：添加 users.{col_name} 失败: {e}")

        # 迁移：确保 email 字段非空（处理历史数据中 email 为 NULL 的情况）
        email_col = existing_cols.get("email")
        if email_col:
            # 检查是否有 email 为 NULL 的记录
            result = conn.execute(text("SELECT COUNT(*) FROM users WHERE email IS NULL OR email = ''"))
            null_count = result.scalar()
            if null_count and null_count > 0:
                print(f"  迁移：发现 {null_count} 条邮箱为空的用户记录，正在修复...")
                # 为没有邮箱的用户生成占位邮箱（基于用户名，小写，避免与真实邮箱冲突）
                # 占位邮箱格式：{username}@placeholder.local
                # 注意：占位邮箱仅用于历史数据迁移，新注册用户必须使用真实邮箱
                conn.execute(text("""
                    UPDATE users 
                    SET email = LOWER(username) || '@placeholder.local' 
                    WHERE email IS NULL OR email = ''
                """))
                conn.commit()
                print(f"  迁移：已为邮箱为空的用户生成占位邮箱")
                print(f"  提示：占位邮箱用户无法通过邮箱找回密码，建议用户在个人资料中补充真实邮箱")


def _migrate_conversation_columns():
    """为已存在的 conversations 表添加新增列（SQLite 兼容的增量迁移）"""
    from sqlalchemy import text
    from app.database import engine

    new_columns = [
        ("is_pinned", "BOOLEAN DEFAULT 0 NOT NULL"),
    ]

    with engine.connect() as conn:
        # 获取现有列名
        result = conn.execute(text("PRAGMA table_info(conversations)"))
        existing_cols = {row[1] for row in result.fetchall()}

        for col_name, col_def in new_columns:
            if col_name not in existing_cols:
                try:
                    conn.execute(text(f"ALTER TABLE conversations ADD COLUMN {col_name} {col_def}"))
                    conn.commit()
                    print(f"  迁移：已添加 conversations.{col_name} 列")
                except Exception as e:
                    print(f"  迁移：添加 conversations.{col_name} 失败: {e}")


def _init_knowledge_base_seed():
    """初始化知识库种子语料（全新环境开箱即用，增量环境补齐系统条目）

    策略：
    1. 若知识库文件不存在 -> 写入完整种子语料
    2. 若知识库已存在但系统级条目（created_by=system）不足 -> 补齐缺失的种子条目
    3. 用户自行添加的条目不受影响
    """
    try:
        from app.services.rag_service import get_knowledge_base
        kb = get_knowledge_base()
        existing = kb.knowledge_items

        # 统计系统级条目（以标题为唯一键去重）
        system_titles = {
            item.get("title")
            for item in existing
            if item.get("created_by") == "system"
        }

        # 获取最新种子数据
        seed_items = kb._get_seed_knowledge()
        seed_titles = {item.get("title") for item in seed_items}

        missing_titles = seed_titles - system_titles
        if missing_titles:
            # 补齐缺失的种子条目
            new_items = [
                item for item in seed_items
                if item.get("title") in missing_titles
            ]
            kb._knowledge_items = existing + new_items
            kb.save_to_file()
            print(f"知识库种子语料补齐完成，新增 {len(new_items)} 条，总计 {len(kb._knowledge_items)} 条")
        else:
            print(f"知识库种子语料已就绪，共 {len(existing)} 条（系统级 {len(system_titles)} 条）")

    except Exception as e:
        print(f"知识库种子初始化失败: {e}")


def init_db():
    settings.init_dirs()

    Base.metadata.create_all(bind=engine)

    # 增量迁移：为已有数据库补充新增字段
    _migrate_user_columns()
    _migrate_conversation_columns()

    # 初始化知识库种子语料（确保全新环境开箱即有基础专业语料）
    _init_knowledge_base_seed()

    db = SessionLocal()
    try:
        existing_task = db.query(UploadTask).filter(UploadTask.task_no == "SBTDEMO2025001").first()
        if existing_task:
            print("演示数据已存在，跳过初始化。")
            db.close()
            return

        demo_user = User(
            username="demo",
            email="d***@example.com",
            password_hash=get_password_hash("123456"),
            nickname="演示用户",
            company="演示公司",
            role="user",
            is_active=True
        )
        db.add(demo_user)
        db.flush()

        # ========== 任务1：XX科技有限公司2025年度（已完成） ==========
        demo_task1 = UploadTask(
            user_id=demo_user.id,
            task_no="SBTDEMO2025001",
            task_name="XX科技有限公司2025年度财务分析",
            report_period="2025年度",
            company_name="XX科技有限公司",
            industry_type="technology",
            task_status="completed",
            current_stage="complete",
            progress_percent=100,
            started_at=datetime(2025, 1, 15, 10, 30, 0),
            completed_at=datetime(2025, 1, 15, 10, 52, 0)
        )
        db.add(demo_task1)
        db.flush()

        # 任务1文件
        files_data_1 = [
            {
                "original_filename": "资产负债表2025.xlsx",
                "stored_filename": "a1b2c3d4-e5f6-7890-abcd-ef1234567890.xlsx",
                "file_path": str(settings.UPLOAD_DIR / "a1b2c3d4-e5f6-7890-abcd-ef1234567890.xlsx"),
                "file_size": 256789,
                "file_type": "xlsx",
                "statement_type_hint": "balance_sheet",
                "parse_status": "parsed",
                "parse_confidence": 95.5,
                "sheet_count": 3,
                "uploaded_at": datetime(2025, 1, 15, 10, 34, 0)
            },
            {
                "original_filename": "利润表2025.xlsx",
                "stored_filename": "b2c3d4e5-f6a7-8901-bcde-f12345678901.xlsx",
                "file_path": str(settings.UPLOAD_DIR / "b2c3d4e5-f6a7-8901-bcde-f12345678901.xlsx"),
                "file_size": 128500,
                "file_type": "xlsx",
                "statement_type_hint": None,
                "parse_status": "parsed",
                "parse_confidence": 98.0,
                "sheet_count": 2,
                "uploaded_at": datetime(2025, 1, 15, 10, 35, 0)
            },
            {
                "original_filename": "现金流量表2025.xlsx",
                "stored_filename": "c3d4e5f6-7a89-0123-cdef-123456789012.xlsx",
                "file_path": str(settings.UPLOAD_DIR / "c3d4e5f6-7a89-0123-cdef-123456789012.xlsx"),
                "file_size": 98234,
                "file_type": "xlsx",
                "statement_type_hint": None,
                "parse_status": "parsed",
                "parse_confidence": 92.0,
                "sheet_count": 2,
                "uploaded_at": datetime(2025, 1, 15, 10, 36, 0)
            }
        ]

        file_ids_1 = []
        for fd in files_data_1:
            f = UploadFile(task_id=demo_task1.id, **fd)
            db.add(f)
            db.flush()
            file_ids_1.append(f.id)

        # 任务1报表
        statements_data_1 = [
            {"file_id": file_ids_1[0], "statement_type": "balance_sheet", "statement_name": "资产负债表", "period_type": "年度", "currency_unit": "元", "sheet_name": "资产负债表", "total_items": 42, "is_balanced": True},
            {"file_id": file_ids_1[1], "statement_type": "income_statement", "statement_name": "利润表", "period_type": "年度", "currency_unit": "元", "sheet_name": "利润表", "total_items": 28, "is_balanced": True},
            {"file_id": file_ids_1[2], "statement_type": "cash_flow_statement", "statement_name": "现金流量表", "period_type": "年度", "currency_unit": "元", "sheet_name": "现金流量表", "total_items": 35, "is_balanced": True}
        ]
        stmt_ids_1 = []
        for sd in statements_data_1:
            s = Statement(task_id=demo_task1.id, **sd)
            db.add(s)
            db.flush()
            stmt_ids_1.append(s.id)

        # 任务1指标（32个）
        metrics_data = [
            ("CR", "流动比率", "偿债能力", 2.1, "倍", "2.10", 2.0, 5.0, 1.5, "good", "流动比率处于健康区间"),
            ("QR", "速动比率", "偿债能力", 1.45, "倍", "1.45", 1.4, 3.6, 1.0, "good", "速动比率良好"),
            ("CASH_RATIO", "现金比率", "偿债能力", 0.98, "倍", "0.98", 0.87, 12.5, 0.5, "good", "现金比率优秀"),
            ("ICR", "利息保障倍数", "偿债能力", 4.5, "倍", "4.50", 4.6, -2.2, 3.0, "normal", "利息保障倍数尚可"),
            ("DEBT_RATIO", "资产负债率", "偿债能力", 55, "%", "55.00%", 58, -3.0, 50, "good", "资产负债率处于合理区间"),
            ("DEBT_EQUITY", "产权比率", "偿债能力", 1.22, "倍", "1.22", 1.29, -5.4, 1.0, "good", "产权比率良好"),
            ("ROE", "净资产收益率", "盈利能力", 18.5, "%", "18.50%", 17.9, 3.3, 12.0, "good", "ROE显著高于行业平均"),
            ("ROA", "总资产收益率", "盈利能力", 8.2, "%", "8.20%", 8.1, 1.5, 6.0, "good", "ROA表现良好"),
            ("NPM", "销售净利率", "盈利能力", 12.3, "%", "12.30%", 12.1, 1.8, 8.5, "good", "净利率较高"),
            ("GPM", "销售毛利率", "盈利能力", 35.2, "%", "35.20%", 34.4, 2.4, 30.0, "good", "毛利率良好"),
            ("OPEX_RATIO", "期间费用率", "盈利能力", 12.6, "%", "12.60%", 12.7, -0.8, 15.0, "good", "费用控制良好"),
            ("EBITDA_M", "EBITDA率", "盈利能力", 18.5, "%", "18.50%", 18.1, 2.1, 15.0, "good", "EBITDA率良好"),
            ("EPS", "每股收益", "盈利能力", 1.85, "元/股", "1.85", 1.60, 15.6, 1.0, "good", "每股收益增长强劲"),
            ("AR_TURNOVER", "应收账款周转率", "营运效率", 8.5, "次", "8.50", 8.46, 0.5, 8.0, "good", "应收账款周转良好"),
            ("AR_DAYS", "应收账款周转天数", "营运效率", 42.4, "天", "42.4", 43.4, -2.3, 45.0, "good", "回款速度较快"),
            ("INV_TURNOVER", "存货周转率", "营运效率", 5.2, "次", "5.20", 5.22, -0.3, 6.0, "warning", "存货周转率略低于行业均值"),
            ("INV_DAYS", "存货周转天数", "营运效率", 69.2, "天", "69.2", 66.4, 4.2, 60.0, "warning", "存货周转偏慢"),
            ("TAT", "总资产周转率", "营运效率", 0.68, "次", "0.68", 0.65, 4.6, 0.6, "normal", "总资产周转率正常"),
            ("REV_GROWTH", "营业收入增长率", "成长能力", 25.0, "%", "25.00%", 23.8, 5.0, 15.0, "good", "营收增长强劲"),
            ("NP_GROWTH", "净利润增长率", "成长能力", 32.5, "%", "32.50%", 30.0, 8.5, 15.0, "good", "净利润增长优秀"),
            ("TA_GROWTH", "总资产增长率", "成长能力", 12.0, "%", "12.00%", 11.8, 2.0, 8.0, "good", "资产规模稳步增长"),
            ("OP_GROWTH", "营业利润增长率", "成长能力", 28.0, "%", "28.00%", 26.3, 6.5, 15.0, "good", "营业利润增长强劲"),
            ("EPS_GROWTH", "每股收益增长率", "成长能力", 15.6, "%", "15.60%", 15.1, 3.2, 10.0, "good", "EPS增长良好"),
            ("OCF", "经营活动现金流净额", "现金流", 450, "万元", "450.00", 380, 18.4, 300, "good", "经营现金流充裕"),
            ("OCF_NP", "经营现金流/净利润", "现金流", 1.22, "倍", "1.22", 1.16, 5.2, 1.0, "good", "盈利质量高"),
            ("FCF", "自由现金流", "现金流", 280, "万元", "280.00", 229, 22.0, 150, "good", "自由现金流良好"),
            ("CASH_RATIO_OP", "现金流动负债比", "现金流", 29.6, "%", "29.60%", 28.4, 4.2, 25.0, "good", "现金偿债能力良好"),
            ("CURRENT_DEBT_RATIO", "流动负债占比", "债务结构", 55.3, "%", "55.30%", 56.5, -2.1, 60.0, "normal", "流动负债占比正常"),
            ("LONG_DEBT_RATIO", "长期负债占比", "债务结构", 44.7, "%", "44.70%", 43.8, 2.1, 40.0, "normal", "长期负债占比正常"),
            ("FINANCIAL_LEVERAGE", "财务杠杆系数", "债务结构", 1.82, "倍", "1.82", 1.84, -1.1, 2.0, "normal", "财务杠杆适中"),
            ("EQUITY_MULTIPLIER", "权益乘数", "债务结构", 2.22, "倍", "2.22", 2.25, -1.3, 2.5, "good", "权益乘数合理"),
            ("INT_BURDEN", "利息负担率", "债务结构", 4.2, "%", "4.20%", 4.07, 3.2, 5.0, "good", "利息负担率较低"),
        ]
        for code, name, cat, val, unit, display, prev, yoy, ind_avg, level, eval_text in metrics_data:
            m = MetricsResult(
                task_id=demo_task1.id,
                metric_code=code,
                metric_name=name,
                metric_category=cat,
                metric_value=val,
                metric_unit=unit,
                display_value=display,
                previous_value=prev,
                yoy_change=yoy,
                industry_avg=ind_avg,
                evaluation_level=level,
                evaluation_text=eval_text,
                calculation_status="success",
                is_key_metric=code in ["ROE", "ROA", "NPM", "CR", "DEBT_RATIO", "OCF", "REV_GROWTH", "NP_GROWTH"]
            )
            db.add(m)

        # 任务1冲突（9个）
        conflicts_data_1 = [
            ("arithmetic", "high", "流动资产合计", 5236800, 5186800, 0.96, "流动资产合计与各分项之和存在差异，差额为50,000.00元，差异率0.96%。建议核对货币资金、应收账款、存货等明细项目。", datetime(2025,1,15,10,40,0)),
            ("identity", "high", "资产=负债+所有者权益", 12580000, 12560000, 0.16, "会计恒等式不成立：资产总计与负债及所有者权益总计相差20,000.00元。这是严重的财务报表平衡问题。", datetime(2025,1,15,10,40,5)),
            ("cross_table", "medium", "净利润勾稽", 1856000, 1786000, 3.92, "利润表净利润与资产负债表未分配利润变动额存在70,000.00元差异，差异率3.92%。可能原因：利润分配、以前年度损益调整等。", datetime(2025,1,15,10,40,10)),
            ("consistency", "medium", "期初货币资金", 980000, 1020000, 4.08, "资产负债表期初货币资金与现金流量表现金期初余额不一致，相差40,000.00元。需确认是否存在受限资金或其他货币资金分类差异。", datetime(2025,1,15,10,40,15)),
            ("arithmetic", "medium", "非流动资产合计", 7343200, 7293200, 0.69, "非流动资产合计与各分项之和存在50,000.00元差异，差异率0.69%。", datetime(2025,1,15,10,40,20)),
            ("cross_table", "medium", "经营活动现金流", 2680000, 2560000, 4.69, "现金流量表经营活动现金流与间接法推算值存在差异，差异率4.69%。可能由于经营性应收应付项目变动计算口径不同。", datetime(2025,1,15,10,40,25)),
            ("consistency", "low", "固定资产折旧", 480000, 465000, 3.23, "固定资产折旧费用在不同报表附注中的披露值存在15,000.00元差异，需核对具体折旧明细。", datetime(2025,1,15,10,40,30)),
            ("identity", "high", "负债及所有者权益总计", 12560000, 12580000, 0.16, "负债及所有者权益总计的分项计算值与报表列示值不一致。与资产总计恒等式问题相关联。", datetime(2025,1,15,10,40,35)),
            ("validation", "low", "税金及附加比率", None, None, 3.5, "税金及附加占营业收入比例为3.2%，略低于行业均值3.5%，可能存在税收优惠或异常情况。", datetime(2025,1,15,10,40,40)),
        ]
        for ctype, sev, name, exp, act, rate, desc, dt in conflicts_data_1:
            c = ConflictItem(
                task_id=demo_task1.id,
                conflict_type=ctype,
                severity_level=sev,
                subject_name=name,
                expected_value=exp,
                actual_value=act,
                deviation_rate=rate,
                description=desc,
                created_at=dt
            )
            db.add(c)

        # 任务1审计结果
        audits_data = [
            ("G01", "资产负债表平衡校验", "balance", "passed", "info", 5000000, 5000000, 0, 0, "资产总计 = 负债 + 所有者权益，报表完全平衡", None, []),
            ("G02", "利润表内部平衡校验", "balance", "passed", "info", 370000, 370000, 0, 0, "净利润 = 利润总额 - 所得税，计算准确", None, []),
            ("G03", "未分配利润勾稽校验", "articulation", "warning", "medium", 800000, 720000, 80000, 10.0, "未分配利润期末数与理论值偏差10%，可能存在分红或提取盈余公积", "建议检查利润分配科目", [1030, 1031]),
            ("G04", "货币资金与现金流量表勾稽", "articulation", "passed", "info", 300000, 300000, 0, 0, "货币资金变动与现金流量表一致", None, []),
            ("G05", "经营现金流与净利润关系校验", "articulation", "passed", "info", None, None, 0, 0, "经营现金流/净利润 = 1.22，大于1，盈利质量优秀", None, []),
            ("G06", "收入与税金匹配校验", "articulation", "warning", "mild", None, None, 0, 3.5, "税金及附加占收入比例为3.2%，略低于行业均值3.5%", "可结合增值税申报表进一步核实", []),
            ("G07", "折旧与固定资产匹配校验", "articulation", "passed", "info", None, None, 0, 0, "实际折旧率约为8%，处于5%-10%的正常区间内", None, []),
            ("G08", "存货与营业成本匹配校验", "articulation", "failed", "medium", None, None, 0, 13.3, "存货周转率5.2次，低于行业均值6次约13.3%", "建议关注存货管理效率", []),
        ]
        for code, name, cat, status, sev, exp, act, dev_amt, dev_rate, conclusion, sugg, related in audits_data:
            a = AuditResult(
                task_id=demo_task1.id,
                rule_code=code,
                rule_name=name,
                rule_category=cat,
                check_status=status,
                severity_level=sev,
                expected_value=exp,
                actual_value=act,
                deviation_amount=dev_amt,
                deviation_rate=dev_rate,
                analysis_conclusion=conclusion,
                suggestion=sugg,
                related_items=related,
                checked_at=datetime(2025, 1, 15, 10, 45, 0)
            )
            db.add(a)

        # ========== 报告模块 ==========
        # 报告4001：XX科技标准报告
        demo_report1 = Report(
            task_id=demo_task1.id,
            id=4001,
            report_no="RPTDEMO2025001",
            report_title="XX科技有限公司2025年度财务分析报告",
            report_version=1,
            report_type="standard",
            file_path="",
            file_size=256000,
            file_format="docx",
            total_words=15000,
            total_citations=45,
            generation_status="completed",
            is_llm_polished=True,
            llm_model_used="doubao-pro",
            quality_score=85,
            report_summary="XX科技2025年度经营状况良好，营业收入同比增长25%，净利润同比增长32.5%，盈利能力突出，偿债能力稳健。",
            generated_at=datetime(2025, 1, 15, 10, 52, 0),
            downloaded_count=3
        )
        db.add(demo_report1)
        db.flush()

        # 45条引用数据
        citations_data = []
        sources = [
            "资产负债表-货币资金，第3行", "资产负债表-交易性金融资产，第4行", "资产负债表-应收票据，第5行",
            "资产负债表-应收账款，第6行", "资产负债表-预付款项，第7行", "资产负债表-其他应收款，第8行",
            "资产负债表-存货，第9行", "资产负债表-流动资产合计，第12行", "资产负债表-固定资产，第18行",
            "资产负债表-资产总计，第25行", "资产负债表-短期借款，第27行", "资产负债表-应付票据，第28行",
            "资产负债表-应付账款，第29行", "资产负债表-流动负债合计，第35行", "资产负债表-长期借款，第37行",
            "资产负债表-负债合计，第40行", "资产负债表-实收资本，第42行", "资产负债表-未分配利润，第46行",
            "资产负债表-所有者权益合计，第48行", "利润表-营业收入，第5行", "利润表-营业成本，第6行",
            "利润表-税金及附加，第7行", "利润表-销售费用，第8行", "利润表-管理费用，第9行",
            "利润表-财务费用，第10行", "利润表-营业利润，第15行", "利润表-利润总额，第18行",
            "利润表-所得税费用，第19行", "利润表-净利润，第20行", "现金流量表-销售商品收到现金，第3行",
            "现金流量表-经营活动现金流入小计，第8行", "现金流量表-购买商品支付现金，第9行",
            "现金流量表-经营活动现金流出小计，第14行", "现金流量表-经营活动现金净流量，第15行",
            "现金流量表-投资活动现金净流量，第26行", "现金流量表-筹资活动现金净流量，第33行",
            "现金流量表-现金及等价物净增加额，第35行", "流动比率计算", "速动比率计算",
            "资产负债率计算", "净资产收益率(ROE)计算", "总资产收益率(ROA)计算",
            "销售净利率计算", "存货周转率计算", "应收账款周转率计算"
        ]
        for i, src in enumerate(sources, 1):
            citations_data.append((i, "metric" if i > 19 else "financial_item", 0, f"{(i-1)//5+1}", src, round(100000 + i * 50000, 2), round(0.9 + (i % 10) * 0.01, 2)))

        for cno, ttype, tid, chap, desc, val, conf in citations_data:
            cit = Citation(
                task_id=demo_task1.id,
                report_id=demo_report1.id,
                citation_no=str(cno),
                target_type=ttype,
                chapter_no=chap,
                context_text=desc,
                target_value=val,
                confidence_score=conf
            )
            db.add(cit)

        # ========== 对话模块 ==========
        # 对话1：财务数据分析（5轮历史）
        demo_conv1 = Conversation(
            user_id=demo_user.id,
            task_id=demo_task1.id,
            title="XX科技财务数据分析",
            last_message_at=datetime(2025, 1, 15, 11, 30, 0)
        )
        db.add(demo_conv1)
        db.flush()

        messages_conv1 = [
            ("assistant", "您好！我是审报通智能助手，已为您加载XX科技有限公司的财务分析报告。您可以问我任何关于这份报告的问题，比如：公司盈利能力如何？有哪些风险点？", datetime(2025, 1, 15, 10, 55, 0)),
            ("user", "分析一下这家公司的盈利能力", datetime(2025, 1, 15, 11, 10, 0)),
            ("assistant", "根据XX科技2025年度财务数据，公司盈利能力表现优秀[1]：\n\n1. **净资产收益率(ROE)**：18.5%，显著高于行业平均12%，处于优秀水平；\n2. **销售毛利率**：35.2%，较去年提升2.4个百分点，产品竞争力强；\n3. **销售净利率**：12.3%，盈利质量较高；\n4. **EBITDA率**：18.5%，体现核心业务盈利能力强劲。\n\n整体来看，公司在收入增长25%的同时，净利润增长32.5%，利润增速高于收入增速，说明规模效应逐步显现[2]。", datetime(2025, 1, 15, 11, 10, 30)),
            ("user", "毛利率和净利率有什么变化？", datetime(2025, 1, 15, 11, 20, 0)),
            ("assistant", "从趋势来看：\n\n- **销售毛利率**：今年35.2%，去年34.4%，同比提升0.8个百分点，主要得益于：①高毛利产品占比提升；②供应链成本优化[3]。\n- **销售净利率**：今年12.3%，去年12.1%，同比微增0.2个百分点，在毛利率提升的同时，期间费用率控制良好（-0.8%）[4]。\n\n整体盈利水平稳中有升，盈利质量持续改善。", datetime(2025, 1, 15, 11, 20, 45)),
            ("user", "资产负债率有什么变化趋势？", datetime(2025, 1, 15, 11, 30, 0)),
            ("assistant", "资产负债率方面：\n\n- 2025年末为**55.0%**，较2024年末的58.0%下降3个百分点，债务结构持续优化[5]。\n- 流动比率2.10倍，速动比率1.45倍，短期偿债能力充足。\n- 利息保障倍数4.5倍，利息覆盖能力良好。\n\n整体来看，公司偿债能力稳健，财务风险可控。", datetime(2025, 1, 15, 11, 30, 20)),
        ]
        for role, content, dt in messages_conv1:
            msg = ChatMessage(
                conversation_id=demo_conv1.id,
                role=role,
                content=content,
                message_type="text",
                created_at=dt
            )
            db.add(msg)

        # ========== 风险报告模块（完整数据） ==========
        demo_risk = RiskReport(
            task_id=demo_task1.id,
            user_id=demo_user.id,
            report_no="RISKDEMO2025001",
            report_title="XX科技有限公司2025年度财务风险分析报告",
            company_name="XX科技有限公司",
            report_period="2025年度",
            industry_type="信息技术服务业",
            overall_risk_level="medium",
            total_risks=12,
            high_risk_count=2,
            medium_risk_count=5,
            low_risk_count=5,
            summary="经综合分析，XX科技有限公司2025年度财务风险等级为“中等”。企业整体经营状况尚可，盈利能力和现金流表现良好，但存在存货周转变慢、会计恒等式不平衡等需要关注的风险点。建议重点关注存货管理和财务数据准确性。",
            generated_at=datetime(2025, 1, 15, 11, 0, 0)
        )
        db.add(demo_risk)
        db.flush()

        # 风险分类 - 财务指标风险
        cat_indicator = RiskCategory(
            report_id=demo_risk.id,
            category_code="indicator",
            category_name="财务指标风险",
            risk_level="medium",
            risk_count=6,
            description="基于财务比率计算的风险点，涵盖偿债、盈利、营运、成长、现金流、债务结构六大维度。",
            sort_order=1
        )
        db.add(cat_indicator)
        db.flush()

        # 子分类
        sub_cats_data = [
            ("profitability", "盈利能力风险", "low", 2, 1),
            ("solvency", "偿债能力风险", "low", 2, 2),
            ("operation", "营运效率风险", "medium", 2, 3),
            ("growth", "成长能力风险", "low", 0, 4),
            ("cashflow", "现金流风险", "low", 0, 5),
            ("debt", "债务结构风险", "low", 0, 6),
        ]
        sub_cat_map = {}
        for code, name, level, count, order in sub_cats_data:
            sub = RiskCategory(
                report_id=demo_risk.id,
                parent_id=cat_indicator.id,
                category_code=code,
                category_name=name,
                risk_level=level,
                risk_count=count,
                sort_order=order
            )
            db.add(sub)
            db.flush()
            sub_cat_map[code] = sub.id

        # 风险项
        risk_items_data = [
            (sub_cat_map["profitability"], "profit_01", "期间费用率控制风险", "low", "期间费用率12.6%",
             "公司期间费用率为12.6%，虽然较去年下降0.8个百分点，但仍需关注研发费用和销售费用的投入产出比。",
             json.dumps([["费用项目", "本年金额(万元)", "占收入比"], ["销售费用", 180, "6.0%"], ["管理费用", 120, "4.0%"], ["研发费用", 78, "2.6%"]]),
             "建议建立费用预算管理机制，定期评估费用投入效果。", 1),
            (sub_cat_map["profitability"], "profit_02", "成本结构优化空间", "low", "毛利率35.2%",
             "公司毛利率35.2%虽处于较好水平，但对比行业头部企业40%以上的毛利率仍有优化空间，主要受原材料成本波动影响。",
             json.dumps([["成本项目", "占成本比"], ["原材料", "65%"], ["人工成本", "20%"], ["制造费用", "15%"]]),
             "建议优化供应链管理，与核心供应商签订长期协议锁定价格，同时提升高毛利产品占比。", 2),
            (sub_cat_map["solvency"], "solv_01", "利息保障倍数接近警戒线", "low", "利息保障倍数4.5倍",
             "利息保障倍数为4.5倍，虽然高于3倍警戒线，但较去年的4.6倍略有下降，需关注利率变动影响。",
             json.dumps([["年度", "利息保障倍数", "安全线"], ["2024", "4.6", ">3"], ["2025", "4.5", ">3"]]),
             "建议优化债务期限结构，适当增加长期债务比例，降低短期利率波动影响。", 3),
            (sub_cat_map["solvency"], "solv_02", "流动负债占比需关注", "low", "流动负债占比55.3%",
             "流动负债占总负债比例为55.3%，虽然处于正常区间，但短期债务集中兑付压力需持续关注，确保现金流充足。",
             json.dumps([["债务类型", "金额(万元)", "占比"], ["流动负债", 383, "55.3%"], ["长期负债", 309, "44.7%"]]),
             "建议合理安排债务到期结构，适当增加长期融资，降低短期流动性风险。", 4),
            (sub_cat_map["operation"], "oper_01", "存货周转率低于行业均值", "medium", "存货周转率5.2次，行业均值6次",
             "存货周转率5.2次，低于行业平均6次约13.3%，存货周转天数69.2天，较去年增加4.2天，存货积压风险上升。",
             json.dumps([["指标", "本年", "上年", "行业均值"], ["存货周转率(次)", "5.2", "5.22", "6.0"], ["存货周转天数(天)", "69.2", "66.4", "60.0"]]),
             "建议：①加强库存管理，优化采购计划；②清理滞销库存，提高周转效率。", 5),
            (sub_cat_map["operation"], "oper_02", "存货周转天数持续上升", "medium", "存货周转天数增加4.2天",
             "存货周转天数已连续两年上升，从60天升至69天，若不加以控制可能影响资金流动性。",
             json.dumps([["年份", "存货周转天数"], ["2023", "62"], ["2024", "65"], ["2025", "69.2"]]),
             "建议建立存货预警机制，设定安全库存上限，加快库存周转。", 6),
        ]
        for cat_id, code, title, level, desc_short, analysis, table, suggestion, order in risk_items_data:
            item = RiskItem(
                report_id=demo_risk.id,
                category_id=cat_id,
                item_code=code,
                item_title=title,
                risk_level=level,
                risk_description=desc_short,
                data_table=table,
                analysis_text=analysis,
                suggestion=suggestion,
                sort_order=order
            )
            db.add(item)

        # 分类2：跨表勾稽风险
        cat_cross = RiskCategory(
            report_id=demo_risk.id,
            category_code="cross_table",
            category_name="跨表勾稽风险",
            risk_level="high",
            risk_count=3,
            description="财务报表之间存在勾稽关系不一致的问题，可能影响数据准确性。",
            sort_order=2
        )
        db.add(cat_cross)
        db.flush()

        cross_items = [
            ("cross_01", "资产负债表不平衡", "high", "资产总计与负债+权益总计相差2万元",
             "资产总计12,580,000元，负债及所有者权益总计12,560,000元，相差20,000元，会计恒等式不成立。这是较严重的问题，需查明原因。",
             "建议立即核查科目余额表，检查损益结转是否完整，是否存在漏记或重记情况。", 1),
            ("cross_02", "净利润与未分配利润勾稽差异", "high", "差异率3.92%",
             "利润表净利润1,856,000元，资产负债表未分配利润变动额1,786,000元，存在70,000元差异。可能是利润分配或以前年度损益调整所致，需核实是否存在未入账的分红或公积提取。",
             "建议检查利润分配明细账，确认是否存在分红、提取盈余公积等情况，如属正常利润分配需在报表附注中充分披露；如非分配因素则需核查损益结转完整性。", 2),
            ("cross_03", "经营现金流与间接法推算差异", "medium", "差异率4.69%",
             "现金流量表直接法经营活动现金流2,680,000元，间接法推算2,560,000元，存在差异。可能由于经营性应收应付项目变动计算口径不同。",
             "建议核对现金流量表补充资料，检查经营性应收应付项目变动的计算是否准确。", 3),
        ]
        for code, title, level, desc_short, analysis, suggestion, order in cross_items:
            item = RiskItem(
                report_id=demo_risk.id,
                category_id=cat_cross.id,
                item_code=code,
                item_title=title,
                risk_level=level,
                risk_description=desc_short,
                data_table=None,
                analysis_text=analysis,
                suggestion=suggestion,
                sort_order=order
            )
            db.add(item)

        # 分类3：趋势异常风险
        cat_trend = RiskCategory(
            report_id=demo_risk.id,
            category_code="trend",
            category_name="趋势异常风险",
            risk_level="medium",
            risk_count=3,
            description="财务指标趋势出现异常波动，需要关注。",
            sort_order=3
        )
        db.add(cat_trend)
        db.flush()

        trend_items = [
            ("trend_01", "应收账款增速高于收入增速", "medium", "应收账款增长28%，收入增长25%",
             "营业收入增长25%，但应收账款增长28%，应收账款增速高于收入增速3个百分点，需关注信用政策是否过于宽松。",
             "建议：①加强应收账款催收；②评估客户信用政策；③关注坏账风险。", 1),
            ("trend_02", "毛利率提升需核实", "low", "毛利率提升0.8个百分点",
             "在原材料价格波动背景下，毛利率反而提升0.8个百分点，建议核实成本核算是否准确，是否存在成本挂账情况。",
             "建议抽查主要产品成本计算表，确认成本结转的准确性。", 2),
            ("trend_03", "销售费用增长需关注投入产出", "medium", "销售费用增长18%",
             "销售费用同比增长18%，略低于收入增速25%，整体费用控制尚可，但需关注市场推广费用的实际转化效果。",
             "建议建立销售费用ROI追踪机制，定期评估市场投入产出比，优化费用结构。", 3),
        ]
        for code, title, level, desc_short, analysis, suggestion, order in trend_items:
            item = RiskItem(
                report_id=demo_risk.id,
                category_id=cat_trend.id,
                item_code=code,
                item_title=title,
                risk_level=level,
                risk_description=desc_short,
                data_table=None,
                analysis_text=analysis,
                suggestion=suggestion,
                sort_order=order
            )
            db.add(item)

        # ========== 任务2：XX制造有限公司2024年度（已完成） ==========
        demo_task2 = UploadTask(
            user_id=demo_user.id,
            task_no="SBTDEMO2025002",
            task_name="XX制造有限公司2024年度财务分析",
            report_period="2024年度",
            company_name="XX制造有限公司",
            industry_type="manufacturing",
            task_status="completed",
            current_stage="complete",
            progress_percent=100,
            started_at=datetime(2025, 2, 20, 9, 0, 0),
            completed_at=datetime(2025, 2, 20, 9, 35, 0)
        )
        db.add(demo_task2)
        db.flush()

        # 任务2文件（只添加一个简单的演示文件）
        f2 = UploadFile(
            task_id=demo_task2.id,
            original_filename="XX制造2024年报.pdf",
            stored_filename="d4e5f6g7-8901-2345-def1-234567890123.pdf",
            file_path=str(settings.UPLOAD_DIR / "d4e5f6g7-8901-2345-def1-234567890123.pdf"),
            file_size=1520000,
            file_type="pdf",
            statement_type_hint=None,
            parse_status="parsed",
            parse_confidence=88.0,
            sheet_count=0,
            uploaded_at=datetime(2025, 2, 20, 9, 5, 0)
        )
        db.add(f2)

        # 报告4002：XX制造详细报告
        demo_report2 = Report(
            task_id=demo_task2.id,
            id=4002,
            report_no="RPTDEMO2025002",
            report_title="XX制造有限公司2024年度详细财务分析报告",
            report_version=2,
            report_type="detailed",
            file_path="",
            file_size=512000,
            file_format="docx",
            total_words=32000,
            total_citations=89,
            generation_status="completed",
            is_llm_polished=True,
            llm_model_used="doubao-pro",
            quality_score=88,
            report_summary="XX制造2024年度营业收入4,500万元，净利润420万元，制造业平均毛利率22%，整体经营稳健。",
            generated_at=datetime(2025, 2, 20, 9, 35, 0),
            downloaded_count=1
        )
        db.add(demo_report2)

        # 报告4004：ABC贸易Q3简报（生成中）
        demo_task3 = UploadTask(
            user_id=demo_user.id,
            task_no="SBTDEMO2025003",
            task_name="ABC贸易有限公司2025年Q3财务分析",
            report_period="2025年Q3",
            company_name="ABC贸易有限公司",
            industry_type="trade",
            task_status="parsing",
            current_stage="analyze",
            progress_percent=65,
            started_at=datetime.now() - timedelta(minutes=15),
            completed_at=None
        )
        db.add(demo_task3)
        db.flush()

        demo_report4 = Report(
            task_id=demo_task3.id,
            id=4004,
            report_no="RPTDEMO2025004",
            report_title="ABC贸易有限公司2025年Q3财务简报",
            report_version=1,
            report_type="brief",
            file_path="",
            file_size=0,
            file_format="docx",
            total_words=0,
            total_citations=0,
            generation_status="generating",
            is_llm_polished=False,
            llm_model_used="doubao-lite",
            quality_score=None,
            report_summary="报告生成中...",
            generated_at=None,
            downloaded_count=0
        )
        db.add(demo_report4)

        # ========== 任务4：XX商贸有限公司2024年度（已完成） ==========
        demo_task4 = UploadTask(
            user_id=demo_user.id,
            task_no="SBTDEMO2025004",
            task_name="XX商贸有限公司2024年度财务分析",
            report_period="2024年度",
            company_name="XX商贸有限公司",
            industry_type="trade",
            task_status="completed",
            current_stage="complete",
            progress_percent=100,
            started_at=datetime(2025, 3, 10, 14, 0, 0),
            completed_at=datetime(2025, 3, 10, 14, 20, 0)
        )
        db.add(demo_task4)
        db.flush()

        # 任务4文件
        f4 = UploadFile(
            task_id=demo_task4.id,
            original_filename="XX商贸2024年报.xlsx",
            stored_filename="e5f6g7h8-9012-3456-f012-345678901234.xlsx",
            file_path=str(settings.UPLOAD_DIR / "e5f6g7h8-9012-3456-f012-345678901234.xlsx"),
            file_size=186000,
            file_type="xlsx",
            statement_type_hint=None,
            parse_status="parsed",
            parse_confidence=93.0,
            sheet_count=3,
            uploaded_at=datetime(2025, 3, 10, 14, 5, 0)
        )
        db.add(f4)

        # 报告4003：XX商贸标准报告
        demo_report3 = Report(
            task_id=demo_task4.id,
            id=4003,
            report_no="RPTDEMO2025003",
            report_title="XX商贸有限公司2024年度标准财务分析报告",
            report_version=2,
            report_type="standard",
            file_path="",
            file_size=198000,
            file_format="docx",
            total_words=12000,
            total_citations=32,
            generation_status="completed",
            is_llm_polished=True,
            llm_model_used="doubao-pro",
            quality_score=82,
            report_summary="XX商贸2024年度营收稳定，营业收入2,800万元，净利润180万元，毛利率18%，现金流良好，整体风险可控。",
            generated_at=datetime(2025, 3, 10, 14, 20, 0),
            downloaded_count=0
        )
        db.add(demo_report3)

        # 对话2：制造企业分析
        demo_conv2 = Conversation(
            user_id=demo_user.id,
            task_id=demo_task2.id,
            title="制造企业成本结构分析",
            last_message_at=datetime(2025, 2, 20, 14, 0, 0)
        )
        db.add(demo_conv2)
        db.flush()
        messages_conv2 = [
            ("assistant", "您好！我是审报通智能助手，已为您加载XX制造有限公司的财务数据。", datetime(2025, 2, 20, 10, 0, 0)),
            ("user", "这家公司的成本结构怎么样？", datetime(2025, 2, 20, 13, 30, 0)),
            ("assistant", "XX制造作为制造业企业，主营业务成本占收入比为78%，其中原材料占比约65%，人工成本占比20%，制造费用占比15%。毛利率22%，处于制造业中等水平。", datetime(2025, 2, 20, 13, 31, 0)),
            ("user", "存货管理有什么问题吗？", datetime(2025, 2, 20, 14, 0, 0)),
            ("assistant", "存货周转率4.8次，周转天数76天，略慢于行业均值。原材料库存偏高，建议优化采购周期。", datetime(2025, 2, 20, 14, 0, 30)),
        ]
        for role, content, dt in messages_conv2:
            msg = ChatMessage(
                conversation_id=demo_conv2.id,
                role=role,
                content=content,
                message_type="text",
                created_at=dt
            )
            db.add(msg)

        # 对话3：风险讨论
        demo_conv3 = Conversation(
            user_id=demo_user.id,
            task_id=demo_task1.id,
            title="风险点讨论",
            last_message_at=datetime(2025, 1, 16, 9, 0, 0)
        )
        db.add(demo_conv3)
        db.flush()
        messages_conv3 = [
            ("assistant", "您好！我是审报通智能助手。", datetime(2025, 1, 16, 8, 30, 0)),
            ("user", "这家公司最大的风险是什么？", datetime(2025, 1, 16, 9, 0, 0)),
            ("assistant", "综合分析，最大的风险点是：①存货周转变慢（中风险）；②资产负债表不平衡问题需要核实（高风险）。建议优先核查报表数据准确性。", datetime(2025, 1, 16, 9, 0, 20)),
        ]
        for role, content, dt in messages_conv3:
            msg = ChatMessage(
                conversation_id=demo_conv3.id,
                role=role,
                content=content,
                message_type="text",
                created_at=dt
            )
            db.add(msg)

        db.commit()
        print("数据库初始化完成！演示数据已创建：")
        print(f"  - 用户：1个")
        print(f"  - 上传任务：4个（含1个处理中）")
        print(f"  - 财务指标：32个")
        print(f"  - 冲突项：9个")
        print(f"  - 报告：4份（含1份生成中）")
        print(f"  - 引用：45条")
        print(f"  - 对话：3个（含多轮历史消息）")
        print(f"  - 风险报告：1份（含12个风险项）")
    except Exception as e:
        db.rollback()
        print(f"数据库初始化错误: {e}")
        import traceback
        traceback.print_exc()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    init_db()
