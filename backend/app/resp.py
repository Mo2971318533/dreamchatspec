from typing import Any, Optional


def ok(data: Any = None, message: str = "成功"):
    return {"code": 0, "message": message, "data": data}


def fail(code: int, message: str):
    return {"code": code, "message": message, "data": None}


def fmt(dt) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S") if dt else ""
