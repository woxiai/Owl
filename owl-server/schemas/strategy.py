"""策略相关 Pydantic 模型"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any


class StrategyCreateRequest(BaseModel):
    strategy_name: str = Field(..., min_length=1, max_length=100)
    strategy_type: str = Field(..., pattern=r"^(dca|ma_cross|momentum|valuation|custom|combo)$")
    description: Optional[str] = None
    params: Dict[str, Any] = Field(default_factory=dict)
    script: Optional[str] = None


class StrategyUpdateRequest(BaseModel):
    strategy_name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    params: Optional[Dict[str, Any]] = None
    script: Optional[str] = None
    is_active: Optional[bool] = None


class StrategyResponse(BaseModel):
    id: int
    user_id: int
    strategy_name: str
    strategy_type: str
    description: Optional[str] = None
    params: Dict[str, Any]
    script: Optional[str] = None
    version: int = 1
    is_active: bool = True
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class StrategyListQuery(BaseModel):
    strategy_type: Optional[str] = None
    is_active: Optional[bool] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class SignalRuleCreateRequest(BaseModel):
    strategy_id: int
    fund_code: str
    rule_name: str = Field(..., max_length=100)
    rule_type: str
    rule_params: Dict[str, Any] = Field(default_factory=dict)
    buy_condition: Optional[str] = None
    sell_condition: Optional[str] = None
    push_channels: Optional[Dict[str, Any]] = None
    cooldown_minutes: int = 60
    is_active: bool = True
