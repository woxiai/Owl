"""回测相关 Pydantic 模型"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List


class BacktestCreateRequest(BaseModel):
    strategy_id: int
    fund_code: str
    start_date: str
    end_date: str
    initial_capital: float = Field(100000, gt=0)
    fee_purchase_rate: Optional[float] = None
    fee_redeem_discount: bool = True
    position_mode: str = Field("fixed", pattern=r"^(fixed|dynamic|full)$")
    position_ratio: float = Field(0.3, gt=0, le=1)
    dividend_method: str = Field("reinvest", pattern=r"^(cash|reinvest)$")
    simulate_t_plus_n: bool = True
    simulate_limit_buy: bool = True
    benchmark_code: Optional[str] = "000300"
    idle_interest_rate: float = Field(0.02, ge=0, le=0.1)
    slippage_rate: float = Field(0, ge=0, le=0.01)


class BacktestResponse(BaseModel):
    id: int
    strategy_id: int
    fund_code: str
    start_date: str
    end_date: str
    initial_capital: float
    final_capital: float
    total_return: float
    annual_return: Optional[float] = None
    max_drawdown: Optional[float] = None
    max_drawdown_start: Optional[str] = None
    max_drawdown_end: Optional[str] = None
    sharpe_ratio: Optional[float] = None
    calmar_ratio: Optional[float] = None
    volatility: Optional[float] = None
    win_rate: Optional[float] = None
    profit_loss_ratio: Optional[float] = None
    trade_count: int = 0
    buy_count: int = 0
    sell_count: int = 0
    fee_total: float = 0
    benchmark_code: Optional[str] = None
    benchmark_return: Optional[float] = None
    excess_return: Optional[float] = None
    params_snapshot: Dict[str, Any]
    equity_curve: Optional[Dict[str, Any]] = None
    drawdown_curve: Optional[Dict[str, Any]] = None
    monthly_returns: Optional[Dict[str, Any]] = None
    status: str = "running"
    error_message: Optional[str] = None
    duration_ms: Optional[int] = None
    created_at: Optional[str] = None


class BacktestListQuery(BaseModel):
    strategy_id: Optional[int] = None
    fund_code: Optional[str] = None
    status: Optional[str] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class TradeRecordResponse(BaseModel):
    id: int
    backtest_id: int
    signal_date: str
    trade_date: str
    fund_code: str
    direction: str
    nav: float
    shares: float
    amount: float
    fee_purchase: float = 0
    fee_redeem: float = 0
    fee_total: float = 0
    shares_after: float
    cash_after: float
    status: str = "filled"
    reject_reason: Optional[str] = None
    signal_reason: Optional[str] = None
