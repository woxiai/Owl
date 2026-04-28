"""K线与指标接口"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from utils.database import get_db
from utils.security import get_current_user
from models.fund import NavHistory, FundInfo
from models.user import User
from schemas.kline import KlinePeriod, IndicatorQuery
from services.indicator.engine import indicator_engine

router = APIRouter(prefix="/api/funds", tags=["K线与指标"])


@router.get("/{code}/kline")
async def get_kline(
    code: str,
    period: KlinePeriod = KlinePeriod.daily,
    start_date: str = Query(None),
    end_date: str = Query(None),
    custom_period_days: int = Query(None, ge=2, le=365),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """获取K线数据"""
    # 验证基金存在
    fund_result = await db.execute(
        select(FundInfo).where(FundInfo.fund_code == code, FundInfo.is_deleted == 0)
    )
    if not fund_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="基金不存在")

    # 获取净值数据
    query = select(NavHistory).where(
        NavHistory.fund_code == code,
        NavHistory.is_deleted == 0,
    )
    if start_date:
        query = query.where(NavHistory.nav_date >= start_date)
    if end_date:
        query = query.where(NavHistory.nav_date <= end_date)

    query = query.order_by(NavHistory.nav_date)
    result = await db.execute(query)
    nav_list = result.scalars().all()

    if not nav_list:
        return {"code": 0, "msg": "ok", "data": {"fund_code": code, "period": period.value, "bars": []}}

    # 转换为字典列表
    nav_data = [n.to_dict() for n in nav_list]

    # 构建K线
    bars = indicator_engine.compute_kline_data(
        nav_data,
        period=period.value,
        custom_period_days=custom_period_days,
    )

    return {
        "code": 0,
        "msg": "ok",
        "data": {
            "fund_code": code,
            "period": period.value,
            "bars": bars,
        },
    }


@router.get("/{code}/indicators")
async def get_indicators(
    code: str,
    indicators: str = Query("ma,macd"),
    params: str = Query(None),
    start_date: str = Query(None),
    end_date: str = Query(None),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """获取技术指标数据"""
    import json

    # 获取净值数据
    query = select(NavHistory).where(
        NavHistory.fund_code == code,
        NavHistory.is_deleted == 0,
    )
    if start_date:
        query = query.where(NavHistory.nav_date >= start_date)
    if end_date:
        query = query.where(NavHistory.nav_date <= end_date)

    query = query.order_by(NavHistory.nav_date)
    result = await db.execute(query)
    nav_list = result.scalars().all()

    if not nav_list:
        return {"code": 0, "msg": "ok", "data": {"fund_code": code, "indicators": [], "data": []}}

    # 转换为 DataFrame
    import pandas as pd
    import numpy as np

    nav_data = pd.DataFrame([n.to_dict() for n in nav_list])
    nav_data["nav_date"] = pd.to_datetime(nav_data["nav_date"])
    nav_data = nav_data.sort_values("nav_date").reset_index(drop=True)
    nav_data["date"] = nav_data["nav_date"].dt.strftime("%Y-%m-%d")
    nav_data["close"] = nav_data["nav"].astype(float)

    # 计算指标
    indicator_list = [i.strip() for i in indicators.split(",")]
    user_params = {}
    if params:
        try:
            user_params = json.loads(params)
        except json.JSONDecodeError:
            pass

    df = indicator_engine.compute_all(nav_data, indicator_list, user_params)

    # 构建响应
    indicator_names = []
    for col in df.columns:
        if col.startswith(("ma", "ema", "dif", "dea", "macd_hist", "k", "d", "j",
                           "rsi", "boll", "atr")):
            indicator_names.append(col)

    data_points = []
    for _, row in df.iterrows():
        values = {}
        for name in indicator_names:
            val = row.get(name)
            values[name] = round(float(val), 4) if pd.notna(val) else None

        data_points.append({
            "date": row["date"],
            "values": values,
        })

    return {
        "code": 0,
        "msg": "ok",
        "data": {
            "fund_code": code,
            "indicators": indicator_names,
            "data": data_points,
        },
    }


@router.get("/{code}/compare")
async def compare_funds(
    code: str,
    codes: str = Query(..., description="逗号分隔的基金代码"),
    start_date: str = Query(None),
    end_date: str = Query(None),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """多基金对比数据（归一化）"""
    all_codes = [code] + [c.strip() for c in codes.split(",") if c.strip() != code]
    all_codes = list(dict.fromkeys(all_codes))[:5]  # 最多5只

    funds_info = []
    funds_data = {}

    for fc in all_codes:
        # 基金信息
        fund_result = await db.execute(
            select(FundInfo).where(FundInfo.fund_code == fc, FundInfo.is_deleted == 0)
        )
        fund = fund_result.scalar_one_or_none()
        if not fund:
            continue
        funds_info.append({"fund_code": fc, "fund_name": fund.fund_name})

        # 净值数据
        query = select(NavHistory).where(
            NavHistory.fund_code == fc,
            NavHistory.is_deleted == 0,
        )
        if start_date:
            query = query.where(NavHistory.nav_date >= start_date)
        if end_date:
            query = query.where(NavHistory.nav_date <= end_date)
        query = query.order_by(NavHistory.nav_date)

        result = await db.execute(query)
        nav_list = result.scalars().all()

        # 归一化：以第一条为基准 1.0
        if nav_list:
            base_nav = float(nav_list[0].nav)
            funds_data[fc] = [
                {
                    "date": n.nav_date.isoformat(),
                    "nav": round(float(n.nav) / base_nav, 4) if base_nav > 0 else 0,
                }
                for n in nav_list
            ]

    # 合并日期
    all_dates = set()
    for fc, data in funds_data.items():
        for item in data:
            all_dates.add(item["date"])
    all_dates = sorted(all_dates)

    # 构建对比数据
    nav_by_date = {fc: {item["date"]: item["nav"] for item in data} for fc, data in funds_data.items()}
    compare_data = []
    for d in all_dates:
        funds_nav = {}
        for fc in all_codes:
            funds_nav[fc] = nav_by_date.get(fc, {}).get(d)
        compare_data.append({"date": d, "funds": funds_nav})

    return {
        "code": 0,
        "msg": "ok",
        "data": {
            "funds": funds_info,
            "data": compare_data,
        },
    }
