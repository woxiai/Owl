"""信号接口"""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from utils.database import get_db
from utils.security import get_current_user, get_current_user_id
from models.user import User
from models.signal import Signal, PushConfig
from schemas.signal import SignalMarkRequest, PushConfigUpdateRequest

router = APIRouter(prefix="/api/signals", tags=["信号"])


@router.get("")
async def list_signals(
    fund_code: str = Query(None),
    status: str = Query(None),
    direction: str = Query(None),
    strength: str = Query(None),
    signal_type: str = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """信号列表"""
    query = select(Signal).where(Signal.user_id == user_id, Signal.is_deleted == 0)
    if fund_code:
        query = query.where(Signal.fund_code == fund_code)
    if status:
        query = query.where(Signal.status == status)
    if direction:
        query = query.where(Signal.direction == direction)
    if strength:
        query = query.where(Signal.strength == strength)
    if signal_type:
        query = query.where(Signal.signal_type == signal_type)

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    offset = (page - 1) * page_size
    result = await db.execute(
        query.order_by(Signal.trigger_date.desc()).offset(offset).limit(page_size)
    )
    signals = result.scalars().all()

    return {
        "code": 0,
        "msg": "ok",
        "data": [s.to_dict() for s in signals],
        "total": total,
    }


@router.put("/{signal_id}/mark")
async def mark_signal(
    signal_id: int,
    req: SignalMarkRequest,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """标记信号状态"""
    result = await db.execute(
        select(Signal).where(
            Signal.id == signal_id,
            Signal.user_id == user_id,
            Signal.is_deleted == 0,
        )
    )
    signal = result.scalar_one_or_none()
    if not signal:
        raise HTTPException(status_code=404, detail="信号不存在")

    signal.status = req.status
    if req.status == "executed":
        signal.executed_at = datetime.now()
        # 获取最新净值作为执行净值
        from models.fund import NavHistory
        nav_result = await db.execute(
            select(NavHistory.nav).where(
                NavHistory.fund_code == signal.fund_code,
                NavHistory.is_deleted == 0,
            ).order_by(NavHistory.nav_date.desc()).limit(1)
        )
        nav = nav_result.scalar_one_or_none()
        if nav:
            signal.executed_nav = nav

    await db.flush()
    return {"code": 0, "msg": "ok", "data": signal.to_dict()}


@router.get("/accuracy")
async def signal_accuracy(
    days: int = Query(30, ge=1, le=365),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """信号准确率统计"""
    from datetime import timedelta
    since = datetime.now() - timedelta(days=days)

    # 总信号数
    total_result = await db.execute(
        select(func.count()).select_from(
            select(Signal).where(
                Signal.user_id == user_id,
                Signal.trigger_time >= since,
                Signal.is_deleted == 0,
            ).subquery()
        )
    )
    total_signals = total_result.scalar() or 0

    # 已执行信号数
    executed_result = await db.execute(
        select(func.count()).select_from(
            select(Signal).where(
                Signal.user_id == user_id,
                Signal.trigger_time >= since,
                Signal.status == "executed",
                Signal.is_deleted == 0,
            ).subquery()
        )
    )
    executed_signals = executed_result.scalar() or 0

    # 准确率（后续收益率>0的已执行信号）
    profitable_result = await db.execute(
        select(func.count()).select_from(
            select(Signal).where(
                Signal.user_id == user_id,
                Signal.trigger_time >= since,
                Signal.status == "executed",
                Signal.executed_profit_rate > 0,
                Signal.is_deleted == 0,
            ).subquery()
        )
    )
    profitable_signals = profitable_result.scalar() or 0
    accuracy_rate = profitable_signals / executed_signals if executed_signals > 0 else 0

    # 按策略分组
    from models.strategy import Strategy
    strategy_result = await db.execute(
        select(Strategy.id, Strategy.strategy_name, func.count(Signal.id).label("signal_count"))
        .join(Signal, Signal.strategy_id == Strategy.id, isouter=True)
        .where(
            Strategy.user_id == user_id,
            Strategy.is_deleted == 0,
        )
        .group_by(Strategy.id, Strategy.strategy_name)
    )
    by_strategy = [
        {"strategy_id": row[0], "strategy_name": row[1], "signal_count": row[2]}
        for row in strategy_result.all()
    ]

    return {
        "code": 0,
        "msg": "ok",
        "data": {
            "total_signals": total_signals,
            "executed_signals": executed_signals,
            "accuracy_rate": round(accuracy_rate, 6),
            "by_strategy": by_strategy,
        },
    }


@router.get("/push-config")
async def get_push_configs(
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """获取推送配置"""
    result = await db.execute(
        select(PushConfig).where(PushConfig.user_id == user_id)
    )
    configs = result.scalars().all()
    return {
        "code": 0,
        "msg": "ok",
        "data": [
            {
                "id": c.id,
                "channel": c.channel,
                "is_enabled": bool(c.is_enabled),
                "dnd_start": c.dnd_start.isoformat() if c.dnd_start else None,
                "dnd_end": c.dnd_end.isoformat() if c.dnd_end else None,
                "rate_limit": c.rate_limit,
            }
            for c in configs
        ],
    }


@router.put("/push-config")
async def update_push_config(
    req: PushConfigUpdateRequest,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """更新推送配置"""
    result = await db.execute(
        select(PushConfig).where(
            PushConfig.user_id == user_id,
            PushConfig.channel == req.channel,
        )
    )
    config = result.scalar_one_or_none()

    if not config:
        # 创建
        config = PushConfig(
            user_id=user_id,
            channel=req.channel,
            is_enabled=int(req.is_enabled) if req.is_enabled is not None else 0,
            config=req.config,
        )
        if req.dnd_start:
            config.dnd_start = req.dnd_start
        if req.dnd_end:
            config.dnd_end = req.dnd_end
        if req.rate_limit:
            config.rate_limit = req.rate_limit
        db.add(config)
    else:
        # 更新
        if req.is_enabled is not None:
            config.is_enabled = int(req.is_enabled)
        if req.config is not None:
            config.config = req.config
        if req.dnd_start is not None:
            from datetime import time
            config.dnd_start = time.fromisoformat(req.dnd_start)
        if req.dnd_end is not None:
            from datetime import time
            config.dnd_end = time.fromisoformat(req.dnd_end)
        if req.rate_limit is not None:
            config.rate_limit = req.rate_limit

    await db.flush()
    return {"code": 0, "msg": "ok", "data": None}
