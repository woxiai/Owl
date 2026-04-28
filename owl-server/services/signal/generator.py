"""信号生成器 — 基于指标交叉/突破/阈值产生买卖信号"""

from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from models.signal import Signal, SignalRule
from models.fund import FundInfo, NavHistory
from services.indicator.engine import indicator_engine
from services.indicator.presets import IndicatorPreset

import numpy as np
import pandas as pd


class SignalGenerator:
    """信号生成器"""

    async def generate_signals_for_fund(
        self,
        db: AsyncSession,
        fund_code: str,
        user_id: Optional[int] = None,
    ) -> List[Dict]:
        """为指定基金生成所有启用的规则信号"""
        # 查询启用的信号规则
        query = select(SignalRule).where(
            SignalRule.fund_code == fund_code,
            SignalRule.is_active == 1,
            SignalRule.is_deleted == 0,
        )
        if user_id:
            query = query.where(SignalRule.user_id == user_id)

        result = await db.execute(query)
        rules = result.scalars().all()

        if not rules:
            return []

        # 获取净值数据
        nav_result = await db.execute(
            select(NavHistory)
            .where(NavHistory.fund_code == fund_code, NavHistory.is_deleted == 0)
            .order_by(NavHistory.nav_date.desc())
            .limit(300)
        )
        nav_list = nav_result.scalars().all()
        if len(nav_list) < 2:
            return []

        # 转为 DataFrame
        nav_data = pd.DataFrame([n.to_dict() for n in reversed(nav_list)])
        nav_data["nav_date"] = pd.to_datetime(nav_data["nav_date"])
        nav_data = nav_data.sort_values("nav_date").reset_index(drop=True)
        nav_data["date"] = nav_data["nav_date"].dt.strftime("%Y-%m-%d")
        nav_data["close"] = nav_data["nav"].astype(float)

        # 计算指标
        indicators = self._get_indicators_from_rules(rules)
        nav_data = indicator_engine.compute_all(nav_data, indicators)

        # 对每条规则生成信号
        all_signals = []
        for rule in rules:
            signals = self._evaluate_rule(nav_data, rule)
            all_signals.extend(signals)

        # 写入信号记录
        today = date.today()
        for sig_data in all_signals:
            trigger_date = sig_data.get("trigger_date")
            if isinstance(trigger_date, str):
                trigger_date = date.fromisoformat(trigger_date)
            # 避免重复生成
            existing = await db.execute(
                select(Signal.id).where(
                    Signal.user_id == rule.user_id,
                    Signal.fund_code == fund_code,
                    Signal.direction == sig_data["direction"],
                    Signal.trigger_date == trigger_date,
                    Signal.signal_type == sig_data["signal_type"],
                    Signal.is_deleted == 0,
                )
            )
            if existing.scalar_one_or_none():
                continue

            signal = Signal(
                user_id=rule.user_id,
                fund_code=fund_code,
                rule_id=rule.id,
                strategy_id=rule.strategy_id,
                signal_type=sig_data["signal_type"],
                direction=sig_data["direction"],
                strength=sig_data.get("strength", "medium"),
                trigger_nav=sig_data["trigger_nav"],
                trigger_date=trigger_date,
                trigger_time=datetime.now(),
                reason=sig_data["reason"],
                indicator_snapshot=sig_data.get("indicator_snapshot"),
                expires_at=datetime.now() + timedelta(hours=24),
                status="pending",
            )
            db.add(signal)
            all_signals.append(sig_data)

        await db.commit()
        return all_signals

    def _get_indicators_from_rules(self, rules: List[SignalRule]) -> List[str]:
        """从规则列表中提取需要计算的指标"""
        indicator_map = {
            "ma_cross": ["ma"],
            "macd_cross": ["macd"],
            "kdj_cross": ["kdj"],
            "rsi_over": ["rsi"],
            "boll_break": ["boll"],
            "stop_profit_loss": ["ma"],
            "custom": ["ma", "macd", "kdj", "rsi", "boll"],
        }
        indicators = set()
        for rule in rules:
            for ind in indicator_map.get(rule.rule_type, []):
                indicators.add(ind)
        return list(indicators)

    def _evaluate_rule(self, df: pd.DataFrame, rule: SignalRule) -> List[Dict]:
        """评估单条规则是否触发信号"""
        signals = []
        rule_type = rule.rule_type
        params = rule.rule_params or {}

        if len(df) < 2:
            return signals

        # 只评估最近一条数据
        current = df.iloc[-1]
        prev = df.iloc[-2]
        current_date = current["date"]
        current_nav = float(current["close"])

        if rule_type == "ma_cross":
            signals.extend(self._check_ma_cross(current, prev, current_date, current_nav, params))
        elif rule_type == "macd_cross":
            signals.extend(self._check_macd_cross(current, prev, current_date, current_nav, params))
        elif rule_type == "kdj_cross":
            signals.extend(self._check_kdj_cross(current, prev, current_date, current_nav, params))
        elif rule_type == "rsi_over":
            signals.extend(self._check_rsi(current, current_date, current_nav, params))
        elif rule_type == "boll_break":
            signals.extend(self._check_boll_break(current, prev, current_date, current_nav, params))
        elif rule_type == "stop_profit_loss":
            signals.extend(self._check_stop_profit_loss(current, current_date, current_nav, params))

        # 计算信号强度
        for sig in signals:
            sig["strength"] = self._calc_strength(df, sig)
            sig["indicator_snapshot"] = self._build_snapshot(current)

        return signals

    def _check_ma_cross(self, current, prev, date_str: str, nav: float, params: Dict) -> List[Dict]:
        """MA 金叉/死叉检测"""
        signals = []
        fast_period = params.get("fast_period", 5)
        slow_period = params.get("slow_period", 20)
        fast_col = f"ma{fast_period}"
        slow_col = f"ma{slow_period}"

        if fast_col not in current.index or slow_col not in current.index:
            return signals

        curr_fast = current[fast_col]
        curr_slow = current[slow_col]
        prev_fast = prev[fast_col]
        prev_slow = prev[slow_col]

        if pd.isna(curr_fast) or pd.isna(curr_slow) or pd.isna(prev_fast) or pd.isna(prev_slow):
            return signals

        if prev_fast <= prev_slow and curr_fast > curr_slow:
            signals.append({
                "signal_type": "ma_cross",
                "direction": "buy",
                "trigger_date": date_str,
                "trigger_nav": nav,
                "reason": f"MA{fast_period}上穿MA{slow_period}，金叉信号",
            })
        elif prev_fast >= prev_slow and curr_fast < curr_slow:
            signals.append({
                "signal_type": "ma_cross",
                "direction": "sell",
                "trigger_date": date_str,
                "trigger_nav": nav,
                "reason": f"MA{fast_period}下穿MA{slow_period}，死叉信号",
            })

        return signals

    def _check_macd_cross(self, current, prev, date_str: str, nav: float, params: Dict) -> List[Dict]:
        """MACD 交叉检测"""
        signals = []
        if "dif" not in current.index or "dea" not in current.index:
            return signals

        curr_dif = current["dif"]
        curr_dea = current["dea"]
        prev_dif = prev["dif"]
        prev_dea = prev["dea"]

        if pd.isna(curr_dif) or pd.isna(curr_dea) or pd.isna(prev_dif) or pd.isna(prev_dea):
            return signals

        if prev_dif <= prev_dea and curr_dif > curr_dea:
            signals.append({
                "signal_type": "macd_cross",
                "direction": "buy",
                "trigger_date": date_str,
                "trigger_nav": nav,
                "reason": "MACD金叉信号",
            })
        elif prev_dif >= prev_dea and curr_dif < curr_dea:
            signals.append({
                "signal_type": "macd_cross",
                "direction": "sell",
                "trigger_date": date_str,
                "trigger_nav": nav,
                "reason": "MACD死叉信号",
            })

        return signals

    def _check_kdj_cross(self, current, prev, date_str: str, nav: float, params: Dict) -> List[Dict]:
        """KDJ 交叉检测"""
        signals = []
        if "k" not in current.index or "d" not in current.index:
            return signals

        curr_k = current["k"]
        curr_d = current["d"]
        prev_k = prev["k"]
        prev_d = prev["d"]

        if pd.isna(curr_k) or pd.isna(curr_d) or pd.isna(prev_k) or pd.isna(prev_d):
            return signals

        if prev_k <= prev_d and curr_k > curr_d:
            signals.append({
                "signal_type": "kdj_cross",
                "direction": "buy",
                "trigger_date": date_str,
                "trigger_nav": nav,
                "reason": "KDJ金叉信号",
            })
        elif prev_k >= prev_d and curr_k < curr_d:
            signals.append({
                "signal_type": "kdj_cross",
                "direction": "sell",
                "trigger_date": date_str,
                "trigger_nav": nav,
                "reason": "KDJ死叉信号",
            })

        return signals

    def _check_rsi(self, current, date_str: str, nav: float, params: Dict) -> List[Dict]:
        """RSI 超买超卖检测"""
        signals = []
        period = params.get("period", 14)
        rsi_col = f"rsi{period}"

        if rsi_col not in current.index:
            return signals

        rsi = current[rsi_col]
        if pd.isna(rsi):
            return signals

        overbought = params.get("overbought", 70)
        oversold = params.get("oversold", 30)

        if rsi < oversold:
            signals.append({
                "signal_type": "rsi_over",
                "direction": "buy",
                "trigger_date": date_str,
                "trigger_nav": nav,
                "reason": f"RSI{period}={rsi:.1f}，低于{oversold}超卖区间",
            })
        elif rsi > overbought:
            signals.append({
                "signal_type": "rsi_over",
                "direction": "sell",
                "trigger_date": date_str,
                "trigger_nav": nav,
                "reason": f"RSI{period}={rsi:.1f}，高于{overbought}超买区间",
            })

        return signals

    def _check_boll_break(self, current, prev, date_str: str, nav: float, params: Dict) -> List[Dict]:
        """布林带突破检测"""
        signals = []
        if "boll_upper" not in current.index or "boll_lower" not in current.index:
            return signals

        upper = current["boll_upper"]
        lower = current["boll_lower"]
        prev_upper = prev.get("boll_upper")
        prev_lower = prev.get("boll_lower")

        if pd.isna(upper) or pd.isna(lower):
            return signals

        if not pd.isna(prev_lower) and prev["close"] < prev_lower and nav > lower:
            signals.append({
                "signal_type": "boll_break",
                "direction": "buy",
                "trigger_date": date_str,
                "trigger_nav": nav,
                "reason": "价格突破布林带下轨",
            })
        elif not pd.isna(prev_upper) and prev["close"] > prev_upper and nav < upper:
            signals.append({
                "signal_type": "boll_break",
                "direction": "sell",
                "trigger_date": date_str,
                "trigger_nav": nav,
                "reason": "价格跌破布林带上轨",
            })

        return signals

    def _check_stop_profit_loss(self, current, date_str: str, nav: float, params: Dict) -> List[Dict]:
        """止盈止损检测（需外部持仓信息）"""
        # 这里只是模板，实际需要查询用户持仓
        return []

    def _calc_strength(self, df: pd.DataFrame, signal: Dict) -> str:
        """计算信号强度"""
        score = 0
        nav = signal["trigger_nav"]

        # 多指标共振加分
        last = df.iloc[-1]
        if "ma5" in last.index and "ma20" in last.index:
            if not pd.isna(last["ma5"]) and not pd.isna(last["ma20"]):
                if signal["direction"] == "buy" and last["ma5"] > last["ma20"]:
                    score += 1
                elif signal["direction"] == "sell" and last["ma5"] < last["ma20"]:
                    score += 1

        if "dif" in last.index and "dea" in last.index:
            if not pd.isna(last["dif"]) and not pd.isna(last["dea"]):
                if signal["direction"] == "buy" and last["dif"] > last["dea"]:
                    score += 1
                elif signal["direction"] == "sell" and last["dif"] < last["dea"]:
                    score += 1

        if "rsi14" in last.index and not pd.isna(last["rsi14"]):
            rsi = last["rsi14"]
            if signal["direction"] == "buy" and rsi < 30:
                score += 1
            elif signal["direction"] == "sell" and rsi > 70:
                score += 1

        if score >= 2:
            return "strong"
        elif score >= 1:
            return "medium"
        return "weak"

    def _build_snapshot(self, row) -> Dict:
        """构建指标快照"""
        snapshot = {}
        for col in row.index:
            if col.startswith(("ma", "ema", "dif", "dea", "macd", "k", "d", "j",
                               "rsi", "boll", "atr")):
                val = row[col]
                snapshot[col] = round(float(val), 4) if pd.notna(val) else None
        return snapshot


# 全局实例
signal_generator = SignalGenerator()
