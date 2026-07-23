import json
import pytest
from app.routers.risk import (
    resolve_risk_report,
    RISK_LEVEL_MAP,
)
from app.models.risk_report import RiskReport, RiskCategory, RiskItem
from app.models.report import Report
from app.models.upload_task import UploadTask


class TestRiskLevelMap:
    def test_high_maps_to_high(self):
        assert RISK_LEVEL_MAP["high"] == "high"

    def test_medium_maps_to_medium(self):
        assert RISK_LEVEL_MAP["medium"] == "medium"

    def test_low_maps_to_normal(self):
        assert RISK_LEVEL_MAP["low"] == "normal"

    def test_unknown_level_defaults(self):
        result = RISK_LEVEL_MAP.get("unknown", "normal")
        assert result == "normal"


class TestResolveRiskReport:
    def test_direct_risk_report_id(self, db_session):
        risk_report = RiskReport(
            id=100,
            task_id=1,
            report_title="测试风险报告",
            company_name="测试公司",
            report_period="2025年度",
            is_deleted=False,
        )
        db_session.add(risk_report)
        db_session.commit()

        result = resolve_risk_report(db_session, 100)
        assert result is not None
        assert result.id == 100

    def test_via_financial_report(self, db_session):
        task = UploadTask(
            id=200,
            task_no="SBT001",
            task_name="测试任务",
            task_status="completed",
        )
        db_session.add(task)

        fin_report = Report(
            id=300,
            task_id=200,
            report_no="RPT001",
            report_title="财务报告",
            is_deleted=False,
        )
        db_session.add(fin_report)

        risk_report = RiskReport(
            id=400,
            task_id=200,
            report_title="风险报告",
            company_name="测试公司",
            report_period="2025年度",
            is_deleted=False,
        )
        db_session.add(risk_report)
        db_session.commit()

        result = resolve_risk_report(db_session, 300)
        assert result is not None
        assert result.id == 400

    def test_via_task_id(self, db_session):
        task = UploadTask(
            id=500,
            task_no="SBT002",
            task_name="测试任务2",
            task_status="completed",
        )
        db_session.add(task)

        risk_report = RiskReport(
            id=600,
            task_id=500,
            report_title="风险报告2",
            company_name="测试公司",
            report_period="2025年度",
            is_deleted=False,
        )
        db_session.add(risk_report)
        db_session.commit()

        result = resolve_risk_report(db_session, 500)
        assert result is not None
        assert result.id == 600

    def test_deleted_report_not_found(self, db_session):
        risk_report = RiskReport(
            id=700,
            task_id=3,
            report_title="已删除报告",
            is_deleted=True,
        )
        db_session.add(risk_report)
        db_session.commit()

        result = resolve_risk_report(db_session, 700)
        assert result is None

    def test_nonexistent_id(self, db_session):
        result = resolve_risk_report(db_session, 99999)
        assert result is None


