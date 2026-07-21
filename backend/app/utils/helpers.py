import uuid
from datetime import datetime

def generate_uuid() -> str:
    return str(uuid.uuid4())

def generate_task_no() -> str:
    now = datetime.now()
    date_part = now.strftime("%Y%m%d")
    seq = now.strftime("%H%M%S")
    return f"SBT{date_part}{seq}"

def generate_report_no() -> str:
    now = datetime.now()
    date_part = now.strftime("%Y%m%d")
    seq = now.strftime("%H%M%S")
    return f"RPT{date_part}{seq}"

def now_datetime() -> datetime:
    return datetime.now()

def format_datetime(dt: datetime | None, fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
    if dt is None:
        return ""
    return dt.strftime(fmt)

def format_number(value: float | int | None, decimals: int = 2) -> str:
    if value is None:
        return ""
    return f"{value:,.{decimals}f}"
