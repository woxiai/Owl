"""采集任务调度器 — 基于 APScheduler 实现定时采集"""

import asyncio
import time
from datetime import datetime, date, timedelta
from typing import List, Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, and_

from config.settings import settings
from utils.database import async_session_factory
from models.fund import FundInfo, NavHistory
from models.system import CollectTask
from services.collector.sources.eastmoney import EastMoneySource
from services.collector.sources.tiantian import TianTianSource
from services.collector.validator import NavValidator
from services.collector.sources.base import FundNavData


# 数据源注册表
SOURCE_MAP = {
    "eastmoney": EastMoneySource,
    "tiantian": TianTianSource,
}


class CollectorScheduler:
    """采集调度器"""

    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.sources = {}
        self.validator = NavValidator()
        self._init_sources()

    def _init_sources(self):
        """初始化数据源实例"""
        for name, cls in SOURCE_MAP.items():
            self.sources[name] = cls()

    def start(self):
        """启动调度器"""
        cron_parts = settings.collector.collector_cron.split()
        if len(cron_parts) == 5:
            trigger = CronTrigger(
                minute=cron_parts[0],
                hour=cron_parts[1],
                day=cron_parts[2],
                month=cron_parts[3],
                day_of_week=cron_parts[4],
            )
        else:
            trigger = CronTrigger(hour=15, minute=30, day_of_week="1-5")

        self.scheduler.add_job(
            self.run_daily_collect,
            trigger=trigger,
            id="daily_collect",
            replace_existing=True,
        )
        self.scheduler.start()

    def stop(self):
        """停止调度器"""
        self.scheduler.shutdown(wait=False)

    async def run_daily_collect(self):
        """执行每日定时采集"""
        async with async_session_factory() as db:
            # 检查今天是否交易日
            from utils.calendar import is_trading_day
            today = date.today()
            trading = await is_trading_day(db, today)
            if not trading:
                return

            # 获取所有需要采集的基金
            result = await db.execute(
                select(FundInfo.fund_code).where(
                    FundInfo.is_deleted == 0,
                    FundInfo.status.in_(["normal", "suspend_buy"]),
                )
            )
            fund_codes = [row[0] for row in result.all()]

            # 创建采集任务
            task = CollectTask(
                task_type="daily",
                fund_codes_count=len(fund_codes),
                status="running",
                started_at=datetime.now(),
            )
            db.add(task)
            await db.commit()
            await db.refresh(task)

            task_id = task.id

        # 执行采集
        success, fail, skip = 0, 0, 0
        for fund_code in fund_codes:
            try:
                count = await self.collect_single_fund(fund_code)
                if count > 0:
                    success += 1
                else:
                    skip += 1
            except Exception as e:
                fail += 1

        # 更新任务状态
        async with async_session_factory() as db:
            await db.execute(
                update(CollectTask)
                .where(CollectTask.id == task_id)
                .values(
                    status="completed" if fail == 0 else "partial",
                    success_count=success,
                    fail_count=fail,
                    skip_count=skip,
                    total_count=len(fund_codes),
                    finished_at=datetime.now(),
                    duration_ms=int((datetime.now() - task.started_at).total_seconds() * 1000) if task.started_at else 0,
                )
            )
            await db.commit()

    async def collect_single_fund(
        self,
        fund_code: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        source_name: Optional[str] = None,
    ) -> int:
        """采集单只基金净值，返回新增条数"""
        # 按优先级尝试数据源
        source_priority = source_name or settings.collector.collector_source_priority
        source_names = [s.strip() for s in source_priority.split(",")]

        nav_data_list: List[FundNavData] = []
        for name in source_names:
            source = self.sources.get(name)
            if not source:
                continue
            try:
                nav_data_list = await source.fetch_nav(fund_code, start_date, end_date)
                if nav_data_list:
                    break
            except Exception:
                continue

        if not nav_data_list:
            return 0

        # 数据校验
        validated = self.validator.validate_batch(nav_data_list)
        valid_data = [(d, ok) for d, ok, reason in validated if ok]

        # 写入数据库（增量，去重）
        inserted = 0
        async with async_session_factory() as db:
            for data, _ in valid_data:
                # 检查是否已存在
                result = await db.execute(
                    select(NavHistory.id).where(
                        NavHistory.fund_code == data.fund_code,
                        NavHistory.nav_date == data.nav_date,
                        NavHistory.is_deleted == 0,
                    )
                )
                existing = result.scalar_one_or_none()
                if existing:
                    continue

                nav_record = NavHistory(
                    fund_code=data.fund_code,
                    nav_date=data.nav_date,
                    nav=data.nav,
                    acc_nav=data.acc_nav,
                    daily_return=data.daily_return,
                    nav_type="confirmed",
                    source=data.source,
                    is_verified=1,
                )
                db.add(nav_record)
                inserted += 1

            # 更新基金最新净值缓存
            if nav_data_list:
                # 按日期倒序取最新
                sorted_nav = sorted(nav_data_list, key=lambda x: x.nav_date, reverse=True)
                latest = sorted_nav[0]
                await db.execute(
                    update(FundInfo)
                    .where(FundInfo.fund_code == fund_code)
                    .values(
                        nav_last=latest.nav,
                        nav_date_last=latest.nav_date,
                        nav_updated_at=datetime.now(),
                    )
                )

            await db.commit()

        return inserted

    async def manual_collect(self, fund_code: str, source: Optional[str] = None) -> dict:
        """手动触发采集"""
        start_time = time.time()
        task = CollectTask(
            task_type="manual",
            fund_code=fund_code,
            status="running",
            started_at=datetime.now(),
        )
        async with async_session_factory() as db:
            db.add(task)
            await db.commit()
            await db.refresh(task)
            task_id = task.id

        try:
            count = await self.collect_single_fund(fund_code, source_name=source)
            status = "completed"
            error_msg = None
        except Exception as e:
            count = 0
            status = "failed"
            error_msg = str(e)

        elapsed = int((time.time() - start_time) * 1000)
        async with async_session_factory() as db:
            await db.execute(
                update(CollectTask)
                .where(CollectTask.id == task_id)
                .values(
                    status=status,
                    success_count=count,
                    total_count=1,
                    finished_at=datetime.now(),
                    duration_ms=elapsed,
                    error_message=error_msg,
                )
            )
            await db.commit()

        return {"task_id": task_id, "count": count, "status": status}

    async def backfill(
        self,
        fund_code: str,
        start_date: str,
        end_date: str,
        source: Optional[str] = None,
    ) -> dict:
        """历史数据补采"""
        start_time = time.time()
        task = CollectTask(
            task_type="backfill",
            fund_code=fund_code,
            start_date=start_date,
            end_date=end_date,
            source=source,
            status="running",
            started_at=datetime.now(),
        )
        async with async_session_factory() as db:
            db.add(task)
            await db.commit()
            await db.refresh(task)
            task_id = task.id

        try:
            count = await self.collect_single_fund(fund_code, start_date, end_date, source)
            status = "completed"
            error_msg = None
        except Exception as e:
            count = 0
            status = "failed"
            error_msg = str(e)

        elapsed = int((time.time() - start_time) * 1000)
        async with async_session_factory() as db:
            await db.execute(
                update(CollectTask)
                .where(CollectTask.id == task_id)
                .values(
                    status=status,
                    success_count=count,
                    total_count=1,
                    finished_at=datetime.now(),
                    duration_ms=elapsed,
                    error_message=error_msg,
                )
            )
            await db.commit()

        return {"task_id": task_id, "count": count, "status": status}


# 全局调度器实例
collector_scheduler = CollectorScheduler()
