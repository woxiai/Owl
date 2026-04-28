"""K线与指标相关 Pydantic 模型"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum


class KlinePeriod(str, Enum):
    daily = "daily"
    weekly = "weekly"
    monthly = "monthly"
    quarterly = "quarterly"
    yearly = "yearly"


class KlineQuery(BaseModel):
    period: KlinePeriod = KlinePeriod.daily
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    custom_period_days: Optional[int] = Field(None, ge=2, le=365)


class KlineBar(BaseModel):
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: Optional[float] = None
    acc_nav: Optional[float] = None
    daily_return: Optional[float] = None


class KlineResponse(BaseModel):
    fund_code: str
    period: str
    bars: List[KlineBar]


class IndicatorName(str, Enum):
    ma = "ma"
    ema = "ema"
    macd = "macd"
    kdj = "kdj"
    rsi = "rsi"
    boll = "boll"
    atr = "atr"


class IndicatorQuery(BaseModel):
    indicators: str = Field("ma,macd", description="逗号分隔的指标名称")
    params: Optional[Dict[str, Any]] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None


class IndicatorDataPoint(BaseModel):
    date: str
    values: Dict[str, Optional[float]]


class IndicatorResponse(BaseModel):
    fund_code: str
    indicators: List[str]
    data: List[IndicatorDataPoint]


class CompareQuery(BaseModel):
    codes: str = Field(..., description="逗号分隔的基金代码")
    start_date: Optional[str] = None
    end_date: Optional[str] = None


class CompareDataPoint(BaseModel):
    date: str
    funds: Dict[str, Optional[float]]


class CompareResponse(BaseModel):
    funds: List[Dict[str, Any]]
    data: List[CompareDataPoint]
