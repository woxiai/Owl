"""持仓接口"""

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from utils.database import get_db
from utils.security import get_current_user, get_current_user_id
from models.user import User
from schemas.portfolio import PortfolioCreateRequest, PortfolioUpdateRequest
from services.portfolio import portfolio_service

router = APIRouter(prefix="/api/portfolios", tags=["持仓"])


@router.get("")
async def list_portfolios(
    status: str = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """持仓列表"""
    result = await portfolio_service.get_portfolio_list(db, user_id, status, page, page_size)
    return {"code": 0, "msg": "ok", **result}


@router.post("")
async def create_portfolio(
    req: PortfolioCreateRequest,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """新增持仓"""
    portfolio = await portfolio_service.create_portfolio(
        db=db,
        user_id=user_id,
        fund_code=req.fund_code,
        shares=req.shares,
        cost_price=req.cost_price,
        buy_date=req.buy_date,
        dividend_method=req.dividend_method,
        target_profit_rate=req.target_profit_rate,
        stop_loss_rate=req.stop_loss_rate,
        data_source=req.data_source,
    )
    return {"code": 0, "msg": "ok", "data": portfolio.to_dict()}


@router.put("/{portfolio_id}")
async def update_portfolio(
    portfolio_id: int,
    req: PortfolioUpdateRequest,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """更新持仓"""
    update_data = {k: v for k, v in req.model_dump().items() if v is not None}
    portfolio = await portfolio_service.update_portfolio(db, portfolio_id, user_id, **update_data)
    if not portfolio:
        raise HTTPException(status_code=404, detail="持仓不存在")
    return {"code": 0, "msg": "ok", "data": portfolio.to_dict()}


@router.delete("/{portfolio_id}")
async def delete_portfolio(
    portfolio_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """删除持仓"""
    success = await portfolio_service.delete_portfolio(db, portfolio_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="持仓不存在")
    return {"code": 0, "msg": "ok", "data": None}


@router.post("/import")
async def import_portfolios(
    file: UploadFile = File(...),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """批量导入持仓"""
    content = await file.read()
    try:
        csv_content = content.decode("utf-8")
    except UnicodeDecodeError:
        csv_content = content.decode("gbk")

    result = await portfolio_service.import_from_csv(db, user_id, csv_content)
    return {"code": 0, "msg": "ok", "data": result}


@router.get("/analysis")
async def portfolio_analysis(
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """持仓分析"""
    result = await portfolio_service.get_portfolio_analysis(db, user_id)
    return {"code": 0, "msg": "ok", "data": result}


@router.get("/{portfolio_id}/changes")
async def share_changes(
    portfolio_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """份额变动记录"""
    result = await portfolio_service.get_share_changes(db, portfolio_id, page, page_size)
    return {"code": 0, "msg": "ok", **result}
