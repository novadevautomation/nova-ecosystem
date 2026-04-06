"""
Trading Bot Runner — the main entry point.
Runs the full trading loop in PAPER or LIVE mode.
LIVE mode is BLOCKED until is_live_ready() returns True.

Run: python -m part3_trading_bot.bot_runner
"""
import sys
import time
from datetime import datetime, timezone
from config.settings import TRADING_MODE, ALPACA_API_KEY
from part3_trading_bot.data.fetcher import fetch_bars, get_account_info, get_latest_bar, DEFAULT_SYMBOLS
from part3_trading_bot.data.preprocessor import add_technical_indicators
from part3_trading_bot.strategies.rule_based import consensus_signal
from part3_trading_bot.strategies.ml_strategy import predict as ml_predict, load_model, is_model_fresh
from part3_trading_bot.risk_manager import (
    validate_order, calculate_stop_loss, set_daily_start_equity
)
from part3_trading_bot.performance_monitor import record_trade, is_live_ready, print_report
from shared.logger import get_logger

log = get_logger("bot_runner")

TRADING_SYMBOLS = DEFAULT_SYMBOLS[:5]  # SPY, QQQ, IWM, GLD, TLT
LOOP_INTERVAL_SECONDS = 300  # 5 minutes
BARS_LOOKBACK = 200  # bars for indicator calculation

# In-memory open positions: {symbol: {entry_price, stop_loss, qty, entry_time, strategy}}
_open_positions: dict = {}


def get_open_position_count() -> int:
    return len(_open_positions)


def should_exit(symbol: str, current_price: float) -> bool:
    """Check if an open position should be exited."""
    if symbol not in _open_positions:
        return False
    pos = _open_positions[symbol]
    # Stop loss hit
    if current_price <= pos["stop_loss"]:
        log.info(f"STOP LOSS hit: {symbol} @ {current_price:.4f} (stop={pos['stop_loss']:.4f})")
        return True
    # Take profit: 2x risk (2:1 reward-to-risk)
    risk = pos["entry_price"] - pos["stop_loss"]
    take_profit = pos["entry_price"] + (2 * risk)
    if current_price >= take_profit:
        log.info(f"TAKE PROFIT hit: {symbol} @ {current_price:.4f} (target={take_profit:.4f})")
        return True
    return False


def submit_order(symbol: str, side: str, qty: int, mode: str) -> bool:
    """Submit order to Alpaca. In DRY_RUN/PAPER mode, just log it."""
    from config.settings import DRY_RUN
    if DRY_RUN or mode == "PAPER":
        log.info(f"[{mode}] ORDER: {side.upper()} {qty} {symbol}")
        return True

    # LIVE mode — real order submission
    try:
        from part3_trading_bot.data.fetcher import get_alpaca_client
        api = get_alpaca_client()
        order = api.submit_order(
            symbol=symbol,
            qty=qty,
            side=side,
            type="market",
            time_in_force="gtc",
        )
        log.info(f"[LIVE] Order submitted: {order.id} | {side} {qty} {symbol}")
        return True
    except Exception as e:
        log.error(f"Order submission failed: {e}")
        return False


