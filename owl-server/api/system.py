"""系统管理接口"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from utils.database import get_db
from utils.security import get_current_user
from models.user import User
from models.fund import TradeCalendar
from models.system import CollectTask, SystemLog

router = APIRouter(prefix="/api/system", tags=["系统管理"])


@router.get("/calendar")
async def get_trade_calendar(
    start_date: str = Query(...),
    end_date: str = Query(...),
    market: str = Query("CN"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """交易日历查询"""
    result = await db.execute(
        select(TradeCalendar).where(
            TradeCalendar.date >= start_date,
            TradeCalendar.date <= end_date,
            TradeCalendar.market == market,
        ).order_by(TradeCalendar.date)
    )
    calendars = result.scalars().all()

    return {
        "code": 0,
        "msg": "ok",
        "data": [
            {
                "date": c.date.isoformat(),
                "is_trading_day": bool(c.is_trading_day),
                "market": c.market,
                "reason": c.reason,
            }
            for c in calendars
        ],
    }


@router.get("/tasks")
async def list_collect_tasks(
    task_type: str = Query(None),
    status: str = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """采集任务状态"""
    query = select(CollectTask)
    if task_type:
        query = query.where(CollectTask.task_type == task_type)
    if status:
        query = query.where(CollectTask.status == status)

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    offset = (page - 1) * page_size
    result = await db.execute(query.order_by(CollectTask.created_at.desc()).offset(offset).limit(page_size))
    tasks = result.scalars().all()

    return {
        "code": 0,
        "msg": "ok",
        "data": [t.to_dict() for t in tasks],
        "total": total,
    }


@router.get("/logs")
async def list_system_logs(
    module: str = Query(None),
    level: str = Query(None),
    action: str = Query(None),
    start_date: str = Query(None),
    end_date: str = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """系统日志"""
    query = select(SystemLog)
    if module:
        query = query.where(SystemLog.module == module)
    if level:
        query = query.where(SystemLog.level == level)
    if action:
        query = query.where(SystemLog.action == action)
    if start_date:
        query = query.where(SystemLog.created_at >= start_date)
    if end_date:
        query = query.where(SystemLog.created_at <= end_date)

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    offset = (page - 1) * page_size
    result = await db.execute(query.order_by(SystemLog.created_at.desc()).offset(offset).limit(page_size))
    logs = result.scalars().all()

    return {
        "code": 0,
        "msg": "ok",
        "data": [l.to_dict() for l in logs],
        "total": total,
    }
