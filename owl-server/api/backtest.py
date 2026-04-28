"""回测接口"""

from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from utils.database import get_db
from utils.security import get_current_user, get_current_user_id
from models.user import User
from models.strategy import Strategy
from models.fund import FundInfo, NavHistory
from models.strategy import BacktestResult, TradeRecord
from schemas.backtest import BacktestCreateRequest, BacktestListQuery
from services.backtest.engine import backtest_engine

router = APIRouter(prefix="/api/backtests", tags=["回测"])


@router.post("")
async def create_backtest(
    req: BacktestCreateRequest,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """发起回测"""
    # 获取策略
    result = await db.execute(
        select(Strategy).where(
            Strategy.id == req.strategy_id,
            Strategy.user_id == user_id,
            Strategy.is_deleted == 0,
        )
    )
    strategy = result.scalar_one_or_none()
    if not strategy:
        raise HTTPException(status_code=404, detail="策略不存在")

    # 获取基金信息
    fund_result = await db.execute(
        select(FundInfo).where(FundInfo.fund_code == req.fund_code, FundInfo.is_deleted == 0)
    )
    fund_info = fund_result.scalar_one_or_none()
    if not fund_info:
        raise HTTPException(status_code=404, detail="基金不存在")

    # 获取净值数据
    nav_query = select(NavHistory).where(
        NavHistory.fund_code == req.fund_code,
        NavHistory.is_deleted == 0,
        NavHistory.nav_date >= req.start_date,
        NavHistory.nav_date <= req.end_date,
    ).order_by(NavHistory.nav_date)
    nav_result = await db.execute(nav_query)
    nav_list = nav_result.scalars().all()

    if not nav_list:
        raise HTTPException(status_code=400, detail="指定日期范围内无净值数据")

    # 创建回测记录
    backtest_record = BacktestResult(
        strategy_id=req.strategy_id,
        user_id=user_id,
        fund_code=req.fund_code,
        start_date=date.fromisoformat(req.start_date),
        end_date=date.fromisoformat(req.end_date),
        initial_capital=req.initial_capital,
        final_capital=req.initial_capital,
        total_return=0,
        params_snapshot=req.model_dump(),
        status="running",
    )
    db.add(backtest_record)
    await db.flush()

    # 执行回测
    nav_data = [n.to_dict() for n in nav_list]
    fund_info_dict = fund_info.to_dict()

    strategy_params = {
        **(strategy.params or {}),
        "strategy_type": strategy.strategy_type,
    }

    config = req.model_dump()

    try:
        bt_result = await backtest_engine.run(
            nav_data=nav_data,
            strategy_params=strategy_params,
            strategy_script=strategy.script,
            fund_info=fund_info_dict,
            config=config,
        )

        # 更新回测记录
        backtest_record.status = bt_result.get("status", "completed")
        backtest_record.final_capital = bt_result.get("final_capital", req.initial_capital)
        backtest_record.total_return = bt_result.get("total_return", 0)
        backtest_record.annual_return = bt_result.get("annual_return")
        backtest_record.max_drawdown = bt_result.get("max_drawdown")
        backtest_record.max_drawdown_start = date.fromisoformat(bt_result["max_drawdown_start"]) if bt_result.get("max_drawdown_start") else None
        backtest_record.max_drawdown_end = date.fromisoformat(bt_result["max_drawdown_end"]) if bt_result.get("max_drawdown_end") else None
        backtest_record.sharpe_ratio = bt_result.get("sharpe_ratio")
        backtest_record.calmar_ratio = bt_result.get("calmar_ratio")
        backtest_record.volatility = bt_result.get("volatility")
        backtest_record.win_rate = bt_result.get("win_rate")
        backtest_record.profit_loss_ratio = bt_result.get("profit_loss_ratio")
        backtest_record.trade_count = bt_result.get("trade_count", 0)
        backtest_record.buy_count = bt_result.get("buy_count", 0)
        backtest_record.sell_count = bt_result.get("sell_count", 0)
        backtest_record.fee_total = bt_result.get("fee_total", 0)
        backtest_record.benchmark_code = req.benchmark_code
        backtest_record.equity_curve = bt_result.get("equity_curve")
        backtest_record.drawdown_curve = bt_result.get("drawdown_curve")
        backtest_record.monthly_returns = bt_result.get("monthly_returns")
        backtest_record.duration_ms = bt_result.get("duration_ms")
        backtest_record.error_message = bt_result.get("error_message")

        # 写入交易记录
        for trade in bt_result.get("trades", []):
            trade_record = TradeRecord(
                backtest_id=backtest_record.id,
                signal_date=date.fromisoformat(trade["signal_date"]) if trade.get("signal_date") else None,
                trade_date=date.fromisoformat(trade["trade_date"]) if trade.get("trade_date") else None,
                fund_code=req.fund_code,
                direction=trade["direction"],
                nav=trade["nav"],
                shares=trade["shares"],
                amount=trade["amount"],
                fee_purchase=trade.get("fee_purchase", 0),
                fee_redeem=trade.get("fee_redeem", 0),
                fee_total=trade.get("fee_total", 0),
                shares_after=trade.get("shares_after", 0),
                cash_after=trade.get("cash_after", 0),
                status=trade.get("status", "filled"),
                signal_reason=trade.get("signal_reason"),
            )
            db.add(trade_record)

        await db.flush()

    except Exception as e:
        backtest_record.status = "failed"
        backtest_record.error_message = str(e)
        await db.flush()

    return {"code": 0, "msg": "ok", "data": backtest_record.to_dict()}


@router.get("")
async def list_backtests(
    strategy_id: int = Query(None),
    fund_code: str = Query(None),
    status: str = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """回测结果列表"""
    query = select(BacktestResult).where(
        BacktestResult.user_id == user_id,
        BacktestResult.is_deleted == 0,
    )
    if strategy_id:
        query = query.where(BacktestResult.strategy_id == strategy_id)
    if fund_code:
        query = query.where(BacktestResult.fund_code == fund_code)
    if status:
        query = query.where(BacktestResult.status == status)

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    offset = (page - 1) * page_size
    result = await db.execute(query.order_by(BacktestResult.created_at.desc()).offset(offset).limit(page_size))
    backtests = result.scalars().all()

    return {
        "code": 0,
        "msg": "ok",
        "data": [b.to_dict() for b in backtests],
        "total": total,
    }


@router.get("/{backtest_id}")
async def get_backtest(
    backtest_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """获取回测结果"""
    result = await db.execute(
        select(BacktestResult).where(
            BacktestResult.id == backtest_id,
            BacktestResult.user_id == user_id,
            BacktestResult.is_deleted == 0,
        )
    )
    bt = result.scalar_one_or_none()
    if not bt:
        raise HTTPException(status_code=404, detail="回测记录不存在")

    return {"code": 0, "msg": "ok", "data": bt.to_dict()}


@router.get("/{backtest_id}/trades")
async def get_backtest_trades(
    backtest_id: int,
    direction: str = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """获取回测交易记录"""
    # 验证权限
    bt_result = await db.execute(
        select(BacktestResult).where(
            BacktestResult.id == backtest_id,
            BacktestResult.user_id == user_id,
        )
    )
    if not bt_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="回测记录不存在")

    query = select(TradeRecord).where(TradeRecord.backtest_id == backtest_id)
    if direction:
        query = query.where(TradeRecord.direction == direction)

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    offset = (page - 1) * page_size
    result = await db.execute(query.order_by(TradeRecord.trade_date).offset(offset).limit(page_size))
    trades = result.scalars().all()

    return {
        "code": 0,
        "msg": "ok",
        "data": [t.to_dict() for t in trades],
        "total": total,
    }
