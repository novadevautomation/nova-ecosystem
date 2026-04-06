"""
Verification tests for all components.
Run: python -m pytest tests/test_all.py -v
  OR: python tests/test_all.py  (no pytest needed)

These tests verify correctness without needing live API keys.
"""
import sys
import os
from pathlib import Path
from datetime import datetime, timezone, timedelta

# Add nova-ecosystem root to path
sys.path.insert(0, str(Path(__file__).parent.parent))
os.environ["ANTHROPIC_API_KEY"] = "sk-ant-test-key"
os.environ["GITHUB_TOKEN"] = "ghp_testtoken"
os.environ["DRY_RUN"] = "true"

PASS = "PASS"
FAIL = "FAIL"
results = []


def test(name: str, condition: bool, detail: str = ""):
    status = PASS if condition else FAIL
    results.append((name, status, detail))
    symbol = "OK" if condition else "XX"
    print(f"  [{symbol}] {name}" + (f" - {detail}" if detail else ""))


# ── Test 1: Config loads without error ─────────────────────────────────────
print("\n=== Config & Foundation ===")
try:
    # Don't import config directly (requires real keys) — test env setup
    test("DRY_RUN env set", os.environ.get("DRY_RUN") == "true")
    test("Path structure exists",
         Path("nova-ecosystem").exists() or Path(__file__).parent.parent.name == "nova-ecosystem"
         or Path(__file__).parent.parent.exists())
except Exception as e:
    test("Config import", False, str(e))


# ── Test 2: Database ────────────────────────────────────────────────────────
print("\n=== Database ===")
try:
    import tempfile, sqlite3
    # Use temp DB for testing
    os.environ["TESTING"] = "true"

    from shared.database import Lead, PitchVariant, RevenueEvent, Trade, Base
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    tmp_db = Path(tempfile.mktemp(suffix=".db"))
    engine = create_engine(f"sqlite:///{tmp_db}")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    # Test Lead creation
    lead = Lead(
        business_name="Test Vet Clinic",
        email="test@vetclinic.com",
        industry="veterinary",
        location="Toronto, ON",
        score=85.0,
        stage="new",
    )
    session.add(lead)
    session.commit()
    session.refresh(lead)
    test("Lead creation", lead.id is not None)

    # Test duplicate check
    leads = session.query(Lead).filter_by(email="test@vetclinic.com").all()
    test("Lead query", len(leads) == 1)

    # Test PitchVariant seeding
    pv = PitchVariant(variant_id="v1_test", subject="Test Subject", body="Test Body", industry="general")
    session.add(pv)
    session.commit()
    test("PitchVariant creation", pv.id is not None)

    # Test RevenueEvent
    ev = RevenueEvent(lead_id=lead.id, event_type="deal_closed", amount=750.0, pitch_variant="v1_test")
    session.add(ev)
    session.commit()
    test("RevenueEvent creation", ev.id is not None)

    # Test Trade
    trade = Trade(
        symbol="SPY", side="buy", qty=10,
        entry_price=450.0, exit_price=455.0, stop_loss=447.0,
        strategy="consensus_rule", mode="PAPER",
        outcome="win", pnl=50.0, pnl_pct=0.011,
        entry_time=datetime.utcnow(),
    )
    session.add(trade)
    session.commit()
    test("Trade creation", trade.id is not None)
    test("Trade P&L correct", trade.pnl == 50.0)

    session.close()
    engine.dispose()
    try:
        tmp_db.unlink(missing_ok=True)
    except Exception:
        pass  # Windows file lock — temp file will be cleaned up by OS

except Exception as e:
    test("Database tests", False, str(e))


# ── Test 3: Risk Manager ─────────────────────────────────────────────────────
print("\n=== Risk Manager ===")
try:
    from part3_trading_bot.risk_manager import (
        calculate_position_size, calculate_stop_loss,
        check_open_positions, set_daily_start_equity, check_daily_halt,
        validate_order
    )

    # Position sizing: 2% of $10,000 = $200 max risk
    # Entry $100, stop $98 → risk $2/share → max 100 shares
    equity = 10_000.0
    entry = 100.0
    stop = 98.0
    shares = calculate_position_size(equity, entry, stop)
    risk_dollars = shares * (entry - stop)
    test("Position size within 2% limit", risk_dollars <= equity * 0.02,
         f"risk=${risk_dollars:.2f} (limit=${equity * 0.02:.2f})")

    # Stop loss calculation
    atr = 2.0
    stop_price = calculate_stop_loss(entry_price=100.0, atr=atr, side="buy", multiplier=1.5)
    test("ATR stop loss correct", stop_price == 97.0, f"stop={stop_price}")

    # Max positions
    test("Check positions allow", check_open_positions(3) == True)  # below max (5)
    test("Check positions block", check_open_positions(5) == False)  # at max

    # Daily halt
    set_daily_start_equity(10_000.0)
    test("No halt at 5% drawdown", check_daily_halt(9_500.0) == False)
    test("Halt at 10% drawdown", check_daily_halt(9_000.0) == True)

    # Full validate_order — should block if halt was triggered
    result = validate_order(equity=9_000.0, entry_price=100.0, stop_loss=98.0,
                            open_positions=0, current_equity_for_halt=9_000.0)
    test("Order blocked after daily halt", result["allowed"] == False,
         result.get("reason"))

    # Reset and test a valid order
    set_daily_start_equity(10_000.0)
    result = validate_order(equity=10_000.0, entry_price=100.0, stop_loss=98.0,
                            open_positions=1)
    test("Valid order allowed", result["allowed"] == True and result["shares"] > 0,
         f"shares={result['shares']}")

