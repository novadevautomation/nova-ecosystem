"""
Backtesting runner — wraps a simple vectorized backtest.
Uses pandas-based logic (avoids vectorbt version conflicts on Windows).
"""
import pandas as pd
import numpy as np
from part3_trading_bot.data.fetcher import fetch_bars
from part3_trading_bot.data.preprocessor import add_technical_indicators
from part3_trading_bot.strategies.rule_based import get_signal_series
from shared.logger import get_logger

log = get_logger("backtester")


def run_backtest(
    symbol: str,
    timeframe: str = "1D",
    days_back: int = 500,
    initial_capital: float = 10_000.0,
    commission: float = 0.001,  # 0.1% per trade
) -> dict:
    """
    Simple event-driven backtest using the rule-based consensus strategy.
    Returns a performance metrics dict.
    """
    log.info(f"Running backtest: {symbol} | {timeframe} | {days_back} days")

    df = fetch_bars(symbol, timeframe=timeframe, days_back=days_back)
    if df.empty:
        log.error("No data returned for backtest")
        return {}

    df = add_technical_indicators(df)
    df = df.dropna()

    if len(df) < 60:
        log.error(f"Insufficient data for backtest: {len(df)} bars")
        return {}

    # Get signals
    signals = get_signal_series(df)
    df["signal"] = signals.values

    # Simulate trades
    capital = initial_capital
    position = 0  # shares held
    entry_price = 0.0
    trades = []
    equity_curve = [capital]

    for i in range(1, len(df)):
        price = df["close"].iloc[i]
        sig = df["signal"].iloc[i]

        # Entry
        if sig == "BUY" and position == 0:
            shares = int(capital * 0.95 / price)  # 95% of capital
            if shares > 0:
                cost = shares * price * (1 + commission)
                capital -= cost
                position = shares
                entry_price = price

        # Exit (SELL signal or end of data)
        elif (sig == "SELL" or i == len(df) - 1) and position > 0:
            proceeds = position * price * (1 - commission)
            capital += proceeds
            pnl = proceeds - position * entry_price * (1 + commission)
            trades.append({
                "entry": entry_price,
                "exit": price,
                "pnl": pnl,
                "pnl_pct": price / entry_price - 1,
                "outcome": "win" if pnl > 0 else "loss",
            })
            position = 0
            entry_price = 0.0

        equity_curve.append(capital + (position * price if position > 0 else 0))

    # Calculate metrics
    if not trades:
        log.warning("No trades executed in backtest")
        return {
            "symbol": symbol, "timeframe": timeframe, "n_bars": len(df),
            "n_trades": 0, "win_rate": 0, "total_return": 0,
            "cagr": 0, "max_drawdown": 0, "sharpe": 0,
        }

    wins = [t for t in trades if t["outcome"] == "win"]
    win_rate = len(wins) / len(trades)
    total_return = (equity_curve[-1] - initial_capital) / initial_capital

    # CAGR
    years = days_back / 252
    cagr = (equity_curve[-1] / initial_capital) ** (1 / max(years, 0.1)) - 1

    # Max drawdown
    eq = pd.Series(equity_curve)
    peak = eq.expanding().max()
    drawdown = (eq - peak) / peak
    max_dd = abs(drawdown.min())

    # Sharpe ratio
    daily_returns = pd.Series([t["pnl_pct"] for t in trades])
    sharpe = (daily_returns.mean() / daily_returns.std() * np.sqrt(252)) if daily_returns.std() > 0 else 0

    result = {
        "symbol": symbol,
        "timeframe": timeframe,
        "n_bars": len(df),
        "n_trades": len(trades),
        "win_rate": round(win_rate, 4),
        "total_return": round(total_return, 4),
        "cagr": round(cagr, 4),
        "max_drawdown": round(max_dd, 4),
        "sharpe": round(float(sharpe), 3),
        "final_equity": round(equity_curve[-1], 2),
        "avg_pnl_per_trade": round(sum(t["pnl"] for t in trades) / len(trades), 2),
    }

    log.info(
        f"Backtest complete: {symbol} | "
        f"trades={len(trades)} | win_rate={win_rate:.1%} | "
        f"return={total_return:.1%} | max_dd={max_dd:.1%} | sharpe={sharpe:.2f}"
    )

    # Overfitting warning
    if win_rate > 0.75:
        log.warning(f"Win rate {win_rate:.1%} looks too high — check for overfitting!")

    return result


def run_multi_symbol_backtest(
    symbols: list[str] = None,
    timeframe: str = "1D",
    days_back: int = 500,
) -> list[dict]:
    """Run backtests on multiple symbols and return sorted results."""
    if symbols is None:
        symbols = ["SPY", "QQQ", "IWM"]

    results = []
    for sym in symbols:
        result = run_backtest(sym, timeframe=timeframe, days_back=days_back)
        if result:
            results.append(result)

    results.sort(key=lambda r: r.get("win_rate", 0), reverse=True)

    print("\n" + "="*70)
    print(f"  BACKTEST RESULTS ({timeframe} | {days_back} days)")
    print("="*70)
    print(f"  {'Symbol':<8} {'Trades':<8} {'Win%':<8} {'Return':<10} {'MaxDD':<8} {'Sharpe'}")
    print("-"*70)
    for r in results:
        print(
            f"  {r['symbol']:<8} {r['n_trades']:<8} "
            f"{r['win_rate']*100:.1f}%   {r['total_return']*100:>+6.1f}%    "
            f"{r['max_drawdown']*100:.1f}%    {r['sharpe']:.2f}"
        )
    print("="*70 + "\n")

    return results
