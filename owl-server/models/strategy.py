"""策略与回测模型 — strategy / backtest_result / trade_record"""

from datetime import datetime, date
from sqlalchemy import (
    Column, BigInteger, String, DateTime, Date, SmallInteger, Integer,
    Numeric, Text, Index, Enum as SAEnum, JSON, ForeignKey,
)
from utils.database import Base


class Strategy(Base):
    __tablename__ = "strategy"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("user.id"), nullable=False)
    strategy_name = Column(String(100), nullable=False)
    strategy_type = Column(
        SAEnum("dca", "ma_cross", "momentum", "valuation", "custom", "combo", name="strategy_type_enum"),
        nullable=False,
    )
    description = Column(Text, nullable=True)
    params = Column(JSON, nullable=False, comment="策略参数JSON")
    script = Column(Text, nullable=True, comment="自定义策略Python脚本")
    script_checksum = Column(String(64), nullable=True, comment="脚本SHA256")
    version = Column(Integer, nullable=False, default=1)
    parent_version_id = Column(BigInteger, ForeignKey("strategy.id"), nullable=True)
    is_active = Column(SmallInteger, default=1)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    updated_at = Column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, nullable=False, default=0)

    __table_args__ = (
        Index("idx_user_type", "user_id", "strategy_type"),
        Index("idx_user_active", "user_id", "is_active"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "strategy_name": self.strategy_name,
            "strategy_type": self.strategy_type,
            "description": self.description,
            "params": self.params,
            "script": self.script,
            "version": self.version,
            "is_active": bool(self.is_active),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class BacktestResult(Base):
    __tablename__ = "backtest_result"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    strategy_id = Column(BigInteger, ForeignKey("strategy.id"), nullable=False)
    user_id = Column(BigInteger, ForeignKey("user.id"), nullable=False)
    fund_code = Column(String(10), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    initial_capital = Column(Numeric(18, 2), nullable=False)
    final_capital = Column(Numeric(18, 2), nullable=False)
    total_return = Column(Numeric(10, 6), nullable=False)
    annual_return = Column(Numeric(10, 6), nullable=True)
    max_drawdown = Column(Numeric(10, 6), nullable=True)
    max_drawdown_start = Column(Date, nullable=True)
    max_drawdown_end = Column(Date, nullable=True)
    sharpe_ratio = Column(Numeric(10, 4), nullable=True)
    calmar_ratio = Column(Numeric(10, 4), nullable=True)
    volatility = Column(Numeric(10, 6), nullable=True)
    win_rate = Column(Numeric(10, 6), nullable=True)
    profit_loss_ratio = Column(Numeric(10, 4), nullable=True)
    trade_count = Column(Integer, default=0)
    buy_count = Column(Integer, default=0)
    sell_count = Column(Integer, default=0)
    fee_total = Column(Numeric(18, 2), default=0)
    benchmark_code = Column(String(10), nullable=True)
    benchmark_return = Column(Numeric(10, 6), nullable=True)
    excess_return = Column(Numeric(10, 6), nullable=True)
    params_snapshot = Column(JSON, nullable=False)
    equity_curve = Column(JSON, nullable=True)
    drawdown_curve = Column(JSON, nullable=True)
    monthly_returns = Column(JSON, nullable=True)
    status = Column(
        SAEnum("running", "completed", "failed", name="backtest_status_enum"),
        nullable=False, default="running",
    )
    error_message = Column(Text, nullable=True)
    duration_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    updated_at = Column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, nullable=False, default=0)

    __table_args__ = (
        Index("idx_strategy_id", "strategy_id"),
        Index("idx_user_created", "user_id", "created_at"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "strategy_id": self.strategy_id,
            "fund_code": self.fund_code,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "initial_capital": float(self.initial_capital) if self.initial_capital else None,
            "final_capital": float(self.final_capital) if self.final_capital else None,
            "total_return": float(self.total_return) if self.total_return else None,
            "annual_return": float(self.annual_return) if self.annual_return else None,
            "max_drawdown": float(self.max_drawdown) if self.max_drawdown else None,
            "sharpe_ratio": float(self.sharpe_ratio) if self.sharpe_ratio else None,
            "calmar_ratio": float(self.calmar_ratio) if self.calmar_ratio else None,
            "volatility": float(self.volatility) if self.volatility else None,
            "win_rate": float(self.win_rate) if self.win_rate else None,
            "profit_loss_ratio": float(self.profit_loss_ratio) if self.profit_loss_ratio else None,
            "trade_count": self.trade_count,
            "buy_count": self.buy_count,
            "sell_count": self.sell_count,
            "fee_total": float(self.fee_total) if self.fee_total else 0,
            "benchmark_code": self.benchmark_code,
            "benchmark_return": float(self.benchmark_return) if self.benchmark_return else None,
            "excess_return": float(self.excess_return) if self.excess_return else None,
            "params_snapshot": self.params_snapshot,
            "equity_curve": self.equity_curve,
            "drawdown_curve": self.drawdown_curve,
            "monthly_returns": self.monthly_returns,
            "status": self.status,
            "error_message": self.error_message,
            "duration_ms": self.duration_ms,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class TradeRecord(Base):
    __tablename__ = "trade_record"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    backtest_id = Column(BigInteger, ForeignKey("backtest_result.id"), nullable=False)
    signal_date = Column(Date, nullable=False)
    trade_date = Column(Date, nullable=False, comment="实际成交日T+N")
    fund_code = Column(String(10), nullable=False)
    direction = Column(SAEnum("buy", "sell", name="trade_direction_enum"), nullable=False)
    nav = Column(Numeric(10, 4), nullable=False)
    shares = Column(Numeric(18, 2), nullable=False)
    amount = Column(Numeric(18, 2), nullable=False)
    fee_purchase = Column(Numeric(18, 2), default=0)
    fee_redeem = Column(Numeric(18, 2), default=0)
    fee_total = Column(Numeric(18, 2), default=0)
    shares_after = Column(Numeric(18, 2), nullable=False)
    cash_after = Column(Numeric(18, 2), nullable=False)
    status = Column(SAEnum("filled", "rejected", "partial", name="trade_status_enum"), nullable=False, default="filled")
    reject_reason = Column(String(200), nullable=True)
    signal_reason = Column(String(500), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    updated_at = Column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        Index("idx_backtest_date", "backtest_id", "trade_date"),
        Index("idx_backtest_direction", "backtest_id", "direction"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "backtest_id": self.backtest_id,
            "signal_date": self.signal_date.isoformat() if self.signal_date else None,
            "trade_date": self.trade_date.isoformat() if self.trade_date else None,
            "fund_code": self.fund_code,
            "direction": self.direction,
            "nav": float(self.nav) if self.nav else None,
            "shares": float(self.shares) if self.shares else None,
            "amount": float(self.amount) if self.amount else None,
            "fee_purchase": float(self.fee_purchase) if self.fee_purchase else 0,
            "fee_redeem": float(self.fee_redeem) if self.fee_redeem else 0,
            "fee_total": float(self.fee_total) if self.fee_total else 0,
            "shares_after": float(self.shares_after) if self.shares_after else None,
            "cash_after": float(self.cash_after) if self.cash_after else None,
            "status": self.status,
            "reject_reason": self.reject_reason,
            "signal_reason": self.signal_reason,
        }