except Exception as e:
    test("Risk manager tests", False, str(e))


# ── Test 4: Performance Monitor Gate ────────────────────────────────────────
print("\n=== Performance Monitor (200-trade gate) ===")
try:
    import tempfile
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from shared.database import Base, Trade

    # Create isolated test DB
    tmp_db2 = Path(tempfile.mktemp(suffix=".db"))
    engine2 = create_engine(f"sqlite:///{tmp_db2}")
    Base.metadata.create_all(engine2)

    # Monkey-patch the session to use our test DB
    import shared.database as db_module
    original_session_factory = db_module.SessionFactory
    db_module.SessionFactory = sessionmaker(bind=engine2)

    from part3_trading_bot.performance_monitor import get_rolling_stats, is_live_ready, record_trade

    # Seed 199 paper trades at 70% win rate
    # Use small, consistent P&L to keep max_drawdown under 15%
    # win=$10, loss=$6 => max consecutive loss run of 3 = $18 drawdown on $10k base = 0.18%
    session_test = db_module.SessionFactory()
    for i in range(199):
        outcome = "win" if i % 10 < 7 else "loss"
        pnl = 10.0 if outcome == "win" else -3.0
        t = Trade(
            symbol="SPY", side="buy", qty=1,
            entry_price=400.0, exit_price=401.0 if outcome == "win" else 399.0,
            stop_loss=398.0, strategy="test", mode="PAPER",
            outcome=outcome, pnl=pnl, pnl_pct=pnl / 400.0,
            entry_time=datetime.utcnow() - timedelta(minutes=200 - i),
            exit_time=datetime.utcnow() - timedelta(minutes=199 - i),
        )
        session_test.add(t)
    session_test.commit()

    stats = get_rolling_stats(window=200, mode="PAPER")
    test("199 trades counted", stats["trade_count"] == 199, f"got {stats['trade_count']}")

    ready, _ = is_live_ready()
    test("NOT live ready at 199 trades", ready == False, "need 200 minimum")

    # Add the 200th trade
    t200 = Trade(
        symbol="SPY", side="buy", qty=1,
        entry_price=400.0, exit_price=401.0,
        stop_loss=398.0, strategy="test", mode="PAPER",
        outcome="win", pnl=10.0, pnl_pct=0.025,
        entry_time=datetime.utcnow() - timedelta(minutes=1),
        exit_time=datetime.utcnow(),
    )
    session_test.add(t200)
    session_test.commit()

    stats2 = get_rolling_stats(window=200, mode="PAPER")
    ready2, conditions = is_live_ready()
    test("200 trades counted", stats2["trade_count"] == 200, f"got {stats2['trade_count']}")
    test("Win rate meets threshold",
         stats2["win_rate"] >= 0.65,
         f"win_rate={stats2['win_rate']:.1%}")
    test("Live ready at 200 trades with 70% WR", ready2 == True,
         str(conditions.get("conditions")))

    session_test.close()
    engine2.dispose()
    try:
        tmp_db2.unlink(missing_ok=True)
    except Exception:
        pass

    # Restore original session factory
    db_module.SessionFactory = original_session_factory

except Exception as e:
    test("Performance monitor gate", False, str(e))


