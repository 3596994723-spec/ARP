import json
from typing import Any

def format_sse_event(event: str, data: Any) -> str:
    if isinstance(data, (dict, list)):
        data_str = json.dumps(data, ensure_ascii=False)
    else:
        data_str = str(data)
    return f"event: {event}\ndata: {data_str}\n\n"

def progress_event(stage: str, stage_name: str, progress_percent: float, message: str) -> str:
    return format_sse_event("progress", {
        "stage": stage,
        "stage_name": stage_name,
        "progress_percent": progress_percent,
        "message": message,
        "timestamp": __import__("datetime").datetime.now().isoformat()
    })

def stage_change_event(previous_stage: str, new_stage: str, new_stage_name: str) -> str:
    return format_sse_event("stage_change", {
        "previous_stage": previous_stage,
        "new_stage": new_stage,
        "new_stage_name": new_stage_name
    })

def complete_event(report_id: int, download_url: str = "", preview_url: str = "") -> str:
    return format_sse_event("complete", {
        "stage": "complete",
        "progress_percent": 100,
        "message": "处理完成",
        "report_id": report_id,
        "download_url": download_url,
        "preview_url": preview_url
    })

def message_event(content: str, role: str = "assistant", message_type: str = "text") -> str:
    return format_sse_event("message", {
        "role": role,
        "content": content,
        "message_type": message_type
    })
