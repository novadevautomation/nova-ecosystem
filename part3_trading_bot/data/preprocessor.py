"""
Preprocessor — feature engineering for the ML trading strategy.
Adds technical indicators and derived features to OHLCV DataFrames.
"""
import pandas as pd
import numpy as np
from shared.logger import get_logger

log = get_logger("preprocessor")


def add_technical_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add RSI, MACD, Bollinger Bands, ATR, and volume ratio to the DataFrame.
    Requires ta library: pip install ta
    """
    try:
        import ta
    except ImportError:
        raise ImportError("ta not installed. Run: pip install ta")

    df = df.copy()
    close = df["close"]
    high = df["high"]
    low = df["low"]
    volume = df["volume"]

    # ── RSI ────────────────────────────────────────────────────────────────
    df["rsi"] = ta.momentum.RSIIndicator(close=close, window=14).rsi()

    # ── MACD ───────────────────────────────────────────────────────────────
    macd = ta.trend.MACD(close=close, window_slow=26, window_fast=12, window_sign=9)
    df["macd"] = macd.macd()
    df["macd_signal"] = macd.macd_signal()
    df["macd_hist"] = macd.macd_diff()

    # ── Bollinger Bands ────────────────────────────────────────────────────
    bb = ta.volatility.BollingerBands(close=close, window=20, window_dev=2)
    df["bb_upper"] = bb.bollinger_hband()
    df["bb_lower"] = bb.bollinger_lband()
    df["bb_mid"] = bb.bollinger_mavg()
    df["bb_width"] = (df["bb_upper"] - df["bb_lower"]) / df["bb_mid"]
    df["bb_pct"] = bb.bollinger_pband()  # % position within bands (0=lower, 1=upper)

    # ── ATR (for stop-loss calculation) ───────────────────────────────────
    df["atr"] = ta.volatility.AverageTrueRange(high=high, low=low, close=close, window=14).average_true_range()

    # ── Moving Averages ────────────────────────────────────────────────────
    df["sma_20"] = ta.trend.SMAIndicator(close=close, window=20).sma_indicator()
    df["sma_50"] = ta.trend.SMAIndicator(close=close, window=50).sma_indicator()
    df["ema_9"] = ta.trend.EMAIndicator(close=close, window=9).ema_indicator()

    # ── Price position relative to SMAs ────────────────────────────────────
    df["price_vs_sma20"] = close / df["sma_20"] - 1
    df["price_vs_sma50"] = close / df["sma_50"] - 1
    df["sma20_vs_sma50"] = df["sma_20"] / df["sma_50"] - 1

    # ── Volume ratio (current vs 20-bar average) ───────────────────────────
    df["volume_ratio"] = volume / volume.rolling(20).mean()

    # ── Returns ────────────────────────────────────────────────────────────
    df["return_1"] = close.pct_change(1)
    df["return_3"] = close.pct_change(3)
    df["return_5"] = close.pct_change(5)

    # ── Time features ──────────────────────────────────────────────────────
    if hasattr(df.index, 'hour'):
        df["hour"] = df.index.hour
        df["day_of_week"] = df.index.dayofweek  # 0=Mon, 4=Fri

    return df


def add_labels(df: pd.DataFrame, forward_bars: int = 4, threshold: float = 0.005) -> pd.DataFrame:
    """
    Add classification label: 1 if price goes up by >=threshold in next N bars, else 0.
    Used as the training target for the ML strategy.
    """
    df = df.copy()
    future_return = df["close"].pct_change(forward_bars).shift(-forward_bars)
    df["label"] = (future_return >= threshold).astype(int)
    df["future_return"] = future_return
    return df


def get_feature_columns() -> list[str]:
    """Return the list of feature columns used by the ML model."""
    return [
        "rsi",
        "macd_hist",
        "bb_width",
        "bb_pct",
        "price_vs_sma20",
        "price_vs_sma50",
        "sma20_vs_sma50",
        "volume_ratio",
        "return_1",
        "return_3",
        "return_5",
        "hour",
        "day_of_week",
    ]


def prepare_ml_dataset(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """
    Full pipeline: add indicators → add labels → drop NaN → return X, y.
    """
    df = add_technical_indicators(df)
    df = add_labels(df)
    df = df.dropna()

    features = get_feature_columns()
    available_features = [f for f in features if f in df.columns]
    X = df[available_features]
    y = df["label"]

    log.info(f"ML dataset prepared: {len(X)} rows, {len(available_features)} features, {y.mean():.1%} positive labels")
    return X, y
