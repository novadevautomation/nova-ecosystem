"""
Performance Monitor — THE gate between paper trading and live trading.
Tracks every trade outcome. is_live_ready() must return True before live mode is allowed.
"""
from datetime import datetime
from config.settings import REQUIRED_WIN_RATE, REQUIRED_TRADE_COUNT, MAX_ALLOWED_DRAWDOWN
from shared.database import get_session, Trade
from shared.logger import get_logger

log = get_logger("performance_monitor")


def record_trade(
    symbol: str,
    side: str,
    qty: int,
    entry_price: float,
    exit_price: float,
    stop_loss: float,
    strategy: str,
    mode: str,
    entry_time: datetime,
    exit_time: datetime = None,
    notes: str = "",
) -> Trade:
    """Record a completed trade in the database."""
    pnl = (exit_price - entry_price) * qty if side == "buy" else (entry_price - exit_price) * qty
    pnl_pct = (exit_price / entry_price - 1) if side == "buy" else (entry_price / exit_price - 1)
    outcome = "win" if pnl > 0 else "loss"

    session = get_session()
    trade = Trade(
        symbol=symbol,
        side=side,
        qty=qty,
        entry_price=entry_price,
        exit_price=exit_price,
        stop_loss=stop_loss,
        strategy=strategy,
        mode=mode,
        outcome=outcome,
        pnl=round(pnl, 2),
        pnl_pct=round(pnl_pct, 4),
        entry_time=entry_time,
        exit_time=exit_time or datetime.utcnow(),
        notes=notes,
        created_at=datetime.utcnow(),
    )
    session.add(trade)
    session.commit()
    session.refresh(trade)
    session.close()

    log.info(
        f"Trade recorded: {symbol} {side.upper()} {qty} | "
        f"P&L: ${pnl:.2f} ({pnl_pct:.1%}) | {outcome.upper()}"
    )
    return trade


def get_rolling_stats(window: int = 200, mode: str = "PAPER") -> dict:
    """
    Get stats for the last N completed trades.
    This is what is_live_ready() uses.
    """
    session = get_session()
    trades = (
        session.query(Trade)
        .filter(Trade.mode == mode)
        .filter(Trade.outcome.in_(["win", "loss"]))
        .order_by(Trade.exit_time.desc())
        .limit(window)
        .all()
    )
    session.close()

    if not trades:
        return {
            "trade_count": 0, "win_rate": 0.0, "avg_pnl": 0.0,
            "avg_rr": 0.0, "max_drawdown": 0.0, "consecutive_losses": 0,
        }

    wins = [t for t in trades if t.outcome == "win"]
    losses = [t for t in trades if t.outcome == "loss"]
    win_rate = len(wins) / len(trades)

    pnls = [t.pnl for t in trades]
    avg_pnl = sum(pnls) / len(pnls)

    # Max drawdown in this window
    cumulative = 0
    peak = 0
    max_dd = 0
    for pnl in reversed(pnls):  # oldest first
        cumulative += pnl
        if cumulative > peak:
            peak = cumulative
        dd = (peak - cumulative) / max(abs(peak), 1)
        max_dd = max(max_dd, dd)

    # Consecutive losses (current streak)
    consecutive_losses = 0
    for t in trades:  # already sorted newest first
        if t.outcome == "loss":
            consecutive_losses += 1
        else:
            break

    # Average reward-to-risk
    avg_win = sum(t.pnl for t in wins) / len(wins) if wins else 0
    avg_loss = abs(sum(t.pnl for t in losses) / len(losses)) if losses else 1
    avg_rr = avg_win / max(avg_loss, 0.01)

    return {
        "trade_count": len(trades),
        "win_rate": round(win_rate, 4),
        "avg_pnl": round(avg_pnl, 2),
        "avg_rr": round(avg_rr, 3),
        "max_drawdown": round(max_dd, 4),
        "consecutive_losses": consecutive_losses,
        "total_pnl": round(sum(pnls), 2),
    }


def is_live_ready() -> tuple[bool, dict]:
    """
    THE live-trading gate.
    Returns (ready: bool, stats: dict).
    ready=True ONLY when ALL three conditions are met:
      1. trade_count >= REQUIRED_TRADE_COUNT (200)
      2. win_rate >= REQUIRED_WIN_RATE (65%)
      3. max_drawdown < MAX_ALLOWED_DRAWDOWN (15%)
    """
    stats = get_rolling_stats(window=REQUIRED_TRADE_COUNT, mode="PAPER")

    conditions = {
        "enough_trades": stats["trade_count"] >= REQUIRED_TRADE_COUNT,
        "win_rate_ok": stats["win_rate"] >= REQUIRED_WIN_RATE,
        "drawdown_ok": stats["max_drawdown"] < MAX_ALLOWED_DRAWDOWN,
    }

    ready = all(conditions.values())

    log.info(
        f"Live readiness check: ready={ready} | "
        f"trades={stats['trade_count']}/{REQUIRED_TRADE_COUNT} | "
        f"win_rate={stats['win_rate']:.1%}/{REQUIRED_WIN_RATE:.0%} | "
        f"drawdown={stats['max_drawdown']:.1%}/{MAX_ALLOWED_DRAWDOWN:.0%}"
    )

    if ready:
        log.warning("=== LIVE TRADING GATE PASSED — review carefully before switching ===")

    return ready, {**stats, "conditions": conditions}


def print_report() -> None:
    """Print a human-readable performance report."""
    stats = get_rolling_stats()
    ready, _ = is_live_ready()

    print("\n" + "="*55)
    print("  TRADING BOT PERFORMANCE REPORT")
    print("="*55)
    print(f"  Trades (last 200):    {stats['trade_count']}")
    print(f"  Win Rate:             {stats['win_rate']:.1%}  (need ≥{REQUIRED_WIN_RATE:.0%})")
    print(f"  Avg P&L per trade:    ${stats['avg_pnl']:.2f}")
    print(f"  Avg Reward/Risk:      {stats['avg_rr']:.2f}x")
    print(f"  Max Drawdown:         {stats['max_drawdown']:.1%}  (limit <{MAX_ALLOWED_DRAWDOWN:.0%})")
    print(f"  Consecutive losses:   {stats['consecutive_losses']}")
    print(f"  Total P&L:            ${stats['total_pnl']:.2f}")
    print(f"\n  LIVE READY:           {'YES ✓' if ready else 'NO — keep paper trading'}")
    print("="*55 + "\n")
