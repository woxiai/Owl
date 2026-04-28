"""预设指标配置 — 定义各技术指标的默认参数与显示配置"""

from typing import Dict, Any, List


class IndicatorPreset:
    """指标预设配置"""

    # MA 移动平均线
    MA_PERIODS = [5, 10, 20, 60, 120, 250]
    MA_DEFAULT_PERIODS = [5, 20, 60]

    # MACD
    MACD_FAST = 12
    MACD_SLOW = 26
    MACD_SIGNAL = 9

    # KDJ
    KDJ_FASTK = 9
    KDJ_SLOWK = 3
    KDJ_SLOWD = 3

    # RSI
    RSI_PERIODS = [6, 12, 24]
    RSI_DEFAULT = 14

    # BOLL 布林带
    BOLL_PERIOD = 20
    BOLL_NBDEV_UP = 2
    BOLL_NBDEV_DOWN = 2

    # ATR
    ATR_PERIOD = 14

    # 指标分类：主图指标 / 副图指标
    MAIN_INDICATORS = ["ma", "ema", "boll"]
    SUB_INDICATORS = ["macd", "kdj", "rsi", "atr"]

    # 指标元数据
    INDICATOR_META = {
        "ma": {
            "name": "MA 移动平均线",
            "category": "main",
            "params": [
                {"key": "periods", "label": "周期列表", "default": [5, 20, 60], "type": "list[int]"},
            ],
            "outputs": ["ma5", "ma10", "ma20", "ma60", "ma120", "ma250"],
        },
        "ema": {
            "name": "EMA 指数移动平均线",
            "category": "main",
            "params": [
                {"key": "period", "label": "周期", "default": 20, "type": "int"},
            ],
            "outputs": ["ema"],
        },
        "macd": {
            "name": "MACD",
            "category": "sub",
            "params": [
                {"key": "fast_period", "label": "快线周期", "default": 12, "type": "int"},
                {"key": "slow_period", "label": "慢线周期", "default": 26, "type": "int"},
                {"key": "signal_period", "label": "信号线周期", "default": 9, "type": "int"},
            ],
            "outputs": ["dif", "dea", "macd_hist"],
        },
        "kdj": {
            "name": "KDJ 随机指标",
            "category": "sub",
            "params": [
                {"key": "fastk_period", "label": "FastK周期", "default": 9, "type": "int"},
                {"key": "slowk_period", "label": "SlowK周期", "default": 3, "type": "int"},
                {"key": "slowd_period", "label": "SlowD周期", "default": 3, "type": "int"},
            ],
            "outputs": ["k", "d", "j"],
        },
        "rsi": {
            "name": "RSI 相对强弱指标",
            "category": "sub",
            "params": [
                {"key": "period", "label": "周期", "default": 14, "type": "int"},
            ],
            "outputs": ["rsi"],
        },
        "boll": {
            "name": "BOLL 布林带",
            "category": "main",
            "params": [
                {"key": "period", "label": "周期", "default": 20, "type": "int"},
                {"key": "nbdev_up", "label": "上轨标准差倍数", "default": 2, "type": "int"},
                {"key": "nbdev_down", "label": "下轨标准差倍数", "default": 2, "type": "int"},
            ],
            "outputs": ["boll_upper", "boll_mid", "boll_lower"],
        },
        "atr": {
            "name": "ATR 真实波幅",
            "category": "sub",
            "params": [
                {"key": "period", "label": "周期", "default": 14, "type": "int"},
            ],
            "outputs": ["atr"],
        },
    }

    @classmethod
    def get_params(cls, indicator: str, user_params: Dict[str, Any] = None) -> Dict[str, Any]:
        """合并用户参数与默认参数"""
        meta = cls.INDICATOR_META.get(indicator, {})
        defaults = {p["key"]: p["default"] for p in meta.get("params", [])}
        if user_params:
            defaults.update(user_params)
        return defaults