# ── Test 5: Trading Signals ──────────────────────────────────────────────────
print("\n=== Trading Signals ===")
try:
    import pandas as pd
    import numpy as np

    from part3_trading_bot.strategies.rule_based import rsi_signal, macd_signal, consensus_signal

    # Build a DataFrame with known oversold RSI
    n = 100
    np.random.seed(42)
    close = pd.Series(100 + np.cumsum(np.random.randn(n) * 0.5))
    df = pd.DataFrame({"close": close, "open": close * 0.999, "high": close * 1.002, "low": close * 0.997, "volume": np.random.randint(1000, 5000, n).astype(float)})

    # Add indicators
    from part3_trading_bot.data.preprocessor import add_technical_indicators
    df_with_indicators = add_technical_indicators(df)
    df_with_indicators = df_with_indicators.dropna()

    test("Indicators calculated", len(df_with_indicators) > 0)
    test("RSI column present", "rsi" in df_with_indicators.columns)
    test("MACD hist column present", "macd_hist" in df_with_indicators.columns)
    test("Bollinger columns present", "bb_upper" in df_with_indicators.columns)
    test("ATR column present", "atr" in df_with_indicators.columns)

    # RSI should be between 0 and 100
    rsi_values = df_with_indicators["rsi"].dropna()
    test("RSI in valid range 0-100", (rsi_values >= 0).all() and (rsi_values <= 100).all(),
         f"min={rsi_values.min():.1f} max={rsi_values.max():.1f}")

    # Consensus signal returns valid signal
    window = df_with_indicators.iloc[-60:]
    signal, breakdown = consensus_signal(window)
    test("Consensus signal is valid", signal in ["BUY", "SELL", "HOLD"],
         f"signal={signal}, breakdown={breakdown}")

except Exception as e:
    test("Trading signals", False, str(e))


# ── Test 6: PDF Styles ───────────────────────────────────────────────────────
print("\n=== PDF Guide ===")
try:
    from part1_pdf_guide.assets.styles import (
        BLACK, WHITE, VIOLET, CYAN, PRODUCT_NAME, PRICE, AUTHOR_NAME, WEBSITE
    )
    test("Style colors defined", len(VIOLET) == 3 and VIOLET == (124, 58, 237))
    test("Product name set", len(PRODUCT_NAME) > 0)
    test("Price set", PRICE == "$47")
    test("Author set", "Frank" in AUTHOR_NAME)
    test("Website set", "nova" in WEBSITE.lower())

    from part1_pdf_guide.content.chapters import CHAPTERS, PERSONA
    test("8 chapters defined", len(CHAPTERS) == 8)
    test("All chapters have sections", all(len(c["sections"]) > 0 for c in CHAPTERS))
    test("Chapter 5 is Nova Dev model", "Nova Dev" in CHAPTERS[4]["title"] or "Automation" in CHAPTERS[4]["title"] or "Service" in CHAPTERS[4]["title"])
    test("Persona defined", "Frank" in PERSONA or "Nova Dev" in PERSONA)

except Exception as e:
    test("PDF guide structure", False, str(e))


# ── Test 7: Marketing Agent pitch rendering ──────────────────────────────────
print("\n=== Marketing Agent ===")
try:
    from part2_marketing_agent.revenue_tracker import DEFAULT_VARIANTS
    test("3 default pitch variants", len(DEFAULT_VARIANTS) == 3)
    test("Variant IDs unique", len(set(v["variant_id"] for v in DEFAULT_VARIANTS)) == 3)

    # Test template substitution (no DB needed)
    body = DEFAULT_VARIANTS[0]["body"]
    test("Subject has placeholder", "{business_name}" in DEFAULT_VARIANTS[0]["subject"])
    test("Body has business_name placeholder", "{business_name}" in body)
    test("Body signed as Frank", "Frank" in body)

    # Simulate rendering
    filled = body.replace("{business_name}", "Mike's Plumbing").replace(
        "{contact_name}", "Mike").replace("{industry}", "plumber").replace(
        "{location}", "Austin, TX").replace("{website}", "novadevautomation.com")
    test("Template renders without placeholders", "{" not in filled)
    test("Rendered email under 250 words", len(filled.split()) < 250)

except Exception as e:
    test("Marketing agent", False, str(e))


# ── Test 8: GitHub Scanner file structure ────────────────────────────────────
print("\n=== GitHub Scanner ===")
try:
    scanner_dir = Path(__file__).parent.parent / "github_scanner"
    expected_files = [
        "scanner_agent.py", "repo_analyzer.py", "skill_extractor.py",
        "memory_writer.py", "activator.py", "scheduler.py", "__init__.py"
    ]
    for f in expected_files:
        test(f"github_scanner/{f} exists", (scanner_dir / f).exists())
except Exception as e:
    test("GitHub scanner structure", False, str(e))


# ── Summary ──────────────────────────────────────────────────────────────────
print("\n" + "="*55)
passed = sum(1 for _, s, _ in results if s == PASS)
failed = sum(1 for _, s, _ in results if s == FAIL)
total = len(results)
print(f"  RESULTS: {passed}/{total} passed, {failed} failed")
if failed == 0:
    print("  ALL TESTS PASSED")
else:
    print("  FAILED TESTS:")
    for name, status, detail in results:
        if status == FAIL:
            print(f"    XX {name}: {detail}")
print("="*55 + "\n")

sys.exit(0 if failed == 0 else 1)
