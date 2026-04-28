"""交易日历工具 — 判断交易日、获取交易日列表"""

from datetime import date, timedelta
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models.fund import TradeCalendar


async def is_trading_day(db: AsyncSession, target_date: date, market: str = "CN") -> bool:
    """判断指定日期是否为交易日"""
    result = await db.execute(
        select(TradeCalendar.is_trading_day).where(
            TradeCalendar.date == target_date,
            TradeCalendar.market == market,
        )
    )
    row = result.scalar_one_or_none()
    if row is not None:
        return bool(row)
    # 无记录时，简单判断：周末非交易日
    return target_date.weekday() < 5


async def get_trading_days(
    db: AsyncSession,
    start_date: date,
    end_date: date,
    market: str = "CN",
) -> List[date]:
    """获取日期范围内的交易日列表"""
    result = await db.execute(
        select(TradeCalendar.date)
        .where(
            TradeCalendar.date >= start_date,
            TradeCalendar.date <= end_date,
            TradeCalendar.market == market,
            TradeCalendar.is_trading_day == 1,
        )
        .order_by(TradeCalendar.date)
    )
    rows = result.scalars().all()
    if rows:
        return list(rows)
    # 降级：使用简单工作日判断
    trading_days = []
    current = start_date
    while current <= end_date:
        if current.weekday() < 5:
            trading_days.append(current)
        current += timedelta(days=1)
    return trading_days


async def get_next_trading_day(
    db: AsyncSession,
    target_date: date,
    market: str = "CN",
) -> Optional[date]:
    """获取指定日期之后的下一个交易日"""
    result = await db.execute(
        select(TradeCalendar.date)
        .where(
            TradeCalendar.date > target_date,
            TradeCalendar.market == market,
            TradeCalendar.is_trading_day == 1,
        )
        .order_by(TradeCalendar.date)
        .limit(1)
    )
    row = result.scalar_one_or_none()
    if row:
        return row
    # 降级：简单向后找工作日
    current = target_date + timedelta(days=1)
    for _ in range(10):
        if current.weekday() < 5:
            return current
        current += timedelta(days=1)
    return None


async def get_prev_trading_day(
    db: AsyncSession,
    target_date: date,
    market: str = "CN",
) -> Optional[date]:
    """获取指定日期之前的上一个交易日"""
    result = await db.execute(
        select(TradeCalendar.date)
        .where(
            TradeCalendar.date < target_date,
            TradeCalendar.market == market,
            TradeCalendar.is_trading_day == 1,
        )
        .order_by(TradeCalendar.date.desc())
        .limit(1)
    )
    row = result.scalar_one_or_none()
    if row:
        return row
    current = target_date - timedelta(days=1)
    for _ in range(10):
        if current.weekday() < 5:
            return current
        current -= timedelta(days=1)
    return None


async def get_trade_day_offset(
    db: AsyncSession,
    target_date: date,
    offset: int,
    market: str = "CN",
) -> Optional[date]:
    """获取指定交易日偏移量的日期（offset>0 向后，offset<0 向前）"""
    if offset > 0:
        start = target_date + timedelta(days=1)
        end = start + timedelta(days=offset * 3)
    else:
        end = target_date - timedelta(days=1)
        start = end - timedelta(days=abs(offset) * 3)

    trading_days = await get_trading_days(db, start, end, market)
    if offset > 0 and len(trading_days) >= offset:
        return trading_days[offset - 1]
    elif offset < 0 and len(trading_days) >= abs(offset):
        return trading_days[len(trading_days) + offset]
    return None
