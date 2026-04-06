"""
Nova Dev Automation — Unified Dashboard
Shows MRR, lead pipeline, and trading P&L in one view.

Run: python -m dashboard.app
"""
from flask import Flask, render_template, jsonify
from part2_marketing_agent.revenue_tracker import summary as marketing_summary
from part3_trading_bot.performance_monitor import get_rolling_stats, is_live_ready
from shared.database import get_session, Trade, RevenueEvent
from datetime import datetime, timedelta
from shared.logger import get_logger

log = get_logger("dashboard")
app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/overview")
def overview():
    mkt = marketing_summary()
    trading_stats = get_rolling_stats()
    live_ready, _ = is_live_ready()

    return jsonify({
        "timestamp": datetime.utcnow().isoformat(),
        "marketing": {
            "mrr": mkt["mrr_last_30_days"],
            "leads": mkt["total_leads"],
            "replied": mkt["replied"],
            "closed": mkt["deals_closed"],
            "close_rate": mkt["lead_to_close_rate"],
        },
        "trading": {
            "trades": trading_stats["trade_count"],
            "win_rate": trading_stats["win_rate"],
            "total_pnl": trading_stats["total_pnl"],
            "max_drawdown": trading_stats["max_drawdown"],
            "live_ready": live_ready,
        },
    })


@app.route("/api/trades")
def recent_trades():
    session = get_session()
    trades = (
        session.query(Trade)
        .order_by(Trade.created_at.desc())
        .limit(50)
        .all()
    )
    data = [
        {
            "id": t.id, "symbol": t.symbol, "side": t.side,
            "qty": t.qty, "pnl": t.pnl, "pnl_pct": t.pnl_pct,
            "outcome": t.outcome, "mode": t.mode, "strategy": t.strategy,
            "exit_time": t.exit_time.isoformat() if t.exit_time else None,
        }
        for t in trades
    ]
    session.close()
    return jsonify(data)


@app.route("/api/revenue")
def revenue_events():
    session = get_session()
    events = (
        session.query(RevenueEvent)
        .order_by(RevenueEvent.created_at.desc())
        .limit(50)
        .all()
    )
    data = [
        {"id": e.id, "event_type": e.event_type, "amount": e.amount,
         "pitch_variant": e.pitch_variant, "created_at": e.created_at.isoformat()}
        for e in events
    ]
    session.close()
    return jsonify(data)


if __name__ == "__main__":
    app.run(debug=True, port=5050, host="0.0.0.0")