def trading_step(mode: str, ml_model=None, account_equity: float = 10000.0):
    """One iteration of the trading loop — check all symbols and act."""
    for symbol in TRADING_SYMBOLS:
        try:
            # Fetch recent bars
            df = fetch_bars(symbol, timeframe="5Min", days_back=5, use_cache=False)
            if df.empty or len(df) < 60:
                continue

            df = add_technical_indicators(df)
            df = df.dropna()
            if df.empty:
                continue

            current_price = df["close"].iloc[-1]
            atr = df["atr"].iloc[-1] if "atr" in df.columns and not df["atr"].isna().iloc[-1] else current_price * 0.01

            # === EXIT CHECK ===
            if symbol in _open_positions:
                if should_exit(symbol, current_price):
                    pos = _open_positions[symbol]
                    success = submit_order(symbol, "sell", pos["qty"], mode)
                    if success:
                        record_trade(
                            symbol=symbol,
                            side="buy",
                            qty=pos["qty"],
                            entry_price=pos["entry_price"],
                            exit_price=current_price,
                            stop_loss=pos["stop_loss"],
                            strategy=pos["strategy"],
                            mode=mode,
                            entry_time=pos["entry_time"],
                        )
                        del _open_positions[symbol]
                continue  # Don't enter a new trade on the same bar

            # === ENTRY CHECK ===
            # Rule-based signal
            rule_signal, breakdown = consensus_signal(df)

            # ML confirmation
            ml_signal, ml_confidence = ml_predict(df, model=ml_model)

            # Combined signal: rule must be BUY + ML must agree (or ML not available)
            if rule_signal == "BUY":
                if ml_model is None or ml_signal == "BUY":
                    strategy_name = "consensus_ml" if ml_model else "consensus_rule"

                    # Stop loss
                    stop_loss = calculate_stop_loss(current_price, atr, side="buy")

                    # Risk check
                    validation = validate_order(
                        equity=account_equity,
                        entry_price=current_price,
                        stop_loss=stop_loss,
                        open_positions=get_open_position_count(),
                        current_equity_for_halt=account_equity,
                    )

                    if validation["allowed"]:
                        shares = validation["shares"]
                        success = submit_order(symbol, "buy", shares, mode)
                        if success:
                            _open_positions[symbol] = {
                                "entry_price": current_price,
                                "stop_loss": stop_loss,
                                "qty": shares,
                                "entry_time": datetime.now(timezone.utc),
                                "strategy": strategy_name,
                            }
                            log.info(
                                f"ENTERED: {symbol} | price={current_price:.4f} | "
                                f"stop={stop_loss:.4f} | qty={shares} | "
                                f"ml_conf={ml_confidence:.2f}"
                            )
                    else:
                        log.debug(f"Order blocked for {symbol}: {validation['reason']}")

        except Exception as e:
            log.error(f"Error processing {symbol}: {e}")


def run(mode: str = None):
    """Main trading loop."""
    if mode is None:
        mode = TRADING_MODE

    log.info(f"=== Trading Bot Starting | Mode: {mode} ===")

    # Safety gate for LIVE mode
    if mode == "LIVE":
        ready, stats = is_live_ready()
        if not ready:
            log.error(
                f"LIVE mode BLOCKED. Requirements not met:\n"
                f"  Trades: {stats['trade_count']}/{200}\n"
                f"  Win rate: {stats['win_rate']:.1%}/65%\n"
                f"  Max drawdown: {stats['max_drawdown']:.1%}/15%"
            )
            log.error("Keep running in PAPER mode until requirements are met.")
            print_report()
            return
        log.warning("=== LIVE MODE ACTIVATED — real money at risk ===")

    # Check API credentials
    if not ALPACA_API_KEY:
        log.warning("No Alpaca API key — running in SIMULATION mode (no real data)")
        mode = "SIMULATION"

    # Load ML model
    ml_model = load_model()
    if ml_model:
        log.info("ML model loaded for enhanced signals")
        if not is_model_fresh():
            log.warning("ML model is stale (>7 days) — consider retraining")
    else:
        log.info("No ML model found — using rule-based signals only")

    # Get account info
    account = get_account_info()
    if account:
        equity = float(account.get("equity", 10000))
        set_daily_start_equity(equity)
        log.info(f"Account equity: ${equity:,.2f}")
    else:
        equity = 10000.0
        set_daily_start_equity(equity)
        log.info("Using default equity: $10,000 (paper)")

    print_report()

    log.info(f"Trading symbols: {TRADING_SYMBOLS}")
    log.info(f"Loop interval: {LOOP_INTERVAL_SECONDS}s")
    log.info("Press Ctrl+C to stop")

    iteration = 0
    while True:
        iteration += 1
        now = datetime.now(timezone.utc)

        # Only trade during market hours (9:30 AM - 4:00 PM ET = 14:30-21:00 UTC)
        hour_utc = now.hour
        if not (14 <= hour_utc < 21):
            log.debug(f"Market closed (UTC hour={hour_utc}) — waiting...")
            time.sleep(60)
            continue

        log.info(f"--- Trading iteration {iteration} | {now.strftime('%H:%M:%S')} UTC ---")

        try:
            # Refresh account equity
            acc = get_account_info()
            if acc:
                equity = float(acc.get("equity", equity))

            trading_step(mode=mode, ml_model=ml_model, account_equity=equity)

        except KeyboardInterrupt:
            log.info("Bot stopped by user")
            break
        except Exception as e:
            log.error(f"Trading step error: {e}")

        # Print report every 20 iterations
        if iteration % 20 == 0:
            print_report()

        time.sleep(LOOP_INTERVAL_SECONDS)


if __name__ == "__main__":
    run()
