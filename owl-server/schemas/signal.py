"""信号相关 Pydantic 模型"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List


class SignalListQuery(BaseModel):
    fund_code: Optional[str] = None
    status: Optional[str] = None
    direction: Optional[str] = None
    strength: Optional[str] = None
    signal_type: Optional[str] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)
    sort_by: str = "trigger_date"
    order: str = "desc"


class SignalMarkRequest(BaseModel):
    status: str = Field(..., pattern=r"^(executed|ignored)$")


class SignalResponse(BaseModel):
    id: int
    fund_code: str
    fund_name: Optional[str] = None
    rule_id: Optional[int] = None
    strategy_id: Optional[int] = None
    signal_type: str
    direction: str
    strength: str = "medium"
    trigger_nav: float
    trigger_date: str
    trigger_time: str
    reason: str
    indicator_snapshot: Optional[Dict[str, Any]] = None
    expires_at: Optional[str] = None
    status: str = "pending"
    executed_at: Optional[str] = None
    executed_nav: Optional[float] = None
    executed_profit_rate: Optional[float] = None
    push_status: Optional[Dict[str, Any]] = None
    created_at: Optional[str] = None


class SignalAccuracyResponse(BaseModel):
    total_signals: int = 0
    executed_signals: int = 0
    accuracy_rate: float = 0
    by_strategy: List[Dict[str, Any]] = Field(default_factory=list)


class PushConfigUpdateRequest(BaseModel):
    channel: str = Field(..., pattern=r"^(in_app|email|wechat|dingtalk|feishu)$")
    is_enabled: Optional[bool] = None
    config: Optional[Dict[str, Any]] = None
    dnd_start: Optional[str] = None
    dnd_end: Optional[str] = None
    rate_limit: Optional[int] = Field(None, ge=1, le=100)
