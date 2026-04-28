"""基金数据模型 — fund_info / nav_history / fund_status_log / trade_calendar"""

from datetime import datetime, date
from sqlalchemy import (
    Column, BigInteger, String, DateTime, Date, SmallInteger,
    Numeric, Text, Index, Enum as SAEnum, JSON,
)
from utils.database import Base


class FundInfo(Base):
    __tablename__ = "fund_info"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    fund_code = Column(String(10), unique=True, nullable=False, index=True)
    fund_name = Column(String(100), nullable=False)
    fund_short_name = Column(String(50), nullable=True)
    pinyin_abbr = Column(String(20), nullable=True, index=True)
    fund_type = Column(
        SAEnum("stock", "mixed", "bond", "index", "qdii", "fof", "money", "commodity", "reit", "other",
               name="fund_type_enum"),
        nullable=False,
    )
    fund_style = Column(String(50), nullable=True)
    benchmark = Column(String(200), nullable=True)
    manager = Column(String(50), nullable=True)
    manage_date = Column(Date, nullable=True)
    company = Column(String(100), nullable=True)
    establish_date = Column(Date, nullable=True)
    size = Column(Numeric(18, 2), nullable=True, comment="基金规模（亿元）")
    size_date = Column(Date, nullable=True)
    fee_rate_purchase = Column(Numeric(6, 4), default=0, comment="申购费率")
    fee_rate_purchase_discount = Column(Numeric(6, 4), nullable=True, comment="折扣申购费率")
    fee_rate_redeem = Column(JSON, nullable=True, comment="赎回费率阶梯JSON")
    fee_rate_manage = Column(Numeric(6, 4), default=0, comment="管理费率(年%)")
    fee_rate_custody = Column(Numeric(6, 4), default=0, comment="托管费率(年%)")
    fee_rate_service = Column(Numeric(6, 4), default=0, comment="销售服务费率(年%)")
    min_buy_amount = Column(Numeric(18, 2), default=10)
    max_buy_amount = Column(Numeric(18, 2), nullable=True, comment="NULL=无限制")
    min_hold_amount = Column(Numeric(18, 2), nullable=True)
    status = Column(
        SAEnum("normal", "suspend_buy", "suspend_all", "liquidating", "delisted", name="fund_status_enum"),
        nullable=False, default="normal", index=True,
    )
    is_qdii = Column(SmallInteger, default=0)
    confirm_days = Column(SmallInteger, default=1, comment="份额确认天数 T+N")
    dividend_method = Column(SAEnum("cash", "reinvest", "both", name="dividend_enum"), default="both")
    nav_last = Column(Numeric(10, 4), nullable=True, comment="最新单位净值(冗余)")
    nav_date_last = Column(Date, nullable=True, comment="最新净值日期(冗余)")
    nav_updated_at = Column(DateTime, nullable=True)
    data_source = Column(String(50), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    updated_at = Column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, nullable=False, default=0)

    __table_args__ = (
        Index("idx_fund_type", "fund_type"),
        Index("idx_pinyin", "pinyin_abbr"),
        Index("idx_status", "status"),
    )

    def to_dict(self):
        return {
            "fund_code": self.fund_code,
            "fund_name": self.fund_name,
            "fund_short_name": self.fund_short_name,
            "pinyin_abbr": self.pinyin_abbr,
            "fund_type": self.fund_type,
            "fund_style": self.fund_style,
            "benchmark": self.benchmark,
            "manager": self.manager,
            "company": self.company,
            "size": float(self.size) if self.size else None,
            "fee_rate_purchase": float(self.fee_rate_purchase) if self.fee_rate_purchase else 0,
            "fee_rate_manage": float(self.fee_rate_manage) if self.fee_rate_manage else 0,
            "fee_rate_custody": float(self.fee_rate_custody) if self.fee_rate_custody else 0,
            "status": self.status,
            "is_qdii": bool(self.is_qdii),
            "confirm_days": self.confirm_days,
            "min_buy_amount": float(self.min_buy_amount) if self.min_buy_amount else 10,
            "max_buy_amount": float(self.max_buy_amount) if self.max_buy_amount else None,
            "nav_last": float(self.nav_last) if self.nav_last else None,
            "nav_date_last": self.nav_date_last.isoformat() if self.nav_date_last else None,
        }


class NavHistory(Base):
    __tablename__ = "nav_history"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    fund_code = Column(String(10), nullable=False)
    nav_date = Column(Date, nullable=False)
    nav = Column(Numeric(10, 4), nullable=False, comment="单位净值")
    acc_nav = Column(Numeric(10, 4), nullable=False, comment="累计净值")
    daily_return = Column(Numeric(10, 6), nullable=True, comment="日涨跌幅")
    weekly_return = Column(Numeric(10, 6), nullable=True)
    monthly_return = Column(Numeric(10, 6), nullable=True)
    nav_type = Column(SAEnum("confirmed", "estimated", name="nav_type_enum"), default="confirmed")
    source = Column(String(50), nullable=True)
    is_verified = Column(SmallInteger, default=0)
    is_adjusted = Column(SmallInteger, default=0)
    adjust_reason = Column(String(500), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    updated_at = Column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, nullable=False, default=0)

    __table_args__ = (
        Index("uk_fund_date", "fund_code", "nav_date", unique=True),
        Index("idx_nav_date", "nav_date"),
        Index("idx_fund_date_range", "fund_code", "nav_date"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "fund_code": self.fund_code,
            "nav_date": self.nav_date.isoformat() if self.nav_date else None,
            "nav": float(self.nav) if self.nav else None,
            "acc_nav": float(self.acc_nav) if self.acc_nav else None,
            "daily_return": float(self.daily_return) if self.daily_return else None,
            "nav_type": self.nav_type,
            "source": self.source,
        }


class FundStatusLog(Base):
    __tablename__ = "fund_status_log"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    fund_code = Column(String(10), nullable=False)
    old_status = Column(String(20), nullable=True)
    new_status = Column(String(20), nullable=False)
    limit_amount = Column(Numeric(18, 2), nullable=True)
    effective_date = Column(Date, nullable=False)
    source = Column(String(50), nullable=True)
    remark = Column(String(500), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    updated_at = Column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        Index("idx_fund_effective", "fund_code", "effective_date"),
    )


class TradeCalendar(Base):
    __tablename__ = "trade_calendar"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False)
    is_trading_day = Column(SmallInteger, nullable=False, comment="1=是, 0=否")
    market = Column(SAEnum("CN", "HK", "US", name="market_enum"), nullable=False, default="CN")
    reason = Column(String(50), nullable=True, comment="非交易日原因")
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    updated_at = Column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        Index("uk_date_market", "date", "market", unique=True),
        Index("idx_market_trading", "market", "is_trading_day", "date"),
    )