class TestBuildRiskCategoriesDataParsing:
    def _create_test_data(self, db_session):
        risk_report = RiskReport(
            id=1,
            task_id=1,
            report_title="测试报告",
            company_name="测试公司",
            report_period="2025年度",
            is_deleted=False,
        )
        db_session.add(risk_report)

        cat = RiskCategory(
            id=1,
            report_id=1,
            parent_id=None,
            category_code="indicator",
            category_name="指标风险",
            sort_order=1,
            risk_level="medium",
            is_deleted=False,
        )
        db_session.add(cat)

        sub_cat = RiskCategory(
            id=2,
            report_id=1,
            parent_id=1,
            category_code="profit",
            category_name="盈利能力",
            sort_order=1,
            is_deleted=False,
        )
        db_session.add(sub_cat)

        return risk_report, cat, sub_cat

    def test_suggestions_split_by_semicolon(self, db_session):
        from app.routers.risk import build_risk_categories
        risk_report, cat, sub_cat = self._create_test_data(db_session)

        item = RiskItem(
            id=1,
            report_id=1,
            category_id=2,
            item_code="R001",
            item_title="毛利率下降",
            risk_level="high",
            risk_description="毛利率同比下降5%",
            suggestion="建议优化成本结构；加强定价管理；提升产品溢价",
            sort_order=1,
            is_deleted=False,
        )
        db_session.add(item)
        db_session.commit()

        categories = build_risk_categories(db_session, 1)
        assert len(categories) == 1
        items = categories[0]["sub_categories"][0]["items"]
        assert len(items) == 1
        assert len(items[0]["suggestions"]) == 3
        assert "建议优化成本结构" in items[0]["suggestions"]

    def test_suggestions_split_by_chinese_semicolon(self, db_session):
        from app.routers.risk import build_risk_categories
        risk_report, cat, sub_cat = self._create_test_data(db_session)

        item = RiskItem(
            id=2,
            report_id=1,
            category_id=2,
            item_code="R002",
            item_title="测试项",
            risk_level="medium",
            suggestion="建议一；建议二；建议三",
            sort_order=1,
            is_deleted=False,
        )
        db_session.add(item)
        db_session.commit()

        categories = build_risk_categories(db_session, 1)
        items = categories[0]["sub_categories"][0]["items"]
        assert len(items[0]["suggestions"]) == 3

    def test_suggestions_split_by_period(self, db_session):
        from app.routers.risk import build_risk_categories
        risk_report, cat, sub_cat = self._create_test_data(db_session)

        item = RiskItem(
            id=3,
            report_id=1,
            category_id=2,
            item_code="R003",
            item_title="测试项",
            risk_level="low",
            suggestion="这是第一条建议。这是第二条建议。这是第三条建议",
            sort_order=1,
            is_deleted=False,
        )
        db_session.add(item)
        db_session.commit()

        categories = build_risk_categories(db_session, 1)
        items = categories[0]["sub_categories"][0]["items"]
        assert len(items[0]["suggestions"]) == 3

    def test_data_table_parsing(self, db_session):
        from app.routers.risk import build_risk_categories
        risk_report, cat, sub_cat = self._create_test_data(db_session)

        table_data = [
            ["项目", "2024年", "2025年"],
            ["营业收入", "1000万", "1200万"],
            ["净利润", "100万", "120万"],
        ]
        item = RiskItem(
            id=4,
            report_id=1,
            category_id=2,
            item_code="R004",
            item_title="数据项",
            risk_level="medium",
            data_table=json.dumps(table_data, ensure_ascii=False),
            sort_order=1,
            is_deleted=False,
        )
        db_session.add(item)
        db_session.commit()

        categories = build_risk_categories(db_session, 1)
        items = categories[0]["sub_categories"][0]["items"]
        assert len(items[0]["data_rows"]) == 2
        assert items[0]["data_rows"][0]["项目"] == "营业收入"
        assert items[0]["data_rows"][0]["2025年"] == "1200万"

    def test_invalid_data_table_json(self, db_session):
        from app.routers.risk import build_risk_categories
        risk_report, cat, sub_cat = self._create_test_data(db_session)

        item = RiskItem(
            id=5,
            report_id=1,
            category_id=2,
            item_code="R005",
            item_title="坏数据项",
            risk_level="low",
            data_table="invalid json",
            sort_order=1,
            is_deleted=False,
        )
        db_session.add(item)
        db_session.commit()

        categories = build_risk_categories(db_session, 1)
        items = categories[0]["sub_categories"][0]["items"]
        assert items[0]["data_rows"] == []

    def test_empty_suggestion(self, db_session):
        from app.routers.risk import build_risk_categories
        risk_report, cat, sub_cat = self._create_test_data(db_session)

        item = RiskItem(
            id=6,
            report_id=1,
            category_id=2,
            item_code="R006",
            item_title="无建议项",
            risk_level="low",
            suggestion=None,
            sort_order=1,
            is_deleted=False,
        )
        db_session.add(item)
        db_session.commit()

        categories = build_risk_categories(db_session, 1)
        items = categories[0]["sub_categories"][0]["items"]
        assert len(items[0]["suggestions"]) == 1
        assert items[0]["suggestions"][0] == ""

    def test_category_without_subcategories(self, db_session):
        from app.routers.risk import build_risk_categories
        risk_report = RiskReport(
            id=10,
            task_id=10,
            report_title="无子分类报告",
            company_name="测试公司",
            report_period="2025年度",
            is_deleted=False,
        )
        db_session.add(risk_report)

        cat = RiskCategory(
            id=10,
            report_id=10,
            parent_id=None,
            category_code="trend",
            category_name="趋势风险",
            sort_order=1,
            risk_level="high",
            is_deleted=False,
        )
        db_session.add(cat)

        item = RiskItem(
            id=10,
            report_id=10,
            category_id=10,
            item_code="R100",
            item_title="直接分类项",
            risk_level="high",
            sort_order=1,
            is_deleted=False,
        )
        db_session.add(item)
        db_session.commit()

        categories = build_risk_categories(db_session, 10)
        assert len(categories) == 1
        assert len(categories[0]["sub_categories"]) == 1
        assert categories[0]["category_code"] == "data_quality"
