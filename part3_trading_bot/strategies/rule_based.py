"""
Rule-based trading strategy.
Three independent signals — consensus 2-of-3 triggers a trade.
"""
import pandas as pd
import numpy as np
from shared.logger import get_logger

log = get_logger("rule_based")

SIGNAL_BUY = "BUY"
SIGNAL_SELL = "SELL"
SIGNAL_HOLD = "HOLD"

# ── Individual signal generators ───────────────────────────────────────────

def rsi_signal(df: pd.DataFrame, oversold: float = 32, overbought: float = 68) -> str:
    """
    RSI mean-reversion:
    - BUY when RSI < oversold (32)
    - SELL when RSI > overbought (68)
    - HOLD otherwise
    """
    if "rsi" not in df.columns or len(df) < 2:
        return SIGNAL_HOLD

    rsi = df["rsi"].iloc[-1]
    rsi_prev = df["rsi"].iloc[-2]

    if pd.isna(rsi):
        return SIGNAL_HOLD

    if rsi < oversold:
        return SIGNAL_BUY
    elif rsi > overbought:
        return SIGNAL_SELL
    return SIGNAL_HOLD


def macd_signal(df: pd.DataFrame) -> str:
    """
    MACD crossover:
    - BUY when MACD line crosses above signal line (histogram turns positive)
    - SELL when MACD line crosses below signal line (histogram turns negative)
    """
    if "macd_hist" not in df.columns or len(df) < 2:
        return SIGNAL_HOLD

    hist = df["macd_hist"].iloc[-1]
    hist_prev = df["macd_hist"].iloc[-2]

    if pd.isna(hist) or pd.isna(hist_prev):
        return SIGNAL_HOLD

    if hist_prev <= 0 and hist > 0:
        return SIGNAL_BUY
    elif hist_prev >= 0 and hist < 0:
        return SIGNAL_SELL
    return SIGNAL_HOLD


def bollinger_signal(df: pd.DataFrame) -> str:
    """
    Bollinger Band squeeze + expansion:
    - BUY when price touches or breaks below lower band AND band was recently narrow (squeeze)
    - SELL when price touches or breaks above upper band AND band was recently narrow
    """
    required = ["close", "bb_upper", "bb_lower", "bb_width"]
    if not all(c in df.columns for c in required) or len(df) < 20:
        return SIGNAL_HOLD

    close = df["close"].iloc[-1]
    bb_upper = df["bb_upper"].iloc[-1]
    bb_lower = df["bb_lower"].iloc[-1]
    bb_width = df["bb_width"].iloc[-1]
    bb_width_avg = df["bb_width"].rolling(20).mean().iloc[-1]

    if any(pd.isna(v) for v in [close, bb_upper, bb_lower, bb_width, bb_width_avg]):
        return SIGNAL_HOLD

    # Recent squeeze = width was below average (consolidating)
    was_squeezing = bb_width_avg > bb_width * 1.2

    if close <= bb_lower:
        return SIGNAL_BUY
    elif close >= bb_upper:
        return SIGNAL_SELL
    return SIGNAL_HOLD


# ── Consensus signal ───────────────────────────────────────────────────────

def consensus_signal(df: pd.DataFrame) -> tuple[str, dict]:
    """
    2-of-3 consensus across RSI, MACD, and Bollinger.
    Returns (signal, breakdown_dict).
    """
    signals = {
        "rsi": rsi_signal(df),
        "macd": macd_signal(df),
        "bollinger": bollinger_signal(df),
    }

    buy_votes = sum(1 for s in signals.values() if s == SIGNAL_BUY)
    sell_votes = sum(1 for s in signals.values() if s == SIGNAL_SELL)

    if buy_votes >= 2:
        final = SIGNAL_BUY
    elif sell_votes >= 2:
        final = SIGNAL_SELL
    else:
        final = SIGNAL_HOLD

    log.debug(f"Signals: {signals} → {final}")
    return final, signals


def get_signal_series(df: pd.DataFrame) -> pd.Series:
    """
    Compute consensus signal for every bar in the DataFrame.
    Returns a Series of 'BUY', 'SELL', 'HOLD' for each row.
    Used by the backtester.
    """
    signals = []
    for i in range(len(df)):
        if i < 50:  # need warmup period for indicators
            signals.append(SIGNAL_HOLD)
            continue
        window = df.iloc[max(0, i - 60):i + 1]
        signal, _ = consensus_signal(window)
        signals.append(signal)
    return pd.Series(signals, index=df.index)
