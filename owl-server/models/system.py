"""系统管理模型 — collect_task / system_log"""

from datetime import datetime
from sqlalchemy import (
    Column, BigInteger, String, DateTime, Date, SmallInteger, Integer,
    Numeric, Text, Index, Enum as SAEnum, JSON,
)
from utils.database import Base


class CollectTask(Base):
    __tablename__ = "collect_task"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    task_type = Column(
        SAEnum("daily", "backfill", "manual", name="task_type_enum"),
        nullable=False,
    )
    fund_code = Column(String(10), nullable=True, comment="NULL=全量采集")
    fund_codes_count = Column(Integer, default=0)
    start_date = Column(Date, nullable=True, comment="补采起始日期")
    end_date = Column(Date, nullable=True)
    source = Column(String(50), nullable=True)
    status = Column(
        SAEnum("pending", "running", "completed", "failed", "partial", name="task_status_enum"),
        nullable=False,
    )
    total_count = Column(Integer, default=0)
    success_count = Column(Integer, default=0)
    fail_count = Column(Integer, default=0)
    skip_count = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)
    duration_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    updated_at = Column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        Index("idx_status_created", "status", "created_at"),
        Index("idx_type_created", "task_type", "created_at"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "task_type": self.task_type,
            "fund_code": self.fund_code,
            "fund_codes_count": self.fund_codes_count,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "source": self.source,
            "status": self.status,
            "total_count": self.total_count,
            "success_count": self.success_count,
            "fail_count": self.fail_count,
            "skip_count": self.skip_count,
            "error_message": self.error_message,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
            "duration_ms": self.duration_ms,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class SystemLog(Base):
    __tablename__ = "system_log"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=True)
    module = Column(
        SAEnum("collect", "indicator", "backtest", "signal", "portfolio", "auth", "system",
               name="log_module_enum"),
        nullable=False,
    )
    action = Column(String(100), nullable=False)
    target_type = Column(String(50), nullable=True)
    target_id = Column(String(100), nullable=True)
    level = Column(
        SAEnum("debug", "info", "warn", "error", name="log_level_enum"),
        nullable=False, default="info",
    )
    message = Column(Text, nullable=False)
    detail = Column(JSON, nullable=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)
    duration_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)

    __table_args__ = (
        Index("idx_module_level", "module", "level", "created_at"),
        Index("idx_user_created", "user_id", "created_at"),
        Index("idx_created", "created_at"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "module": self.module,
            "action": self.action,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "level": self.level,
            "message": self.message,
            "detail": self.detail,
            "ip_address": self.ip_address,
            "duration_ms": self.duration_ms,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
