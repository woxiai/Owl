"""持仓服务 — CRUD、分析、导入导出"""

from datetime import date, datetime
from typing import Dict, Any, List, Optional
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func, and_

from models.portfolio import UserPortfolio, ShareChange
from models.fund import FundInfo, NavHistory


class PortfolioService:
    """持仓服务"""

    async def create_portfolio(
        self,
        db: AsyncSession,
        user_id: int,
        fund_code: str,
        shares: float,
        cost_price: float,
        buy_date: str,
        dividend_method: str = "reinvest",
        target_profit_rate: Optional[float] = None,
        stop_loss_rate: Optional[float] = None,
        data_source: str = "manual",
        source_detail: Optional[str] = None,
    ) -> UserPortfolio:
        """创建持仓记录"""
        # 获取基金名称
        fund_result = await db.execute(
            select(FundInfo.fund_name).where(FundInfo.fund_code == fund_code)
        )
        fund_name = fund_result.scalar_one_or_none() or fund_code

        total_cost = shares * cost_price
        portfolio = UserPortfolio(
            user_id=user_id,
            fund_code=fund_code,
            fund_name=fund_name,
            shares=Decimal(str(shares)),
            cost_price=Decimal(str(cost_price)),
            total_cost=Decimal(str(total_cost)),
            buy_date=date.fromisoformat(buy_date),
            dividend_method=dividend_method,
            target_profit_rate=Decimal(str(target_profit_rate)) if target_profit_rate else None,
            stop_loss_rate=Decimal(str(stop_loss_rate)) if stop_loss_rate else None,
            status="holding",
            data_source=data_source,
            source_detail=source_detail,
        )
        db.add(portfolio)
        await db.flush()

        # 添加份额变动记录
        change = ShareChange(
            portfolio_id=portfolio.id,
            user_id=user_id,
            fund_code=fund_code,
            change_date=date.fromisoformat(buy_date),
            change_type="buy",
            shares_change=Decimal(str(shares)),
            shares_after=Decimal(str(shares)),
            nav=Decimal(str(cost_price)),
            amount=Decimal(str(total_cost)),
            fee_purchase=Decimal("0"),
            fee_redeem=Decimal("0"),
            fee_total=Decimal("0"),
            confirm_date=date.fromisoformat(buy_date),
            remark="手动录入",
        )
        db.add(change)
        await db.flush()

        # 更新市值缓存
        await self._update_market_value(db, portfolio)

        return portfolio

    async def update_portfolio(
        self,
        db: AsyncSession,
        portfolio_id: int,
        user_id: int,
        **kwargs,
    ) -> Optional[UserPortfolio]:
        """更新持仓"""
        result = await db.execute(
            select(UserPortfolio).where(
                UserPortfolio.id == portfolio_id,
                UserPortfolio.user_id == user_id,
                UserPortfolio.is_deleted == 0,
            )
        )
        portfolio = result.scalar_one_or_none()
        if not portfolio:
            return None

        allowed_fields = {'shares', 'cost_price', 'total_cost', 'buy_date',
                          'dividend_method', 'target_profit_rate', 'stop_loss_rate',
                          'status', 'remark', 'group_name'}
        for key, value in kwargs.items():
            if key in allowed_fields and value is not None and hasattr(portfolio, key):
                setattr(portfolio, key, Decimal(str(value)) if isinstance(value, float) else value)

        await db.flush()
        await self._update_market_value(db, portfolio)
        return portfolio

    async def delete_portfolio(
        self,
        db: AsyncSession,
        portfolio_id: int,
        user_id: int,
    ) -> bool:
        """软删除持仓"""
        result = await db.execute(
            select(UserPortfolio).where(
                UserPortfolio.id == portfolio_id,
                UserPortfolio.user_id == user_id,
                UserPortfolio.is_deleted == 0,
            )
        )
        portfolio = result.scalar_one_or_none()
        if not portfolio:
            return False

        portfolio.is_deleted = 1
        await db.flush()
        return True

    async def get_portfolio_list(
        self,
        db: AsyncSession,
        user_id: int,
        status: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Dict[str, Any]:
        """获取持仓列表"""
        query = select(UserPortfolio).where(
            UserPortfolio.user_id == user_id,
            UserPortfolio.is_deleted == 0,
        )
        if status:
            query = query.where(UserPortfolio.status == status)

        # 计算总数
        count_query = select(func.count()).select_from(query.subquery())
        total = (await db.execute(count_query)).scalar() or 0

        # 分页
        offset = (page - 1) * page_size
        query = query.order_by(UserPortfolio.created_at.desc()).offset(offset).limit(page_size)
        result = await db.execute(query)
        portfolios = result.scalars().all()

        # 更新市值缓存
        for p in portfolios:
            await self._update_market_value(db, p)

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "items": [p.to_dict() for p in portfolios],
        }

    async def get_portfolio_analysis(
        self,
        db: AsyncSession,
        user_id: int,
    ) -> Dict[str, Any]:
        """持仓分析"""
        result = await db.execute(
            select(UserPortfolio).where(
                UserPortfolio.user_id == user_id,
                UserPortfolio.status == "holding",
                UserPortfolio.is_deleted == 0,
            )
        )
        portfolios = result.scalars().all()

        total_market_value = 0
        total_cost = 0
        today_pnl = 0
        by_type = {}

        for p in portfolios:
            await self._update_market_value(db, p)
            mv = float(p.market_value or 0)
            cost = float(p.total_cost or 0)
            total_market_value += mv
            total_cost += cost

            # 计算今日盈亏：(最新净值 - 昨日净值) * 份额
            prev_nav_result = await db.execute(
                select(NavHistory.nav).where(
                    NavHistory.fund_code == p.fund_code,
                    NavHistory.is_deleted == 0,
                ).order_by(NavHistory.nav_date.desc()).limit(1).offset(1)
            )
            prev_nav = prev_nav_result.scalar_one_or_none()
            nav_last_val = float(p.nav_last or 0)
            prev_nav_val = float(prev_nav) if prev_nav else nav_last_val
            today_pnl += (nav_last_val - prev_nav_val) * float(p.shares)

            # 获取基金类型
            fund_result = await db.execute(
                select(FundInfo.fund_type).where(FundInfo.fund_code == p.fund_code)
            )
            fund_type = fund_result.scalar_one_or_none() or "other"

            if fund_type not in by_type:
                by_type[fund_type] = {"market_value": 0, "cost": 0, "count": 0}
            by_type[fund_type]["market_value"] += mv
            by_type[fund_type]["cost"] += cost
            by_type[fund_type]["count"] += 1

        total_pnl = total_market_value - total_cost
        total_pnl_rate = total_pnl / total_cost if total_cost > 0 else 0

        by_type_list = [
            {"type": k, **v, "pnl": v["market_value"] - v["cost"],
             "pnl_rate": (v["market_value"] - v["cost"]) / v["cost"] if v["cost"] > 0 else 0}
            for k, v in by_type.items()
        ]

        return {
            "total_market_value": round(total_market_value, 2),
            "total_cost": round(total_cost, 2),
            "total_pnl": round(total_pnl, 2),
            "total_pnl_rate": round(total_pnl_rate, 6),
            "today_pnl": round(today_pnl, 2),
            "by_type": by_type_list,
            "by_fund": [p.to_dict() for p in portfolios],
        }

    async def get_share_changes(
        self,
        db: AsyncSession,
        portfolio_id: int,
        page: int = 1,
        page_size: int = 20,
    ) -> Dict[str, Any]:
        """获取份额变动记录"""
        query = select(ShareChange).where(
            ShareChange.portfolio_id == portfolio_id,
            ShareChange.is_deleted == 0,
        ).order_by(ShareChange.change_date.desc())

        count_query = select(func.count()).select_from(query.subquery())
        total = (await db.execute(count_query)).scalar() or 0

        offset = (page - 1) * page_size
        result = await db.execute(query.offset(offset).limit(page_size))
        changes = result.scalars().all()

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "items": [c.to_dict() for c in changes],
        }

    async def import_from_csv(
        self,
        db: AsyncSession,
        user_id: int,
        csv_content: str,
    ) -> Dict[str, Any]:
        """从 CSV 内容导入持仓数据"""
        import csv
        from io import StringIO

        reader = csv.DictReader(StringIO(csv_content))
        success, fail = 0, 0
        errors = []

        for row_num, row in enumerate(reader, start=2):
            try:
                fund_code = row.get("fund_code", "").strip()
                shares = float(row.get("shares", 0))
                cost_price = float(row.get("cost_price", 0))
                buy_date = row.get("buy_date", "").strip()

                if not fund_code or shares <= 0 or cost_price <= 0 or not buy_date:
                    errors.append(f"第{row_num}行: 数据不完整")
                    fail += 1
                    continue

                await self.create_portfolio(
                    db, user_id, fund_code, shares, cost_price, buy_date,
                    data_source="csv",
                )
                success += 1
            except Exception as e:
                errors.append(f"第{row_num}行: {str(e)}")
                fail += 1

        return {"success": success, "fail": fail, "errors": errors}

    async def _update_market_value(
        self,
        db: AsyncSession,
        portfolio: UserPortfolio,
    ) -> None:
        """更新持仓市值缓存"""
        # 获取最新净值
        nav_result = await db.execute(
            select(NavHistory.nav).where(
                NavHistory.fund_code == portfolio.fund_code,
                NavHistory.is_deleted == 0,
            ).order_by(NavHistory.nav_date.desc()).limit(1)
        )
        nav_last = nav_result.scalar_one_or_none()

        if nav_last is not None:
            nav_val = float(nav_last)
            shares = float(portfolio.shares)
            market_value = shares * nav_val
            total_cost = float(portfolio.total_cost)
            floating_pnl = market_value - total_cost
            floating_pnl_rate = floating_pnl / total_cost if total_cost > 0 else 0

            portfolio.nav_last = Decimal(str(round(nav_val, 4)))
            portfolio.market_value = Decimal(str(round(market_value, 2)))
            portfolio.floating_pnl = Decimal(str(round(floating_pnl, 2)))
            portfolio.floating_pnl_rate = Decimal(str(round(floating_pnl_rate, 6)))


# 全局实例
portfolio_service = PortfolioService()
