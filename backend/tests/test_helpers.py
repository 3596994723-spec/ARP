import re
from datetime import datetime
from app.utils.helpers import (
    generate_uuid,
    generate_task_no,
    generate_report_no,
    now_datetime,
    format_datetime,
    format_number,
)


class TestGenerateUUID:
    def test_returns_string(self):
        result = generate_uuid()
        assert isinstance(result, str)

    def test_valid_uuid_format(self):
        result = generate_uuid()
        uuid_pattern = re.compile(
            r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$',
            re.IGNORECASE
        )
        assert uuid_pattern.match(result) is not None

    def test_unique_values(self):
        uuids = {generate_uuid() for _ in range(100)}
        assert len(uuids) == 100


class TestGenerateTaskNo:
    def test_returns_string(self):
        result = generate_task_no()
        assert isinstance(result, str)

    def test_starts_with_sbt(self):
        result = generate_task_no()
        assert result.startswith("SBT")

    def test_contains_date(self):
        result = generate_task_no()
        today = datetime.now().strftime("%Y%m%d")
        assert today in result

    def test_format_length(self):
        result = generate_task_no()
        assert len(result) == len("SBT") + 8 + 6


class TestGenerateReportNo:
    def test_returns_string(self):
        result = generate_report_no()
        assert isinstance(result, str)

    def test_starts_with_rpt(self):
        result = generate_report_no()
        assert result.startswith("RPT")

    def test_contains_date(self):
        result = generate_report_no()
        today = datetime.now().strftime("%Y%m%d")
        assert today in result


class TestNowDatetime:
    def test_returns_datetime(self):
        result = now_datetime()
        assert isinstance(result, datetime)

    def test_close_to_now(self):
        before = datetime.now()
        result = now_datetime()
        after = datetime.now()
        assert before <= result <= after


class TestFormatDatetime:
    def test_none_returns_empty_string(self):
        result = format_datetime(None)
        assert result == ""

    def test_valid_datetime_default_format(self):
        dt = datetime(2025, 1, 15, 10, 30, 0)
        result = format_datetime(dt)
        assert result == "2025-01-15 10:30:00"

    def test_custom_format(self):
        dt = datetime(2025, 1, 15, 10, 30, 0)
        result = format_datetime(dt, fmt="%Y/%m/%d")
        assert result == "2025/01/15"

    def test_date_only_format(self):
        dt = datetime(2025, 12, 31)
        result = format_datetime(dt, fmt="%Y-%m-%d")
        assert result == "2025-12-31"


class TestFormatNumber:
    def test_none_returns_empty_string(self):
        result = format_number(None)
        assert result == ""

    def test_integer_default_decimals(self):
        result = format_number(1000)
        assert result == "1,000.00"

    def test_float_default_decimals(self):
        result = format_number(1234.56)
        assert result == "1,234.56"

    def test_custom_decimals(self):
        result = format_number(1234.567, decimals=3)
        assert result == "1,234.567"

    def test_zero_decimals(self):
        result = format_number(1234.56, decimals=0)
        assert result == "1,235"

    def test_large_number(self):
        result = format_number(1000000)
        assert result == "1,000,000.00"

    def test_negative_number(self):
        result = format_number(-1234.56)
        assert result == "-1,234.56"

    def test_zero(self):
        result = format_number(0)
        assert result == "0.00"
