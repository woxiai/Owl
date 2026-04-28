"""信号模型 — signal_rule / signal / push_config"""

from datetime import datetime
from sqlalchemy import (
    Column, BigInteger, String, DateTime, Date, Time, SmallInteger, Integer,
    Numeric, Text, Index, Enum as SAEnum, JSON, ForeignKey,
)
from utils.database import Base


class SignalRule(Base):
    __tablename__ = "signal_rule"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    strategy_id = Column(BigInteger, ForeignKey("strategy.id"), nullable=False)
    user_id = Column(BigInteger, ForeignKey("user.id"), nullable=False)
    fund_code = Column(String(10), nullable=False)
    rule_name = Column(String(100), nullable=False)
    rule_type = Column(
        SAEnum("ma_cross", "macd_cross", "kdj_cross", "rsi_over", "boll_break",
               "valuation", "dca", "stop_profit_loss", "custom", name="rule_type_enum"),
        nullable=False,
    )
    rule_params = Column(JSON, nullable=False)
    buy_condition = Column(Text, nullable=True)
    sell_condition = Column(Text, nullable=True)
    push_channels = Column(JSON, nullable=True)
    cooldown_minutes = Column(Integer, default=60)
    signal_strength_rule = Column(JSON, nullable=True)
    is_active = Column(SmallInteger, default=1)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    updated_at = Column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, nullable=False, default=0)

    __table_args__ = (
        Index("idx_user_active", "user_id", "is_active"),
        Index("idx_strategy", "strategy_id"),
    )


class Signal(Base):
    __tablename__ = "signal"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("user.id"), nullable=False)
    fund_code = Column(String(10), nullable=False)
    fund_name = Column(String(100), nullable=True)
    rule_id = Column(BigInteger, ForeignKey("signal_rule.id"), nullable=True)
    strategy_id = Column(BigInteger, ForeignKey("strategy.id"), nullable=True)
    signal_type = Column(
        SAEnum("ma_cross", "macd_cross", "kdj_cross", "rsi_over", "boll_break",
               "valuation", "dca", "stop_profit", "stop_loss", "custom", name="signal_type_enum"),
        nullable=False,
    )
    direction = Column(SAEnum("buy", "sell", name="signal_direction_enum"), nullable=False)
    strength = Column(SAEnum("strong", "medium", "weak", name="signal_strength_enum"), default="medium")
    trigger_nav = Column(Numeric(10, 4), nullable=False)
    trigger_date = Column(Date, nullable=False)
    trigger_time = Column(DateTime, nullable=False)
    reason = Column(Text, nullable=False)
    indicator_snapshot = Column(JSON, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    status = Column(
        SAEnum("pending", "executed", "ignored", "expired", name="signal_status_enum"),
        nullable=False, default="pending",
    )
    executed_at = Column(DateTime, nullable=True)
    executed_nav = Column(Numeric(10, 4), nullable=True)
    executed_profit_rate = Column(Numeric(10, 6), nullable=True)
    push_status = Column(JSON, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    updated_at = Column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, nullable=False, default=0)

    __table_args__ = (
        Index("idx_user_status_date", "user_id", "status", "trigger_date"),
        Index("idx_user_fund", "user_id", "fund_code"),
        Index("idx_trigger_date", "trigger_date"),
        Index("idx_expires", "status", "expires_at"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "fund_code": self.fund_code,
            "fund_name": self.fund_name,
            "rule_id": self.rule_id,
            "strategy_id": self.strategy_id,
            "signal_type": self.signal_type,
            "direction": self.direction,
            "strength": self.strength,
            "trigger_nav": float(self.trigger_nav) if self.trigger_nav else None,
            "trigger_date": self.trigger_date.isoformat() if self.trigger_date else None,
            "trigger_time": self.trigger_time.isoformat() if self.trigger_time else None,
            "reason": self.reason,
            "indicator_snapshot": self.indicator_snapshot,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "status": self.status,
            "executed_at": self.executed_at.isoformat() if self.executed_at else None,
            "executed_nav": float(self.executed_nav) if self.executed_nav else None,
            "executed_profit_rate": float(self.executed_profit_rate) if self.executed_profit_rate else None,
            "push_status": self.push_status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class PushConfig(Base):
    __tablename__ = "push_config"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("user.id"), nullable=False)
    channel = Column(
        SAEnum("in_app", "email", "wechat", "dingtalk", "feishu", name="push_channel_enum"),
        nullable=False,
    )
    is_enabled = Column(SmallInteger, default=0)
    config = Column(JSON, nullable=True, comment="渠道配置(密钥/webhook等,加密存储)")
    dnd_start = Column(Time, nullable=True, comment="免打扰开始时间")
    dnd_end = Column(Time, nullable=True, comment="免打扰结束时间")
    rate_limit = Column(Integer, default=10, comment="每小时推送上限")
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    updated_at = Column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        Index("uk_user_channel", "user_id", "channel", unique=True),
    )
