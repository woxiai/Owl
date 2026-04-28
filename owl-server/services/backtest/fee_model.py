"""费用模型 — 申购费、赎回费（阶梯）、管理费、托管费"""

from typing import List, Dict, Optional
from decimal import Decimal


class FeeModel:
    """基金交易费用模型"""

    # 默认赎回费率阶梯
    DEFAULT_REDEEM_FEE_TIERS = [
        {"holding_days": 0, "fee_rate": 0.015, "label": "持有<7天"},
        {"holding_days": 7, "fee_rate": 0.005, "label": "7天≤持有<30天"},
        {"holding_days": 30, "fee_rate": 0.0075, "label": "30天≤持有<365天"},
        {"holding_days": 365, "fee_rate": 0.005, "label": "365天≤持有<730天"},
        {"holding_days": 730, "fee_rate": 0.0, "label": "持有≥730天"},
    ]

    def __init__(
        self,
        purchase_rate: float = 0.0015,
        purchase_discount: float = 0.1,
        redeem_tiers: Optional[List[Dict]] = None,
        manage_rate: float = 0.0,
        custody_rate: float = 0.0,
    ):
        """
        参数:
            purchase_rate: 申购费率（原价）
            purchase_discount: 申购费折扣（0.1=一折）
            redeem_tiers: 赎回费率阶梯
            manage_rate: 管理费率（年化，每日计提）
            custody_rate: 托管费率（年化，每日计提）
        """
        self.purchase_rate = purchase_rate
        self.purchase_discount = purchase_discount
        self.effective_purchase_rate = purchase_rate * purchase_discount
        self.redeem_tiers = redeem_tiers or self.DEFAULT_REDEEM_FEE_TIERS
        self.manage_rate = manage_rate
        self.custody_rate = custody_rate

    def calc_purchase_fee(self, amount: float) -> float:
        """计算申购手续费"""
        if self.effective_purchase_rate <= 0:
            return 0.0
        # 申购费 = 申购金额 × 申购费率 / (1 + 申购费率)
        fee = amount * self.effective_purchase_rate / (1 + self.effective_purchase_rate)
        return round(fee, 2)

    def calc_purchase_amount(self, invest_amount: float) -> tuple:
        """
        计算实际申购金额和手续费
        返回: (实际买入金额, 申购手续费)
        """
        fee = self.calc_purchase_fee(invest_amount)
        actual_amount = invest_amount - fee
        return round(actual_amount, 2), round(fee, 2)

    def calc_redeem_fee(self, amount: float, holding_days: int) -> float:
        """
        计算赎回手续费（按持有天数阶梯）
        参数:
            amount: 赎回金额
            holding_days: 持有天数
        """
        rate = self._get_redeem_rate(holding_days)
        fee = amount * rate
        return round(fee, 2)

    def _get_redeem_rate(self, holding_days: int) -> float:
        """根据持有天数获取赎回费率"""
        applicable_rate = 0.0
        for tier in sorted(self.redeem_tiers, key=lambda x: x["holding_days"]):
            if holding_days >= tier["holding_days"]:
                applicable_rate = tier["fee_rate"]
            else:
                break
        return applicable_rate

    def calc_daily_management_fee(self, nav: float, shares: float) -> float:
        """计算每日管理费+托管费（从净值中扣除，按年化费率日计提）"""
        daily_rate = (self.manage_rate + self.custody_rate) / 365
        fee = nav * shares * daily_rate
        return round(fee, 4)

    @classmethod
    def from_fund_info(cls, fund_info_dict: Dict) -> "FeeModel":
        """从基金信息字典构建费用模型"""
        return cls(
            purchase_rate=float(fund_info_dict.get("fee_rate_purchase", 0.0015)),
            purchase_discount=0.1,
            redeem_tiers=fund_info_dict.get("fee_rate_redeem"),
            manage_rate=float(fund_info_dict.get("fee_rate_manage", 0)),
            custody_rate=float(fund_info_dict.get("fee_rate_custody", 0)),
        )
