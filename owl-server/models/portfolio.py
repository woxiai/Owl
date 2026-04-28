"""持仓模型 — user_watch / user_portfolio / share_change"""

from datetime import datetime, date
from sqlalchemy import (
    Column, BigInteger, String, DateTime, Date, SmallInteger,
    Numeric, Index, Enum as SAEnum, ForeignKey,
)
from utils.database import Base


class UserWatch(Base):
    __tablename__ = "user_watch"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("user.id"), nullable=False)
    fund_code = Column(String(10), ForeignKey("fund_info.fund_code"), nullable=False)
    group_name = Column(String(50), default="默认分组")
    sort_order = Column(Numeric(10, 0), default=0)
    remark = Column(String(200), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    updated_at = Column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, nullable=False, default=0)

    __table_args__ = (
        Index("uk_user_fund", "user_id", "fund_code", unique=True),
        Index("idx_user_group", "user_id", "group_name"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "fund_code": self.fund_code,
            "group_name": self.group_name,
            "sort_order": int(self.sort_order) if self.sort_order else 0,
            "remark": self.remark,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class UserPortfolio(Base):
    __tablename__ = "user_portfolio"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("user.id"), nullable=False)
    fund_code = Column(String(10), ForeignKey("fund_info.fund_code"), nullable=False)
    fund_name = Column(String(100), nullable=True)
    shares = Column(Numeric(18, 2), nullable=False, comment="当前持有份额")
    cost_price = Column(Numeric(10, 4), nullable=False, comment="加权平均成本单价")
    total_cost = Column(Numeric(18, 2), nullable=False, comment="持仓总成本")
    buy_date = Column(Date, nullable=False, comment="首次买入日期")
    last_trade_date = Column(Date, nullable=True)
    dividend_method = Column(SAEnum("cash", "reinvest", name="portfolio_dividend_enum"), default="reinvest")
    target_profit_rate = Column(Numeric(6, 4), nullable=True)
    stop_loss_rate = Column(Numeric(6, 4), nullable=True)
    status = Column(SAEnum("holding", "cleared", name="portfolio_status_enum"), nullable=False, default="holding")
    nav_last = Column(Numeric(10, 4), nullable=True, comment="最新净值(冗余)")
    market_value = Column(Numeric(18, 2), nullable=True, comment="最新市值(冗余)")
    floating_pnl = Column(Numeric(18, 2), nullable=True, comment="浮动盈亏(冗余)")
    floating_pnl_rate = Column(Numeric(10, 6), nullable=True, comment="浮动盈亏比例(冗余)")
    data_source = Column(
        SAEnum("manual", "csv", "broker", "email", name="portfolio_source_enum"),
        default="manual",
    )
    source_detail = Column(String(200), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    updated_at = Column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, nullable=False, default=0)

    __table_args__ = (
        Index("idx_user_fund_status", "user_id", "fund_code", "status"),
        Index("idx_user_status", "user_id", "status"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "fund_code": self.fund_code,
            "fund_name": self.fund_name,
            "shares": float(self.shares) if self.shares else 0,
            "cost_price": float(self.cost_price) if self.cost_price else 0,
            "total_cost": float(self.total_cost) if self.total_cost else 0,
            "buy_date": self.buy_date.isoformat() if self.buy_date else None,
            "last_trade_date": self.last_trade_date.isoformat() if self.last_trade_date else None,
            "dividend_method": self.dividend_method,
            "target_profit_rate": float(self.target_profit_rate) if self.target_profit_rate else None,
            "stop_loss_rate": float(self.stop_loss_rate) if self.stop_loss_rate else None,
            "status": self.status,
            "nav_last": float(self.nav_last) if self.nav_last else None,
            "market_value": float(self.market_value) if self.market_value else None,
            "floating_pnl": float(self.floating_pnl) if self.floating_pnl else None,
            "floating_pnl_rate": float(self.floating_pnl_rate) if self.floating_pnl_rate else None,
            "data_source": self.data_source,
        }


class ShareChange(Base):
    __tablename__ = "share_change"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    portfolio_id = Column(BigInteger, ForeignKey("user_portfolio.id"), nullable=False)
    user_id = Column(BigInteger, ForeignKey("user.id"), nullable=False)
    fund_code = Column(String(10), nullable=False)
    change_date = Column(Date, nullable=False)
    change_type = Column(
        SAEnum("buy", "sell", "dividend_reinvest", "dividend_cash", "split", "merge", "adjust",
               name="change_type_enum"),
        nullable=False,
    )
    shares_change = Column(Numeric(18, 2), nullable=False, comment="正=增,负=减")
    shares_after = Column(Numeric(18, 2), nullable=False)
    nav = Column(Numeric(10, 4), nullable=False, comment="成交净值")
    amount = Column(Numeric(18, 2), nullable=False, comment="成交金额")
    fee_purchase = Column(Numeric(18, 2), default=0)
    fee_redeem = Column(Numeric(18, 2), default=0)
    fee_total = Column(Numeric(18, 2), default=0)
    confirm_date = Column(Date, nullable=True, comment="份额确认日T+N")
    remark = Column(String(200), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    updated_at = Column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, nullable=False, default=0)

    __table_args__ = (
        Index("idx_portfolio_date", "portfolio_id", "change_date"),
        Index("idx_user_fund_date", "user_id", "fund_code", "change_date"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "portfolio_id": self.portfolio_id,
            "fund_code": self.fund_code,
            "change_date": self.change_date.isoformat() if self.change_date else None,
            "change_type": self.change_type,
            "shares_change": float(self.shares_change) if self.shares_change else 0,
            "shares_after": float(self.shares_after) if self.shares_after else 0,
            "nav": float(self.nav) if self.nav else None,
            "amount": float(self.amount) if self.amount else 0,
            "fee_purchase": float(self.fee_purchase) if self.fee_purchase else 0,
            "fee_redeem": float(self.fee_redeem) if self.fee_redeem else 0,
            "fee_total": float(self.fee_total) if self.fee_total else 0,
            "confirm_date": self.confirm_date.isoformat() if self.confirm_date else None,
            "remark": self.remark,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
