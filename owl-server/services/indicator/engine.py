"""TA-Lib 技术指标计算引擎"""

import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional
from datetime import date

from services.indicator.presets import IndicatorPreset


class IndicatorEngine:
    """技术指标计算引擎 — 基于 TA-Lib"""

    def compute_all(
        self,
        df: pd.DataFrame,
        indicators: List[str] = None,
        params: Dict[str, Dict[str, Any]] = None,
    ) -> pd.DataFrame:
        """
        计算指定指标列表并追加到 DataFrame

        参数:
            df: 必须包含 date, close 列；如有 open/high/low/volume 也可计算更多指标
            indicators: 要计算的指标名列表，默认全部
            params: 每个指标的自定义参数 {indicator_name: {key: value}}
        """
        if indicators is None:
            indicators = list(IndicatorPreset.INDICATOR_META.keys())

        params = params or {}

        # 基金净值构建 OHLCV（如果没有）
        df = self._ensure_ohlcv(df)

        close = df["close"].values.astype(np.float64)
        high = df["high"].values.astype(np.float64)
        low = df["low"].values.astype(np.float64)
        open_ = df["open"].values.astype(np.float64)
        volume = df.get("volume", pd.Series(np.zeros(len(df)))).values.astype(np.float64)

        for indicator in indicators:
            ind_params = params.get(indicator, {})
            try:
                if indicator == "ma":
                    df = self._compute_ma(df, close, ind_params)
                elif indicator == "ema":
                    df = self._compute_ema(df, close, ind_params)
                elif indicator == "macd":
                    df = self._compute_macd(df, close, ind_params)
                elif indicator == "kdj":
                    df = self._compute_kdj(df, high, low, close, ind_params)
                elif indicator == "rsi":
                    df = self._compute_rsi(df, close, ind_params)
                elif indicator == "boll":
                    df = self._compute_boll(df, close, ind_params)
                elif indicator == "atr":
                    df = self._compute_atr(df, high, low, close, ind_params)
            except Exception:
                continue

        return df

    def _ensure_ohlcv(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        基金净值没有 OHLCV，构建伪 OHLCV：
        - open = 前日收盘价（首日 open = close）
        - high = max(open, close)
        - low = min(open, close)
        - volume = 0
        """
        df = df.copy()
        if "open" not in df.columns:
            df["open"] = df["close"].shift(1).fillna(df["close"])
        if "high" not in df.columns:
            df["high"] = df[["open", "close"]].max(axis=1)
        if "low" not in df.columns:
            df["low"] = df[["open", "close"]].min(axis=1)
        if "volume" not in df.columns:
            df["volume"] = 0
        return df

    def _compute_ma(self, df: pd.DataFrame, close: np.ndarray, params: Dict) -> pd.DataFrame:
        """计算 MA 移动平均线"""
        import talib
        periods = params.get("periods", IndicatorPreset.MA_DEFAULT_PERIODS)
        for period in periods:
            df[f"ma{period}"] = talib.MA(close, timeperiod=period, matype=talib.MA_Type.SMA)
        return df

    def _compute_ema(self, df: pd.DataFrame, close: np.ndarray, params: Dict) -> pd.DataFrame:
        """计算 EMA 指数移动平均线"""
        import talib
        period = params.get("period", 20)
        df[f"ema{period}"] = talib.EMA(close, timeperiod=period)
        return df

    def _compute_macd(self, df: pd.DataFrame, close: np.ndarray, params: Dict) -> pd.DataFrame:
        """计算 MACD"""
        import talib
        fast = params.get("fast_period", IndicatorPreset.MACD_FAST)
        slow = params.get("slow_period", IndicatorPreset.MACD_SLOW)
        signal = params.get("signal_period", IndicatorPreset.MACD_SIGNAL)
        dif, dea, macd_hist = talib.MACD(close, fastperiod=fast, slowperiod=slow, signalperiod=signal)
        df["dif"] = dif
        df["dea"] = dea
        df["macd_hist"] = macd_hist * 2  # TA-Lib 返回的是 (DIF-DEA)/2，需乘2
        return df

    def _compute_kdj(self, df: pd.DataFrame, high: np.ndarray, low: np.ndarray,
                     close: np.ndarray, params: Dict) -> pd.DataFrame:
        """计算 KDJ"""
        import talib
        fastk = params.get("fastk_period", IndicatorPreset.KDJ_FASTK)
        slowk = params.get("slowk_period", IndicatorPreset.KDJ_SLOWK)
        slowd = params.get("slowd_period", IndicatorPreset.KDJ_SLOWD)
        k, d = talib.STOCH(high, low, close,
                           fastk_period=fastk, slowk_period=slowk, slowd_period=slowd)
        j = 2 * k - d
        df["k"] = k
        df["d"] = d
        df["j"] = j
        return df

    def _compute_rsi(self, df: pd.DataFrame, close: np.ndarray, params: Dict) -> pd.DataFrame:
        """计算 RSI"""
        import talib
        period = params.get("period", IndicatorPreset.RSI_DEFAULT)
        df[f"rsi{period}"] = talib.RSI(close, timeperiod=period)
        return df

    def _compute_boll(self, df: pd.DataFrame, close: np.ndarray, params: Dict) -> pd.DataFrame:
        """计算布林带"""
        import talib
        period = params.get("period", IndicatorPreset.BOLL_PERIOD)
        nbdev_up = params.get("nbdev_up", IndicatorPreset.BOLL_NBDEV_UP)
        nbdev_down = params.get("nbdev_down", IndicatorPreset.BOLL_NBDEV_DOWN)
        upper, mid, lower = talib.BBANDS(
            close, timeperiod=period, nbdevup=nbdev_up, nbdevdn=nbdev_down,
            matype=talib.MA_Type.SMA,
        )
        df["boll_upper"] = upper
        df["boll_mid"] = mid
        df["boll_lower"] = lower
        return df

    def _compute_atr(self, df: pd.DataFrame, high: np.ndarray, low: np.ndarray,
                     close: np.ndarray, params: Dict) -> pd.DataFrame:
        """计算 ATR"""
        import talib
        period = params.get("period", IndicatorPreset.ATR_PERIOD)
        df["atr"] = talib.ATR(high, low, close, timeperiod=period)
        return df

    def compute_kline_data(
        self,
        nav_list: List[Dict],
        period: str = "daily",
        custom_period_days: int = None,
    ) -> List[Dict]:
        """
        基于净值数据构建 K 线数据

        基金K线特殊逻辑:
        - 日K: 收盘=当日净值, 开盘=前日净值, 高/低取极值
        - 周K: 开盘=周首净值, 收盘=周末净值, 高/低=期间极值
        - 月K: 开盘=月初净值, 收盘=月末净值, 高/低=期间极值
        """
        if not nav_list:
            return []

        df = pd.DataFrame(nav_list)
        df["nav_date"] = pd.to_datetime(df["nav_date"])
        df = df.sort_values("nav_date").reset_index(drop=True)

        if period == "daily":
            return self._build_daily_kline(df)
        elif period == "weekly":
            return self._build_weekly_kline(df)
        elif period == "monthly":
            return self._build_monthly_kline(df)
        elif period == "quarterly":
            return self._build_quarterly_kline(df)
        elif period == "yearly":
            return self._build_yearly_kline(df)
        elif custom_period_days:
            return self._build_custom_kline(df, custom_period_days)
        return self._build_daily_kline(df)

    def _build_daily_kline(self, df: pd.DataFrame) -> List[Dict]:
        """构建日K线"""
        bars = []
        prev_nav = None
        for _, row in df.iterrows():
            close = float(row["nav"])
            open_ = prev_nav if prev_nav is not None else close
            high = max(open_, close)
            low = min(open_, close)
            bars.append({
                "date": row["nav_date"].strftime("%Y-%m-%d"),
                "open": round(open_, 4),
                "high": round(high, 4),
                "low": round(low, 4),
                "close": round(close, 4),
                "volume": 0,
                "acc_nav": float(row.get("acc_nav", close)),
                "daily_return": float(row["daily_return"]) if pd.notna(row.get("daily_return")) else None,
            })
            prev_nav = close
        return bars

    def _build_weekly_kline(self, df: pd.DataFrame) -> List[Dict]:
        """构建周K线"""
        df["week"] = df["nav_date"].dt.isocalendar().week.astype(int)
        df["year"] = df["nav_date"].dt.year
        return self._aggregate_kline(df, ["year", "week"])

    def _build_monthly_kline(self, df: pd.DataFrame) -> List[Dict]:
        """构建月K线"""
        df["month"] = df["nav_date"].dt.month
        df["year"] = df["nav_date"].dt.year
        return self._aggregate_kline(df, ["year", "month"])

    def _build_quarterly_kline(self, df: pd.DataFrame) -> List[Dict]:
        """构建季K线"""
        df["quarter"] = df["nav_date"].dt.quarter
        df["year"] = df["nav_date"].dt.year
        return self._aggregate_kline(df, ["year", "quarter"])

    def _build_yearly_kline(self, df: pd.DataFrame) -> List[Dict]:
        """构建年K线"""
        df["year"] = df["nav_date"].dt.year
        return self._aggregate_kline(df, ["year"])

    def _build_custom_kline(self, df: pd.DataFrame, period_days: int) -> List[Dict]:
        """构建自定义周期K线"""
        bars = []
        i = 0
        while i < len(df):
            chunk = df.iloc[i:i + period_days]
            if chunk.empty:
                break
            bar = self._aggregate_chunk(chunk)
            bars.append(bar)
            i += period_days
        return bars

    def _aggregate_kline(self, df: pd.DataFrame, group_cols: List[str]) -> List[Dict]:
        """按分组列聚合K线"""
        bars = []
        for _, group in df.groupby(group_cols, sort=True):
            bar = self._aggregate_chunk(group)
            bars.append(bar)
        return bars

    def _aggregate_chunk(self, group: pd.DataFrame) -> Dict:
        """聚合一组数据为单根K线"""
        first = group.iloc[0]
        last = group.iloc[-1]
        return {
            "date": first["nav_date"].strftime("%Y-%m-%d"),
            "open": round(float(first["nav"]), 4),
            "high": round(float(group["nav"].max()), 4),
            "low": round(float(group["nav"].min()), 4),
            "close": round(float(last["nav"]), 4),
            "volume": 0,
            "acc_nav": round(float(last.get("acc_nav", last["nav"])), 4),
            "daily_return": float(last["daily_return"]) if pd.notna(last.get("daily_return")) else None,
        }

    def detect_crossover_signals(
        self,
        df: pd.DataFrame,
        fast_col: str,
        slow_col: str,
    ) -> List[Dict]:
        """
        检测交叉信号（金叉/死叉）
        返回: [{"date": ..., "type": "golden_cross"/"death_cross", "fast_val": ..., "slow_val": ...}]
        """
        signals = []
        if fast_col not in df.columns or slow_col not in df.columns:
            return signals

        for i in range(1, len(df)):
            prev_fast = df[fast_col].iloc[i - 1]
            prev_slow = df[slow_col].iloc[i - 1]
            curr_fast = df[fast_col].iloc[i]
            curr_slow = df[slow_col].iloc[i]

            if pd.isna(prev_fast) or pd.isna(prev_slow) or pd.isna(curr_fast) or pd.isna(curr_slow):
                continue

            prev_diff = prev_fast - prev_slow
            curr_diff = curr_fast - curr_slow

            if prev_diff <= 0 and curr_diff > 0:
                signals.append({
                    "date": df["date"].iloc[i] if "date" in df.columns else str(i),
                    "type": "golden_cross",
                    "fast_val": float(curr_fast),
                    "slow_val": float(curr_slow),
                })
            elif prev_diff >= 0 and curr_diff < 0:
                signals.append({
                    "date": df["date"].iloc[i] if "date" in df.columns else str(i),
                    "type": "death_cross",
                    "fast_val": float(curr_fast),
                    "slow_val": float(curr_slow),
                })

        return signals


# 全局引擎实例
indicator_engine = IndicatorEngine()
