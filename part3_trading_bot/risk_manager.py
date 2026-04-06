"""
Risk Manager — enforces hard position and drawdown limits.
Called before EVERY order submission.
"""
from config.settings import (
    MAX_RISK_PER_TRADE, MAX_DAILY_DRAWDOWN, MAX_OPEN_POSITIONS
)
from shared.logger import get_logger

log = get_logger("risk_manager")

_DAILY_START_EQUITY: float = 0.0
_HALTED_TODAY: bool = False


def set_daily_start_equity(equity: float):
    """Call at the start of each trading day."""
    global _DAILY_START_EQUITY, _HALTED_TODAY
    _DAILY_START_EQUITY = equity
    _HALTED_TODAY = False
    log.info(f"Daily equity baseline set: ${equity:,.2f}")


def check_daily_halt(current_equity: float) -> bool:
    """
    Returns True (HALT) if daily drawdown exceeds MAX_DAILY_DRAWDOWN.
    Stops all trading for the rest of the day.
    """
    global _HALTED_TODAY
    if _HALTED_TODAY:
        return True
    if _DAILY_START_EQUITY <= 0:
        return False

    drawdown = (_DAILY_START_EQUITY - current_equity) / _DAILY_START_EQUITY
    if drawdown >= MAX_DAILY_DRAWDOWN:
        _HALTED_TODAY = True
        log.warning(
            f"DAILY HALT triggered: drawdown={drawdown:.1%} >= limit={MAX_DAILY_DRAWDOWN:.1%}"
        )
        return True
    return False


def calculate_position_size(
    equity: float,
    entry_price: float,
    stop_loss: float,
) -> int:
    """
    Kelly-fraction-inspired position sizing.
    Risk exactly MAX_RISK_PER_TRADE of equity on this trade.
    Returns number of shares (integer).
    """
    if stop_loss >= entry_price:
        log.warning("Stop loss >= entry price — defaulting to 1 share")
        return 1

    risk_per_share = abs(entry_price - stop_loss)
    max_dollar_risk = equity * MAX_RISK_PER_TRADE
    shares = max_dollar_risk / risk_per_share

    # Floor to whole shares, minimum 1
    shares = max(1, int(shares))

    # Also cap to not exceed 20% of equity in one position
    max_shares_by_value = int((equity * 0.20) / entry_price)
    shares = min(shares, max(1, max_shares_by_value))

    log.debug(
        f"Position size: {shares} shares | "
        f"entry={entry_price:.2f} | stop={stop_loss:.2f} | "
        f"risk=${shares * risk_per_share:.2f} ({shares * risk_per_share / equity:.1%})"
    )
    return shares


def calculate_stop_loss(entry_price: float, atr: float, side: str = "buy", multiplier: float = 1.5) -> float:
    """
    ATR-based stop loss.
    For buy: entry - 1.5 * ATR
    For sell/short: entry + 1.5 * ATR
    """
    if side.lower() == "buy":
        stop = entry_price - multiplier * atr
    else:
        stop = entry_price + multiplier * atr
    log.debug(f"Stop loss: {stop:.4f} (entry={entry_price:.4f}, ATR={atr:.4f})")
    return round(stop, 4)


def check_open_positions(open_positions: int) -> bool:
    """
    Returns True (ALLOW) if we can open another position.
    False if at the limit.
    """
    if open_positions >= MAX_OPEN_POSITIONS:
        log.warning(f"Max open positions reached ({open_positions}/{MAX_OPEN_POSITIONS})")
        return False
    return True


def validate_order(
    equity: float,
    entry_price: float,
    stop_loss: float,
    open_positions: int,
    current_equity_for_halt: float = None,
) -> dict:
    """
    Full pre-order validation. Returns:
    {"allowed": bool, "shares": int, "reason": str}
    """
    if current_equity_for_halt is None:
        current_equity_for_halt = equity

    # Check 1: Daily halt
    if check_daily_halt(current_equity_for_halt):
        return {"allowed": False, "shares": 0, "reason": "Daily halt triggered"}

    # Check 2: Max positions
    if not check_open_positions(open_positions):
        return {"allowed": False, "shares": 0, "reason": f"Max positions ({MAX_OPEN_POSITIONS}) reached"}

    # Check 3: Position size
    shares = calculate_position_size(equity, entry_price, stop_loss)
    if shares < 1:
        return {"allowed": False, "shares": 0, "reason": "Position size too small"}

    return {"allowed": True, "shares": shares, "reason": "OK"}
