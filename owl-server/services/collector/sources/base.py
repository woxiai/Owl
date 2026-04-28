"""数据源适配器基类 — 定义统一接口"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from datetime import date


class FundNavData:
    """单条净值数据"""
    def __init__(
        self,
        fund_code: str,
        nav_date: str,
        nav: float,
        acc_nav: float,
        daily_return: Optional[float] = None,
        source: str = "",
    ):
        self.fund_code = fund_code
        self.nav_date = nav_date
        self.nav = nav
        self.acc_nav = acc_nav
        self.daily_return = daily_return
        self.source = source

    def to_dict(self):
        return {
            "fund_code": self.fund_code,
            "nav_date": self.nav_date,
            "nav": self.nav,
            "acc_nav": self.acc_nav,
            "daily_return": self.daily_return,
            "source": self.source,
        }


class FundInfoData:
    """基金基础信息数据"""
    def __init__(
        self,
        fund_code: str,
        fund_name: str,
        fund_type: str = "other",
        pinyin_abbr: str = "",
        manager: str = "",
        company: str = "",
        establish_date: Optional[str] = None,
        size: Optional[float] = None,
        **kwargs,
    ):
        self.fund_code = fund_code
        self.fund_name = fund_name
        self.fund_type = fund_type
        self.pinyin_abbr = pinyin_abbr
        self.manager = manager
        self.company = company
        self.establish_date = establish_date
        self.size = size
        for k, v in kwargs.items():
            setattr(self, k, v)


class BaseSource(ABC):
    """数据源适配器基类"""

    source_name: str = "base"

    @abstractmethod
    async def fetch_nav(
        self,
        fund_code: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> List[FundNavData]:
        """获取单只基金净值数据"""
        ...

    @abstractmethod
    async def fetch_fund_info(self, fund_code: str) -> Optional[FundInfoData]:
        """获取基金基础信息"""
        ...

    @abstractmethod
    async def search_funds(self, keyword: str) -> List[FundInfoData]:
        """搜索基金"""
        ...

    async def health_check(self) -> bool:
        """数据源健康检查"""
        try:
            results = await self.search_funds("000001")
            return len(results) >= 0
        except Exception:
            return False
