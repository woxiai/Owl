"""基金与净值接口"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from utils.database import get_db
from utils.security import get_current_user, get_current_user_id
from models.user import User
from models.fund import FundInfo, NavHistory
from models.portfolio import UserWatch
from schemas.fund import FundListQuery, NavHistoryQuery, WatchAddRequest
from services.collector.scheduler import collector_scheduler

router = APIRouter(prefix="/api", tags=["基金与净值"])


@router.get("/funds")
async def list_funds(
    keyword: str = Query(None),
    fund_type: str = Query(None),
    status: str = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """获取基金列表（支持搜索/分类筛选）"""
    query = select(FundInfo).where(FundInfo.is_deleted == 0)

    if keyword:
        query = query.where(
            (FundInfo.fund_code.contains(keyword)) |
            (FundInfo.fund_name.contains(keyword)) |
            (FundInfo.pinyin_abbr.contains(keyword.upper()))
        )
    if fund_type:
        query = query.where(FundInfo.fund_type == fund_type)
    if status:
        query = query.where(FundInfo.status == status)

    # 总数
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    # 分页
    offset = (page - 1) * page_size
    result = await db.execute(query.order_by(FundInfo.fund_code).offset(offset).limit(page_size))
    funds = result.scalars().all()

    return {
        "code": 0,
        "msg": "ok",
        "data": [f.to_dict() for f in funds],
        "total": total,
    }


@router.get("/funds/{code}")
async def get_fund_detail(code: str, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    """获取基金详情"""
    result = await db.execute(
        select(FundInfo).where(FundInfo.fund_code == code, FundInfo.is_deleted == 0)
    )
    fund = result.scalar_one_or_none()
    if not fund:
        raise HTTPException(status_code=404, detail="基金不存在")
    return {"code": 0, "msg": "ok", "data": fund.to_dict()}


@router.get("/funds/{code}/nav")
async def get_fund_nav(
    code: str,
    start_date: str = Query(None),
    end_date: str = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """获取净值历史"""
    query = select(NavHistory).where(
        NavHistory.fund_code == code,
        NavHistory.is_deleted == 0,
    )
    if start_date:
        query = query.where(NavHistory.nav_date >= start_date)
    if end_date:
        query = query.where(NavHistory.nav_date <= end_date)

    # 总数
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    # 分页（按日期倒序）
    offset = (page - 1) * page_size
    result = await db.execute(
        query.order_by(NavHistory.nav_date.desc()).offset(offset).limit(page_size)
    )
    navs = result.scalars().all()

    return {
        "code": 0,
        "msg": "ok",
        "data": [n.to_dict() for n in navs],
        "total": total,
    }


@router.post("/funds/{code}/collect")
async def manual_collect(code: str, user: User = Depends(get_current_user)):
    """手动触发采集"""
    result = await collector_scheduler.manual_collect(code)
    return {"code": 0, "msg": "ok", "data": result}


@router.post("/funds/{code}/backfill")
async def backfill_nav(
    code: str,
    start_date: str = Query(...),
    end_date: str = Query(...),
    source: str = Query(None),
    user: User = Depends(get_current_user),
):
    """历史数据补采"""
    result = await collector_scheduler.backfill(code, start_date, end_date, source)
    return {"code": 0, "msg": "ok", "data": result}


@router.get("/watch")
async def list_watch(
    group_name: str = Query(None),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """获取用户关注基金列表"""
    query = select(UserWatch).where(UserWatch.user_id == user_id, UserWatch.is_deleted == 0)
    if group_name:
        query = query.where(UserWatch.group_name == group_name)

    result = await db.execute(query.order_by(UserWatch.sort_order, UserWatch.created_at))
    watches = result.scalars().all()

    items = []
    for w in watches:
        item = w.to_dict()
        # 附加基金信息
        fund_result = await db.execute(
            select(FundInfo).where(FundInfo.fund_code == w.fund_code, FundInfo.is_deleted == 0)
        )
        fund = fund_result.scalar_one_or_none()
        if fund:
            item["fund_name"] = fund.fund_name
            item["nav_last"] = float(fund.nav_last) if fund.nav_last else None
            # 获取日涨跌幅
            nav_result = await db.execute(
                select(NavHistory.daily_return).where(
                    NavHistory.fund_code == w.fund_code,
                    NavHistory.is_deleted == 0,
                ).order_by(NavHistory.nav_date.desc()).limit(1)
            )
            daily_return = nav_result.scalar_one_or_none()
            item["daily_return"] = float(daily_return) if daily_return else None
        items.append(item)

    return {"code": 0, "msg": "ok", "data": items, "total": len(items)}


@router.post("/watch")
async def add_watch(
    req: WatchAddRequest,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """添加关注基金"""
    # 检查基金是否存在
    fund_result = await db.execute(
        select(FundInfo).where(FundInfo.fund_code == req.fund_code, FundInfo.is_deleted == 0)
    )
    if not fund_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="基金不存在")

    # 检查是否已关注
    existing = await db.execute(
        select(UserWatch).where(
            UserWatch.user_id == user_id,
            UserWatch.fund_code == req.fund_code,
            UserWatch.is_deleted == 0,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="已关注该基金")

    watch = UserWatch(
        user_id=user_id,
        fund_code=req.fund_code,
        group_name=req.group_name,
        remark=req.remark,
    )
    db.add(watch)
    await db.flush()

    return {"code": 0, "msg": "ok", "data": watch.to_dict()}


@router.delete("/watch/{watch_id}")
async def remove_watch(
    watch_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """取消关注基金"""
    result = await db.execute(
        select(UserWatch).where(
            UserWatch.id == watch_id,
            UserWatch.user_id == user_id,
            UserWatch.is_deleted == 0,
        )
    )
    watch = result.scalar_one_or_none()
    if not watch:
        raise HTTPException(status_code=404, detail="关注记录不存在")

    watch.is_deleted = 1
    await db.flush()
    return {"code": 0, "msg": "ok", "data": None}
