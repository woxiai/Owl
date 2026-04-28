"""策略接口"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from utils.database import get_db
from utils.security import get_current_user, get_current_user_id
from models.user import User
from models.strategy import Strategy
from models.signal import SignalRule
from schemas.strategy import StrategyCreateRequest, StrategyUpdateRequest, SignalRuleCreateRequest

router = APIRouter(prefix="/api/strategies", tags=["策略"])


@router.get("")
async def list_strategies(
    strategy_type: str = Query(None),
    is_active: bool = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """策略列表"""
    query = select(Strategy).where(Strategy.user_id == user_id, Strategy.is_deleted == 0)
    if strategy_type:
        query = query.where(Strategy.strategy_type == strategy_type)
    if is_active is not None:
        query = query.where(Strategy.is_active == int(is_active))

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    offset = (page - 1) * page_size
    result = await db.execute(query.order_by(Strategy.created_at.desc()).offset(offset).limit(page_size))
    strategies = result.scalars().all()

    return {
        "code": 0,
        "msg": "ok",
        "data": [s.to_dict() for s in strategies],
        "total": total,
    }


@router.post("")
async def create_strategy(
    req: StrategyCreateRequest,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """创建策略"""
    import hashlib
    script_checksum = None
    if req.script:
        script_checksum = hashlib.sha256(req.script.encode()).hexdigest()

    strategy = Strategy(
        user_id=user_id,
        strategy_name=req.strategy_name,
        strategy_type=req.strategy_type,
        description=req.description,
        params=req.params,
        script=req.script,
        script_checksum=script_checksum,
    )
    db.add(strategy)
    await db.flush()

    return {"code": 0, "msg": "ok", "data": strategy.to_dict()}


@router.get("/{strategy_id}")
async def get_strategy(
    strategy_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """获取策略详情"""
    result = await db.execute(
        select(Strategy).where(
            Strategy.id == strategy_id,
            Strategy.user_id == user_id,
            Strategy.is_deleted == 0,
        )
    )
    strategy = result.scalar_one_or_none()
    if not strategy:
        raise HTTPException(status_code=404, detail="策略不存在")

    return {"code": 0, "msg": "ok", "data": strategy.to_dict()}


@router.put("/{strategy_id}")
async def update_strategy(
    strategy_id: int,
    req: StrategyUpdateRequest,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """更新策略"""
    result = await db.execute(
        select(Strategy).where(
            Strategy.id == strategy_id,
            Strategy.user_id == user_id,
            Strategy.is_deleted == 0,
        )
    )
    strategy = result.scalar_one_or_none()
    if not strategy:
        raise HTTPException(status_code=404, detail="策略不存在")

    import hashlib
    if req.strategy_name is not None:
        strategy.strategy_name = req.strategy_name
    if req.description is not None:
        strategy.description = req.description
    if req.params is not None:
        strategy.params = req.params
    if req.script is not None:
        strategy.script = req.script
        strategy.script_checksum = hashlib.sha256(req.script.encode()).hexdigest()
        strategy.version += 1
    if req.is_active is not None:
        strategy.is_active = int(req.is_active)

    await db.flush()
    return {"code": 0, "msg": "ok", "data": strategy.to_dict()}


@router.delete("/{strategy_id}")
async def delete_strategy(
    strategy_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """删除策略"""
    result = await db.execute(
        select(Strategy).where(
            Strategy.id == strategy_id,
            Strategy.user_id == user_id,
            Strategy.is_deleted == 0,
        )
    )
    strategy = result.scalar_one_or_none()
    if not strategy:
        raise HTTPException(status_code=404, detail="策略不存在")

    strategy.is_deleted = 1
    await db.flush()
    return {"code": 0, "msg": "ok", "data": None}


@router.post("/{strategy_id}/rules")
async def create_signal_rule(
    strategy_id: int,
    req: SignalRuleCreateRequest,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """创建信号规则"""
    # 验证策略属于当前用户
    result = await db.execute(
        select(Strategy).where(
            Strategy.id == strategy_id,
            Strategy.user_id == user_id,
            Strategy.is_deleted == 0,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="策略不存在")

    rule = SignalRule(
        strategy_id=strategy_id,
        user_id=user_id,
        fund_code=req.fund_code,
        rule_name=req.rule_name,
        rule_type=req.rule_type,
        rule_params=req.rule_params,
        buy_condition=req.buy_condition,
        sell_condition=req.sell_condition,
        push_channels=req.push_channels,
        cooldown_minutes=req.cooldown_minutes,
        is_active=int(req.is_active),
    )
    db.add(rule)
    await db.flush()

    return {"code": 0, "msg": "ok", "data": {"id": rule.id, "rule_name": rule.rule_name}}
