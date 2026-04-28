"""东方财富数据源适配器 — 通过 HTTP API 采集基金净值与基础信息"""

import httpx
import re
from typing import List, Dict, Optional
from datetime import date, datetime

from services.collector.sources.base import BaseSource, FundNavData, FundInfoData


# 基金类型映射
FUND_TYPE_MAP = {
    "股票型": "stock", "混合型": "mixed", "债券型": "bond", "指数型": "index",
    "QDII": "qdii", "FOF": "fof", "货币型": "money", "商品型": "commodity",
    "REITs": "reit", "联接基金": "index",
}


class EastMoneySource(BaseSource):
    """东方财富数据源"""

    source_name = "eastmoney"

    def __init__(self):
        self.base_url = "https://fund.eastmoney.com"
        self.api_url = "https://api.fund.eastmoney.com"
        self.js_api = "https://fundgz.1234567.com.cn"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://fund.eastmoney.com/",
        }
        self.timeout = 30

    async def fetch_nav(
        self,
        fund_code: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> List[FundNavData]:
        """获取基金历史净值数据"""
        results = []
        page = 1
        page_size = 100

        async with httpx.AsyncClient(timeout=self.timeout, headers=self.headers) as client:
            while True:
                url = f"{self.api_url}/f10/lsjz"
                params = {
                    "fundCode": fund_code,
                    "pageIndex": page,
                    "pageSize": page_size,
                }
                if start_date:
                    params["startDate"] = start_date.replace("-", "")
                if end_date:
                    params["endDate"] = end_date.replace("-", "")

                try:
                    resp = await client.get(url, params=params)
                    resp.raise_for_status()
                    data = resp.json()
                except Exception as e:
                    break

                lst = data.get("Data", {}).get("LSJZList", [])
                if not lst:
                    break

                for item in lst:
                    nav = item.get("DWJZ", "")
                    acc_nav = item.get("LJJZ", "")
                    nav_date_str = item.get("FSRQ", "")
                    daily_return_str = item.get("JZZZL", "")

                    if not nav or not nav_date_str:
                        continue

                    try:
                        nav_val = float(nav)
                        acc_nav_val = float(acc_nav) if acc_nav else nav_val
                        daily_return_val = float(daily_return_str) / 100 if daily_return_str else None
                    except (ValueError, TypeError):
                        continue

                    results.append(FundNavData(
                        fund_code=fund_code,
                        nav_date=nav_date_str,
                        nav=nav_val,
                        acc_nav=acc_nav_val,
                        daily_return=daily_return_val,
                        source=self.source_name,
                    ))

                total_count = data.get("TotalCount", 0)
                if page * page_size >= total_count:
                    break
                page += 1

        return results

    async def fetch_fund_info(self, fund_code: str) -> Optional[FundInfoData]:
        """获取基金基础信息"""
        async with httpx.AsyncClient(timeout=self.timeout, headers=self.headers) as client:
            try:
                url = f"{self.base_url}/fundguzhi/{fund_code}.html"
                resp = await client.get(url)
                resp.raise_for_status()
                text = resp.text
            except Exception:
                return None

        fund_name = self._extract_between(text, '<span class="funCur-FundName">', "</span>")
        fund_type_str = self._extract_between(text, '<span class="funCur-FundType">', "</span>")
        fund_type = FUND_TYPE_MAP.get(fund_type_str, "other") if fund_type_str else "other"

        return FundInfoData(
            fund_code=fund_code,
            fund_name=fund_name or fund_code,
            fund_type=fund_type,
            source=self.source_name,
        )

    async def search_funds(self, keyword: str) -> List[FundInfoData]:
        """搜索基金 — 使用东方财富搜索接口"""
        results = []
        async with httpx.AsyncClient(timeout=self.timeout, headers=self.headers) as client:
            try:
                url = f"{self.base_url}/FundSearch/api/FundSearchAPI.ashx"
                params = {
                    "m": "1",
                    "key": keyword,
                }
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                data = resp.json()
            except Exception:
                return results

        items = data.get("Datas", [])
        for item in items[:20]:
            code = item.get("CODE", "")
            name = item.get("NAME", "")
            type_str = item.get("FundBaseInfo", "").get("FTYPE", "") if isinstance(item.get("FundBaseInfo"), dict) else ""
            fund_type = FUND_TYPE_MAP.get(type_str, "other")

            pinyin = ""
            for ch in name:
                if "\u4e00" <= ch <= "\u9fff":
                    import pypinyin
                    pinyin += pypinyin.lazy_pinyin(ch)[0][0]

            results.append(FundInfoData(
                fund_code=code,
                fund_name=name,
                fund_type=fund_type,
                pinyin_abbr=pinyin.upper(),
                source=self.source_name,
            ))

        return results

    def _extract_between(self, text: str, start: str, end: str) -> Optional[str]:
        """从 HTML 文本中提取两个标记之间的内容"""
        pattern = re.escape(start) + r"(.*?)" + re.escape(end)
        match = re.search(pattern, text, re.DOTALL)
        return match.group(1).strip() if match else None
