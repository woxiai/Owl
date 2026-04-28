"""天天基金数据源适配器"""

import httpx
import json
import re
from typing import List, Optional
from datetime import date

from services.collector.sources.base import BaseSource, FundNavData, FundInfoData


FUND_TYPE_MAP = {
    "股票型": "stock", "混合型": "mixed", "债券型": "bond", "指数型": "index",
    "QDII": "qdii", "FOF": "fof", "货币型": "money", "商品型": "commodity",
    "REITs": "reit",
}


class TianTianSource(BaseSource):
    """天天基金数据源"""

    source_name = "tiantian"

    def __init__(self):
        self.base_url = "https://fund.eastmoney.com"
        self.gz_url = "https://fundgz.1234567.com.cn"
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
        """获取基金历史净值 — 使用天天基金净值接口"""
        results = []
        page = 1

        async with httpx.AsyncClient(timeout=self.timeout, headers=self.headers) as client:
            while True:
                url = f"{self.base_url}/f10/F10DataApi.aspx"
                params = {
                    "type": "lsjz",
                    "code": fund_code,
                    "page": page,
                    "per": 100,
                }
                if start_date:
                    params["sdate"] = start_date
                if end_date:
                    params["edate"] = end_date

                try:
                    resp = await client.get(url, params=params)
                    resp.raise_for_status()
                    text = resp.text
                except Exception:
                    break

                # 解析 HTML 表格
                rows = re.findall(r"<tr>(.*?)</tr>", text, re.DOTALL)
                if not rows:
                    break

                for row in rows:
                    cells = re.findall(r"<td.*?>(.*?)</td>", row, re.DOTALL)
                    if len(cells) < 3:
                        continue

                    nav_date_str = cells[0].strip()
                    nav_str = cells[1].strip()
                    acc_nav_str = cells[2].strip()
                    daily_return_str = cells[3].strip() if len(cells) > 3 else ""

                    try:
                        nav_val = float(nav_str)
                        acc_nav_val = float(acc_nav_str) if acc_nav_str else nav_val
                        daily_return_val = float(daily_return_str.replace("%", "")) / 100 if daily_return_str and daily_return_str != "--" else None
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

                # 检查是否还有下一页
                total_match = re.search(r"records:(\d+)", text)
                if total_match:
                    total = int(total_match.group(1))
                    if page * 100 >= total:
                        break
                else:
                    break
                page += 1

        return results

    async def fetch_fund_info(self, fund_code: str) -> Optional[FundInfoData]:
        """获取基金基础信息"""
        async with httpx.AsyncClient(timeout=self.timeout, headers=self.headers) as client:
            try:
                url = f"{self.gz_url}/js/{fund_code}.js"
                resp = await client.get(url)
                resp.raise_for_status()
                text = resp.text
            except Exception:
                return None

        # 解析 jsonpgz 格式
        match = re.search(r"jsonpgz\((.*)\)", text)
        if not match:
            return None

        try:
            data = json.loads(match.group(1))
        except json.JSONDecodeError:
            return None

        fund_name = data.get("name", "")
        fund_type_str = data.get("fundtype", "")
        fund_type = FUND_TYPE_MAP.get(fund_type_str, "other")

        return FundInfoData(
            fund_code=fund_code,
            fund_name=fund_name,
            fund_type=fund_type,
            source=self.source_name,
        )

    async def search_funds(self, keyword: str) -> List[FundInfoData]:
        """搜索基金"""
        results = []
        async with httpx.AsyncClient(timeout=self.timeout, headers=self.headers) as client:
            try:
                url = f"{self.base_url}/FundSearch/api/FundSearchAPI.ashx"
                params = {"m": "1", "key": keyword}
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                data = resp.json()
            except Exception:
                return results

        items = data.get("Datas", [])
        for item in items[:20]:
            code = item.get("CODE", "")
            name = item.get("NAME", "")
            results.append(FundInfoData(
                fund_code=code,
                fund_name=name,
                source=self.source_name,
            ))

        return results
