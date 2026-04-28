"""持仓相关 Pydantic 模型"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date


class PortfolioCreateRequest(BaseModel):
    fund_code: str
    shares: float = Field(..., gt=0)
    cost_price: float = Field(..., gt=0)
    buy_date: str
    dividend_method: str = Field("reinvest", pattern=r"^(cash|reinvest)$")
    target_profit_rate: Optional[float] = None
    stop_loss_rate: Optional[float] = None
    data_source: str = "manual"
    source_detail: Optional[str] = None
    remark: Optional[str] = None


class PortfolioUpdateRequest(BaseModel):
    shares: Optional[float] = Field(None, gt=0)
    cost_price: Optional[float] = Field(None, gt=0)
    target_profit_rate: Optional[float] = None
    stop_loss_rate: Optional[float] = None
    dividend_method: Optional[str] = None


class PortfolioResponse(BaseModel):
    id: int
    user_id: int
    fund_code: str
    fund_name: Optional[str] = None
    shares: float
    cost_price: float
    total_cost: float
    buy_date: str
    last_trade_date: Optional[str] = None
    dividend_method: str = "reinvest"
    target_profit_rate: Optional[float] = None
    stop_loss_rate: Optional[float] = None
    status: str = "holding"
    nav_last: Optional[float] = None
    market_value: Optional[float] = None
    floating_pnl: Optional[float] = None
    floating_pnl_rate: Optional[float] = None
    data_source: str = "manual"


class PortfolioListQuery(BaseModel):
    status: Optional[str] = None
    fund_type: Optional[str] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class PortfolioImportRequest(BaseModel):
    import_type: str = Field("csv", pattern=r"^(csv|excel)$")
    file_name: Optional[str] = None


class PortfolioAnalysisResponse(BaseModel):
    total_market_value: float = 0
    total_cost: float = 0
    total_pnl: float = 0
    total_pnl_rate: float = 0
    today_pnl: float = 0
    by_type: List[dict] = Field(default_factory=list)
    by_fund: List[dict] = Field(default_factory=list)
