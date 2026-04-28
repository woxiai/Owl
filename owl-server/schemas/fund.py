"""基金与净值相关 Pydantic 模型"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date


class FundListQuery(BaseModel):
    keyword: Optional[str] = None
    fund_type: Optional[str] = None
    status: Optional[str] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)
    sort_by: str = "fund_code"
    order: str = "asc"


class FundInfoResponse(BaseModel):
    fund_code: str
    fund_name: str
    fund_short_name: Optional[str] = None
    pinyin_abbr: Optional[str] = None
    fund_type: str
    fund_style: Optional[str] = None
    manager: Optional[str] = None
    company: Optional[str] = None
    size: Optional[float] = None
    fee_rate_purchase: float = 0
    fee_rate_manage: float = 0
    fee_rate_custody: float = 0
    status: str = "normal"
    is_qdii: bool = False
    confirm_days: int = 1
    min_buy_amount: float = 10
    max_buy_amount: Optional[float] = None
    nav_last: Optional[float] = None
    nav_date_last: Optional[str] = None


class NavHistoryQuery(BaseModel):
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class NavHistoryResponse(BaseModel):
    id: int
    fund_code: str
    nav_date: str
    nav: float
    acc_nav: float
    daily_return: Optional[float] = None
    nav_type: str = "confirmed"
    source: Optional[str] = None


class CollectRequest(BaseModel):
    fund_code: Optional[str] = None
    source: Optional[str] = None


class BackfillRequest(BaseModel):
    fund_code: str
    start_date: str
    end_date: str
    source: Optional[str] = None


class WatchAddRequest(BaseModel):
    fund_code: str
    group_name: str = "默认分组"
    remark: Optional[str] = None


class WatchResponse(BaseModel):
    id: int
    fund_code: str
    group_name: str
    sort_order: int = 0
    remark: Optional[str] = None
    created_at: Optional[str] = None
    fund_name: Optional[str] = None
    nav_last: Optional[float] = None
    daily_return: Optional[float] = None
