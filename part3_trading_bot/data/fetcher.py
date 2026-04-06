"""
Data Fetcher — pulls OHLCV data from Alpaca Markets API.
Supports paper trading account (free).
"""
import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
from config.settings import ALPACA_API_KEY, ALPACA_SECRET_KEY, ALPACA_BASE_URL
from shared.logger import get_logger

log = get_logger("fetcher")

# Default trading universe — liquid ETFs for diversified paper trading
DEFAULT_SYMBOLS = ["SPY", "QQQ", "IWM", "GLD", "TLT", "AAPL", "MSFT", "NVDA"]

_DATA_CACHE = Path(__file__).parent.parent.parent / "data" / "ohlcv_cache"
_DATA_CACHE.mkdir(parents=True, exist_ok=True)


def get_alpaca_client():
    """Return Alpaca REST client. Lazy import to keep it optional."""
    try:
        import alpaca_trade_api as tradeapi
        return tradeapi.REST(
            key_id=ALPACA_API_KEY,
            secret_key=ALPACA_SECRET_KEY,
            base_url=ALPACA_BASE_URL,
        )
    except ImportError:
        raise ImportError("alpaca-trade-api not installed. Run: pip install alpaca-trade-api")


def fetch_bars(
    symbol: str,
    timeframe: str = "5Min",  # 1Min, 5Min, 15Min, 1D
    start: str = None,
    end: str = None,
    days_back: int = 60,
    use_cache: bool = True,
) -> pd.DataFrame:
    """
    Fetch OHLCV bars for a symbol from Alpaca.
    Returns DataFrame with columns: open, high, low, close, volume, vwap
    Index: DatetimeTzAware UTC
    """
    if end is None:
        end = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if start is None:
        start = (datetime.now(timezone.utc) - timedelta(days=days_back)).strftime("%Y-%m-%d")

    cache_key = f"{symbol}_{timeframe}_{start}_{end}"
    cache_path = _DATA_CACHE / f"{cache_key}.parquet"

    if use_cache and cache_path.exists():
        log.debug(f"Cache hit: {cache_key}")
        return pd.read_parquet(cache_path)

    log.info(f"Fetching {symbol} {timeframe} from {start} to {end}")

    if not ALPACA_API_KEY:
        log.warning("No Alpaca API key — returning empty DataFrame")
        return pd.DataFrame()

    try:
        api = get_alpaca_client()
        bars = api.get_bars(
            symbol,
            timeframe,
            start=start,
            end=end,
            adjustment="raw",
            feed="iex",  # free data feed
        ).df

        if bars.empty:
            log.warning(f"No data returned for {symbol}")
            return pd.DataFrame()

        # Normalize column names
        bars.columns = [c.lower() for c in bars.columns]
        bars.index = pd.to_datetime(bars.index, utc=True)
        bars = bars[["open", "high", "low", "close", "volume", "vwap"]].copy()
        bars = bars.dropna()

        # Validate data integrity
        assert (bars["high"] >= bars["low"]).all(), "Data integrity error: high < low"
        assert (bars["high"] >= bars["open"]).all(), "Data integrity error: high < open"
        assert (bars["high"] >= bars["close"]).all(), "Data integrity error: high < close"

        log.info(f"Fetched {len(bars)} bars for {symbol}")

        if use_cache:
            bars.to_parquet(cache_path)

        return bars

    except AssertionError as e:
        log.error(f"Data integrity check failed for {symbol}: {e}")
        return pd.DataFrame()
    except Exception as e:
        log.error(f"Fetch failed for {symbol}: {e}")
        return pd.DataFrame()


def fetch_multiple(
    symbols: list[str] = DEFAULT_SYMBOLS,
    timeframe: str = "5Min",
    days_back: int = 60,
) -> dict[str, pd.DataFrame]:
    """Fetch bars for multiple symbols. Returns dict of symbol → DataFrame."""
    results = {}
    for symbol in symbols:
        df = fetch_bars(symbol, timeframe=timeframe, days_back=days_back)
        if not df.empty:
            results[symbol] = df
        time.sleep(0.3)  # gentle rate limiting
    log.info(f"Fetched {len(results)}/{len(symbols)} symbols successfully")
    return results


def get_latest_bar(symbol: str) -> dict | None:
    """Get the most recent bar for a symbol (for live/paper trading)."""
    try:
        api = get_alpaca_client()
        bar = api.get_latest_bar(symbol)
        return {
            "symbol": symbol,
            "open": bar.o,
            "high": bar.h,
            "low": bar.l,
            "close": bar.c,
            "volume": bar.v,
            "timestamp": bar.t,
        }
    except Exception as e:
        log.error(f"Failed to get latest bar for {symbol}: {e}")
        return None


def get_account_info() -> dict:
    """Get Alpaca account balance and status."""
    try:
        api = get_alpaca_client()
        account = api.get_account()
        return {
            "equity": float(account.equity),
            "cash": float(account.cash),
            "buying_power": float(account.buying_power),
            "portfolio_value": float(account.portfolio_value),
            "status": account.status,
            "trading_blocked": account.trading_blocked,
        }
    except Exception as e:
        log.error(f"Failed to get account info: {e}")
        return {}
