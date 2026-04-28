"""系统管理相关 Pydantic 模型"""

from pydantic import BaseModel, Field
from typing import Optional


class CalendarQuery(BaseModel):
    start_date: str
    end_date: str
    market: str = "CN"


class TaskListQuery(BaseModel):
    task_type: Optional[str] = None
    status: Optional[str] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class LogListQuery(BaseModel):
    module: Optional[str] = None
    level: Optional[str] = None
    action: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class ApiResponse(BaseModel):
    """统一 API 响应格式"""
    code: int = 0
    msg: str = "ok"
    data: Optional[dict | list] = None
    total: Optional[int] = None
