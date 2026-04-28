"""数据校验器 — 采集后净值数据的合理性校验"""

from typing import List, Tuple
from services.collector.sources.base import FundNavData


class NavValidator:
    """净值数据校验器"""

    # 涨跌幅阈值（特殊基金如杠杆、QDII可能更大）
    DAILY_RETURN_MIN = -0.15  # -15%
    DAILY_RETURN_MAX = 0.15   # 15%
    NAV_MIN = 0.0

    def __init__(
        self,
        daily_return_min: float = -0.15,
        daily_return_max: float = 0.15,
        nav_min: float = 0.0,
    ):
        self.daily_return_min = daily_return_min
        self.daily_return_max = daily_return_max
        self.nav_min = nav_min

    def validate(self, data: FundNavData) -> Tuple[bool, str]:
        """校验单条净值数据，返回 (是否通过, 原因)"""
        # 1. 净值非负
        if data.nav < self.nav_min:
            return False, f"净值不能为负: {data.nav}"

        if data.acc_nav < self.nav_min:
            return False, f"累计净值不能为负: {data.acc_nav}"

        # 2. 累计净值 >= 单位净值
        if data.acc_nav < data.nav:
            return False, f"累计净值({data.acc_nav})小于单位净值({data.nav})"

        # 3. 涨跌幅在合理区间
        if data.daily_return is not None:
            if data.daily_return < self.daily_return_min:
                return False, f"日涨跌幅异常偏低: {data.daily_return:.4%}"
            if data.daily_return > self.daily_return_max:
                return False, f"日涨跌幅异常偏高: {data.daily_return:.4%}"

        # 4. 日期格式
        try:
            parts = data.nav_date.split("-")
            if len(parts) != 3:
                return False, f"日期格式错误: {data.nav_date}"
            year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
            if not (2000 <= year <= 2100 and 1 <= month <= 12 and 1 <= day <= 31):
                return False, f"日期不合法: {data.nav_date}"
        except (ValueError, IndexError):
            return False, f"日期解析失败: {data.nav_date}"

        return True, ""

    def validate_batch(self, data_list: List[FundNavData]) -> List[Tuple[FundNavData, bool, str]]:
        """批量校验，返回 [(数据, 是否通过, 原因), ...]"""
        results = []
        for data in data_list:
            is_valid, reason = self.validate(data)
            results.append((data, is_valid, reason))
        return results
