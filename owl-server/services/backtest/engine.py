"""回测引擎 — 核心回测逻辑，含 T+N 模拟、费用计算、持仓管理"""

import time
import math
from datetime import date, datetime, timedelta
from typing import Dict, Any, List, Optional
from decimal import Decimal

import numpy as np
import pandas as pd

from services.backtest.fee_model import FeeModel
from services.backtest.sandbox import strategy_sandbox
from services.indicator.engine import indicator_engine
from services.indicator.presets import IndicatorPreset


class BacktestEngine:
    """回测引擎"""

    def __init__(self):
        self.indicator_engine = indicator_engine

    async def run(
        self,
        nav_data: List[Dict],
        strategy_params: Dict[str, Any],
        strategy_script: Optional[str],
        fund_info: Dict[str, Any],
        config: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        执行回测

        参数:
            nav_data: 净值历史列表 [{"nav_date": "2020-01-02", "nav": 1.0, "acc_nav": 1.0, ...}]
            strategy_params: 策略参数
            strategy_script: 自定义策略脚本（可选）
            fund_info: 基金信息字典
            config: 回测配置

        返回: 回测结果字典
        """
        start_time = time.time()

        # 构建费用模型
        fee_model = FeeModel.from_fund_info(fund_info)
        if config.get("fee_purchase_rate") is not None:
            fee_model.effective_purchase_rate = config["fee_purchase_rate"]

        # 准备 DataFrame
        df = pd.DataFrame(nav_data)
        df["nav_date"] = pd.to_datetime(df["nav_date"])
        df = df.sort_values("nav_date").reset_index(drop=True)
        df["date"] = df["nav_date"].dt.strftime("%Y-%m-%d")
        df["close"] = df["nav"].astype(float)

        if df.empty:
            return {"status": "failed", "error_message": "无净值数据"}

        # 计算技术指标
        strategy_type = strategy_params.get("strategy_type", "ma_cross")
        indicators_to_compute = self._get_required_indicators(strategy_type, strategy_params)
        df = self.indicator_engine.compute_all(df, indicators_to_compute)

        # 回测配置
        initial_capital = float(config.get("initial_capital", 100000))
        position_mode = config.get("position_mode", "fixed")
        position_ratio = float(config.get("position_ratio", 0.3))
        simulate_t_plus_n = config.get("simulate_t_plus_n", True)
        simulate_limit_buy = config.get("simulate_limit_buy", True)
        confirm_days = fund_info.get("confirm_days", 1)
        max_buy_amount = fund_info.get("max_buy_amount")
        dividend_method = config.get("dividend_method", "reinvest")
        benchmark_code = config.get("benchmark_code")

        # 回测状态
        cash = initial_capital
        shares = 0.0
        total_cost = 0.0
        buy_date = None
        trades = []
        equity_curve = []
        peak_equity = initial_capital
        max_drawdown = 0.0
        max_drawdown_start = None
        max_drawdown_end = None
        peak_equity_date = None

        # 生成信号
        if strategy_script:
            signals = self._run_custom_strategy(df, strategy_script, strategy_params)
        else:
            signals = self._run_builtin_strategy(df, strategy_type, strategy_params)

        # 信号按日期索引
        signal_map = {}
        for sig in signals:
            signal_map[sig["date"]] = sig

        # 逐日模拟
        pending_buy = None
        pending_sell = None

        for i in range(len(df)):
            row = df.iloc[i]
            current_date = row["date"]
            current_nav = float(row["close"])

            # 处理 T+N 挂单成交
            if simulate_t_plus_n:
                if pending_buy and pending_buy["trade_date"] == current_date:
                    trade_result = self._execute_buy(
                        pending_buy["amount"], current_nav, fee_model, shares,
                        fund_info, simulate_limit_buy, max_buy_amount,
                    )
                        if trade_result["success"]:
                            shares = trade_result["shares_after"]
                            cash = trade_result["cash_after"]
                            total_cost += trade_result["amount"]
                            buy_date = current_date
                        trades.append({
                            "signal_date": pending_buy["signal_date"],
                            "trade_date": current_date,
                            "direction": "buy",
                            "nav": current_nav,
                            "shares": trade_result["shares_bought"],
                            "amount": trade_result["amount"],
                            "fee_purchase": trade_result["fee"],
                            "fee_redeem": 0,
                            "fee_total": trade_result["fee"],
                            "shares_after": shares,
                            "cash_after": cash,
                            "status": "filled",
                            "signal_reason": pending_buy.get("reason", ""),
                        })
                    pending_buy = None

                if pending_sell and pending_sell["trade_date"] == current_date:
                    holding_days = self._calc_holding_days(buy_date, current_date)
                    trade_result = self._execute_sell(
                        pending_sell["shares"], current_nav, fee_model,
                        holding_days, cash, shares,
                    )
                    if trade_result["success"]:
                        shares = trade_result["shares_after"]
                        cash = trade_result["cash_after"]
                        total_cost = total_cost * (shares / (shares + trade_result["shares_sold"])) if shares > 0 else 0
                        profit = trade_result["amount"] - (trade_result["shares_sold"] * (total_cost / shares if shares > 0 else 0)) if shares > 0 else 0
                        trades.append({
                            "signal_date": pending_sell["signal_date"],
                            "trade_date": current_date,
                            "direction": "sell",
                            "nav": current_nav,
                            "shares": trade_result["shares_sold"],
                            "amount": trade_result["amount"],
                            "fee_purchase": 0,
                            "fee_redeem": trade_result["fee"],
                            "fee_total": trade_result["fee"],
                            "shares_after": shares,
                            "cash_after": cash,
                            "status": "filled",
                            "signal_reason": pending_sell.get("reason", ""),
                            "profit": profit,
                        })
                        if shares <= 0:
                            buy_date = None
                            total_cost = 0
                    pending_sell = None
            else:
                # 无 T+N，当日直接成交
                sig = signal_map.get(current_date)
                if sig:
                    if sig["direction"] == "buy" and cash > 0:
                        invest = cash * position_ratio if position_mode != "full" else cash
                        trade_result = self._execute_buy(
                            invest, current_nav, fee_model, shares,
                            fund_info, simulate_limit_buy, max_buy_amount,
                        )
                        if trade_result["success"]:
                            shares = trade_result["shares_after"]
                            cash = trade_result["cash_after"]
                            total_cost += trade_result["amount"]
                            buy_date = current_date
                            trades.append({
                                "signal_date": current_date,
                                "trade_date": current_date,
                                "direction": "buy",
                                "nav": current_nav,
                                "shares": trade_result["shares_bought"],
                                "amount": trade_result["amount"],
                                "fee_purchase": trade_result["fee"],
                                "fee_redeem": 0,
                                "fee_total": trade_result["fee"],
                                "shares_after": shares,
                                "cash_after": cash,
                                "status": "filled",
                                "signal_reason": sig.get("reason", ""),
                            })
                    elif sig["direction"] == "sell" and shares > 0:
                        holding_days = self._calc_holding_days(buy_date, current_date)
                        sell_shares = shares
                        trade_result = self._execute_sell(
                            shares, current_nav, fee_model, holding_days, cash, shares,
                        )
                        if trade_result["success"]:
                            profit = trade_result["amount"] - (total_cost * (trade_result["shares_sold"] / sell_shares)) if sell_shares > 0 else 0
                            shares = 0
                            total_cost = 0
                            cash = trade_result["cash_after"]
                            trades.append({
                                "signal_date": current_date,
                                "trade_date": current_date,
                                "direction": "sell",
                                "nav": current_nav,
                                "shares": trade_result["shares_sold"],
                                "amount": trade_result["amount"],
                                "fee_purchase": 0,
                                "fee_redeem": trade_result["fee"],
                                "fee_total": trade_result["fee"],
                                "shares_after": shares,
                                "cash_after": cash,
                                "status": "filled",
                                "signal_reason": sig.get("reason", ""),
                                "profit": profit,
                            })
                            buy_date = None

            # T+N 挂单
            if simulate_t_plus_n:
                sig = signal_map.get(current_date)
                if sig:
                    # 计算成交日
                    trade_date_idx = min(i + confirm_days, len(df) - 1)
                    trade_date = df.iloc[trade_date_idx]["date"]

                    if sig["direction"] == "buy" and cash > 0 and pending_buy is None:
                        invest = cash * position_ratio if position_mode != "full" else cash
                        pending_buy = {
                            "signal_date": current_date,
                            "trade_date": trade_date,
                            "amount": invest,
                            "reason": sig.get("reason", ""),
                        }
                    elif sig["direction"] == "sell" and shares > 0 and pending_sell is None:
                        pending_sell = {
                            "signal_date": current_date,
                            "trade_date": trade_date,
                            "shares": shares,
                            "reason": sig.get("reason", ""),
                        }

            # 记录每日权益
            market_value = shares * current_nav + cash
            equity_curve.append({
                "date": current_date,
                "equity": round(market_value, 2),
                "nav": current_nav,
                "shares": round(shares, 2),
                "cash": round(cash, 2),
            })

            # 计算最大回撤
            if market_value > peak_equity:
                peak_equity = market_value
                peak_equity_date = current_date
            drawdown = (peak_equity - market_value) / peak_equity if peak_equity > 0 else 0
            if drawdown > max_drawdown:
                max_drawdown = drawdown
                max_drawdown_start = peak_equity_date
                max_drawdown_end = current_date

        # 计算回测指标
        duration_ms = int((time.time() - start_time) * 1000)
        final_capital = shares * float(df.iloc[-1]["close"]) + cash
        total_return = (final_capital - initial_capital) / initial_capital

        # 年化收益率
        days = (df.iloc[-1]["nav_date"] - df.iloc[0]["nav_date"]).days
        annual_return = (1 + total_return) ** (252 / max(days, 1)) - 1 if days > 0 else 0

        # 夏普比率
        daily_returns = []
        for i in range(1, len(equity_curve)):
            prev = equity_curve[i - 1]["equity"]
            curr = equity_curve[i]["equity"]
            if prev > 0:
                daily_returns.append((curr - prev) / prev)
        sharpe_ratio = 0
        if daily_returns:
            mean_ret = np.mean(daily_returns)
            std_ret = np.std(daily_returns)
            sharpe_ratio = (mean_ret / std_ret * np.sqrt(252)) if std_ret > 0 else 0

        # 胜率与盈亏比
        buy_trades = [t for t in trades if t["direction"] == "buy"]
        sell_trades = [t for t in trades if t["direction"] == "sell"]
        profitable = sum(1 for t in sell_trades if t.get("profit", 0) > 0)
        losing = sum(1 for t in sell_trades if t.get("profit", 0) < 0)
        win_rate = profitable / len(sell_trades) if sell_trades else 0

        # 盈亏比
        total_profit = sum(t.get("profit", 0) for t in sell_trades if t.get("profit", 0) > 0)
        total_loss = abs(sum(t.get("profit", 0) for t in sell_trades if t.get("profit", 0) < 0))
        profit_loss_ratio = (total_profit / profitable) / (total_loss / losing) if losing > 0 and profitable > 0 else (total_profit if total_loss == 0 else 0)

        # 月度收益
        monthly_returns = self._calc_monthly_returns(equity_curve)

        # 回撤曲线
        drawdown_curve = self._calc_drawdown_curve(equity_curve)

        result = {
            "status": "completed",
            "initial_capital": initial_capital,
            "final_capital": round(final_capital, 2),
            "total_return": round(total_return, 6),
            "annual_return": round(annual_return, 6),
            "max_drawdown": round(max_drawdown, 6),
            "max_drawdown_start": max_drawdown_start,
            "max_drawdown_end": max_drawdown_end,
            "sharpe_ratio": round(sharpe_ratio, 4),
            "calmar_ratio": round(annual_return / max_drawdown, 4) if max_drawdown > 0 else 0,
            "volatility": round(np.std(daily_returns) * np.sqrt(252), 6) if daily_returns else 0,
            "win_rate": round(win_rate, 6),
            "profit_loss_ratio": round(profit_loss_ratio, 4),
            "trade_count": len(trades),
            "buy_count": len(buy_trades),
            "sell_count": len(sell_trades),
            "fee_total": round(sum(t["fee_total"] for t in trades), 2),
            "trades": trades,
            "equity_curve": equity_curve,
            "drawdown_curve": drawdown_curve,
            "monthly_returns": monthly_returns,
            "params_snapshot": {**strategy_params, **config},
            "duration_ms": duration_ms,
        }

        return result

    def _get_required_indicators(self, strategy_type: str, params: Dict) -> List[str]:
        """根据策略类型返回需要计算的指标"""
        mapping = {
            "ma_cross": ["ma"],
            "momentum": ["ma", "rsi"],
            "dca": [],
            "valuation": [],
            "custom": ["ma", "macd", "kdj", "rsi", "boll"],
            "combo": ["ma", "macd", "kdj", "rsi"],
        }
        return mapping.get(strategy_type, ["ma"])

    def _run_builtin_strategy(
        self, df: pd.DataFrame, strategy_type: str, params: Dict
    ) -> List[Dict]:
        """运行内置策略生成信号"""
        signals = []

        if strategy_type == "ma_cross":
            fast_period = params.get("fast_period", 5)
            slow_period = params.get("slow_period", 20)
            fast_col = f"ma{fast_period}"
            slow_col = f"ma{slow_period}"

            crossovers = self.indicator_engine.detect_crossover_signals(df, fast_col, slow_col)
            for co in crossovers:
                direction = "buy" if co["type"] == "golden_cross" else "sell"
                signals.append({
                    "date": co["date"],
                    "direction": direction,
                    "reason": f"MA{fast_period}{'金叉' if direction == 'buy' else '死叉'}MA{slow_period}",
                })

        elif strategy_type == "momentum":
            # 动量策略：RSI 低于30买入，高于70卖出
            rsi_col = "rsi14"
            if rsi_col in df.columns:
                for i in range(1, len(df)):
                    rsi = df[rsi_col].iloc[i]
                    if pd.notna(rsi):
                        if rsi < 30:
                            signals.append({
                                "date": df["date"].iloc[i],
                                "direction": "buy",
                                "reason": f"RSI={rsi:.1f}<30,超卖买入",
                            })
                        elif rsi > 70:
                            signals.append({
                                "date": df["date"].iloc[i],
                                "direction": "sell",
                                "reason": f"RSI={rsi:.1f}>70,超买卖出",
                            })

        elif strategy_type == "dca":
            # 定投策略：每个交易日买入固定金额
            dca_amount = params.get("dca_amount", 1000)
            dca_interval = params.get("dca_interval", 5)  # 每5个交易日
            for i in range(0, len(df), dca_interval):
                signals.append({
                    "date": df["date"].iloc[i],
                    "direction": "buy",
                    "reason": f"定期定额买入{dca_amount}元",
                })

        elif strategy_type == "macd_cross":
            if "dif" in df.columns and "dea" in df.columns:
                crossovers = self.indicator_engine.detect_crossover_signals(df, "dif", "dea")
                for co in crossovers:
                    direction = "buy" if co["type"] == "golden_cross" else "sell"
                    signals.append({
                        "date": co["date"],
                        "direction": direction,
                        "reason": f"MACD{'金叉' if direction == 'buy' else '死叉'}",
                    })

        return signals

    def _run_custom_strategy(
        self, df: pd.DataFrame, script: str, params: Dict
    ) -> List[Dict]:
        """运行自定义策略脚本"""
        # 准备上下文数据
        nav_list = []
        for _, row in df.iterrows():
            item = {"date": row["date"], "close": float(row["close"])}
            for col in df.columns:
                if col.startswith(("ma", "ema", "dif", "dea", "macd", "k", "d", "j",
                                   "rsi", "boll", "atr")):
                    val = row.get(col)
                    item[col] = float(val) if pd.notna(val) else None
            nav_list.append(item)

        context = {
            "nav_data": nav_list,
            "params": params,
        }

        result = strategy_sandbox.execute(script, context)
        if result["success"]:
            return result["signals"]
        return []

    def _execute_buy(
        self,
        invest_amount: float,
        nav: float,
        fee_model: FeeModel,
        current_shares: float,
        fund_info: Dict,
        simulate_limit: bool,
        max_buy_amount: Optional[float],
    ) -> Dict:
        """执行买入操作"""
        # 检查限购
        if simulate_limit and max_buy_amount and invest_amount > max_buy_amount:
            invest_amount = max_buy_amount

        if invest_amount <= 0 or nav <= 0:
            return {"success": False, "reason": "金额不足或净值为0"}

        # 扣除申购费
        actual_amount, fee = fee_model.calc_purchase_amount(invest_amount)
        shares_bought = actual_amount / nav
        shares_bought = math.floor(shares_bought * 100) / 100  # 保留两位小数向下取整

        return {
            "success": True,
            "shares_bought": round(shares_bought, 2),
            "amount": round(shares_bought * nav, 2),
            "fee": fee,
            "shares_after": round(current_shares + shares_bought, 2),
            "cash_after": round(invest_amount - shares_bought * nav - fee, 2),
        }

    def _execute_sell(
        self,
        sell_shares: float,
        nav: float,
        fee_model: FeeModel,
        holding_days: int,
        current_cash: float,
        current_shares: float,
    ) -> Dict:
        """执行卖出操作"""
        if sell_shares <= 0 or nav <= 0:
            return {"success": False, "reason": "份额不足或净值为0"}

        sell_shares = min(sell_shares, current_shares)
        amount = sell_shares * nav
        fee = fee_model.calc_redeem_fee(amount, holding_days)

        return {
            "success": True,
            "shares_sold": round(sell_shares, 2),
            "amount": round(amount, 2),
            "fee": fee,
            "shares_after": round(current_shares - sell_shares, 2),
            "cash_after": round(current_cash + amount - fee, 2),
        }

    def _calc_holding_days(self, buy_date_str: Optional[str], sell_date_str: str) -> int:
        """计算持有天数"""
        if not buy_date_str:
            return 0
        try:
            buy = datetime.strptime(buy_date_str, "%Y-%m-%d")
            sell = datetime.strptime(sell_date_str, "%Y-%m-%d")
            return (sell - buy).days
        except ValueError:
            return 0

    def _calc_monthly_returns(self, equity_curve: List[Dict]) -> Dict:
        """计算月度收益矩阵"""
        monthly = {}
        for item in equity_curve:
            dt = datetime.strptime(item["date"], "%Y-%m-%d")
            key = f"{dt.year}-{dt.month:02d}"
            monthly[key] = item["equity"]

        sorted_keys = sorted(monthly.keys())
        returns = {}
        prev_equity = None
        for key in sorted_keys:
            if prev_equity and prev_equity > 0:
                returns[key] = round((monthly[key] - prev_equity) / prev_equity, 6)
            else:
                returns[key] = 0
            prev_equity = monthly[key]

        return returns

    def _calc_drawdown_curve(self, equity_curve: List[Dict]) -> List[Dict]:
        """计算回撤曲线"""
        result = []
        peak = 0
        for item in equity_curve:
            equity = item["equity"]
            if equity > peak:
                peak = equity
            drawdown = (peak - equity) / peak if peak > 0 else 0
            result.append({
                "date": item["date"],
                "drawdown": round(drawdown, 6),
            })
        return result


# 全局引擎实例
backtest_engine = BacktestEngine()
