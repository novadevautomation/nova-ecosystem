"""
Revenue Tracker — logs and queries all revenue events.
Single source of truth for MRR, win rates, and pitch performance.
"""
from datetime import datetime, timedelta
from shared.database import get_session, Lead, PitchVariant, RevenueEvent
from shared.logger import get_logger

log = get_logger("revenue_tracker")

# ── Default pitch variants (seeded from FrankBusinessBrain.md) ────────────
DEFAULT_VARIANTS = [
    {
        "variant_id": "v1_missed_leads",
        "subject": "Quick question about {business_name}'s after-hours calls",
        "body": (
            "Hi {contact_name},\n\n"
            "I noticed {business_name} doesn't have a 24/7 response system. "
            "For most {industry} businesses, that means losing 30-40% of new inquiries "
            "that come in after hours.\n\n"
            "We build AI-powered response systems for local businesses — "
            "your calls and website visits get answered instantly, even at 2am.\n\n"
            "Worth a quick 15-min chat? I'll show you exactly what we'd set up for {business_name}.\n\n"
            "— Frank Gerv\nNova Dev Automation\n{website}"
        ),
        "industry": "general",
    },
    {
        "variant_id": "v2_save_time",
        "subject": "Save 5 hours/week at {business_name} (without hiring)",
        "body": (
            "Hi {contact_name},\n\n"
            "Running a {industry} business means a lot of repetitive tasks — "
            "booking appointments, answering the same questions, chasing follow-ups.\n\n"
            "We set up AI automation for businesses like yours that handles all of that automatically. "
            "Most clients save 5-10 hours per week in the first month.\n\n"
            "Happy to do a free 15-min audit of what we could automate at {business_name}?\n\n"
            "— Frank Gerv\nNova Dev Automation\n{website}"
        ),
        "industry": "general",
    },
    {
        "variant_id": "v3_competitor_angle",
        "subject": "Your competitors are using AI — here's how",
        "body": (
            "Hi {contact_name},\n\n"
            "More {industry} businesses in {location} are starting to use AI to respond to "
            "leads instantly and automate their customer follow-ups.\n\n"
            "If you're not doing this yet, you're likely losing clients to those who are.\n\n"
            "I'd love to show you what's working. Free 15-min call — no pressure, just ideas.\n\n"
            "— Frank Gerv\nNova Dev Automation\n{website}"
        ),
        "industry": "general",
    },
]


def seed_default_variants():
    """Insert default pitch variants if they don't exist."""
    session = get_session()
    for v in DEFAULT_VARIANTS:
        existing = session.query(PitchVariant).filter_by(variant_id=v["variant_id"]).first()
        if not existing:
            pv = PitchVariant(**v)
            session.add(pv)
    session.commit()
    session.close()
    log.info("Default pitch variants seeded")


def log_event(
    lead_id: int,
    event_type: str,
    amount: float = 0.0,
    pitch_variant: str = "",
    notes: str = "",
) -> RevenueEvent:
    """Log a revenue/conversion event."""
    session = get_session()
    event = RevenueEvent(
        lead_id=lead_id,
        event_type=event_type,
        amount=amount,
        pitch_variant=pitch_variant,
        notes=notes,
        created_at=datetime.utcnow(),
    )
    session.add(event)

    # Update lead stage
    lead = session.query(Lead).get(lead_id)
    if lead:
        stage_map = {
            "replied": "replied",
            "call_booked": "call_booked",
            "deal_closed": "closed",
            "lost": "lost",
        }
        lead.stage = stage_map.get(event_type, lead.stage)
        lead.last_contact = datetime.utcnow()
        if event_type == "deal_closed":
            lead.deal_value = amount

    # Update pitch variant stats
    if pitch_variant:
        pv = session.query(PitchVariant).filter_by(variant_id=pitch_variant).first()
        if pv:
            if event_type == "replied":
                pv.replies += 1
            elif event_type == "call_booked":
                pv.calls_booked += 1
            elif event_type == "deal_closed":
                pv.deals_closed += 1
                pv.revenue_generated += amount

    session.commit()
    session.refresh(event)
    session.close()
    log.info(f"Event logged: {event_type} | lead_id={lead_id} | amount=${amount}")
    return event


def increment_sends(pitch_variant_id: str, count: int = 1):
    """Track how many emails were sent with a given variant."""
    session = get_session()
    pv = session.query(PitchVariant).filter_by(variant_id=pitch_variant_id).first()
    if pv:
        pv.sends += count
        session.commit()
    session.close()


def summary() -> dict:
    """
    Return key revenue metrics.
    Used by the pitch optimizer and dashboard.
    """
    session = get_session()

    # MRR from closed deals in last 30 days
    since = datetime.utcnow() - timedelta(days=30)
    recent_revenue = (
        session.query(RevenueEvent)
        .filter(RevenueEvent.event_type == "deal_closed")
        .filter(RevenueEvent.created_at >= since)
        .all()
    )
    mrr = sum(e.amount for e in recent_revenue)

    # All-time totals
    total_leads = session.query(Lead).count()
    contacted = session.query(Lead).filter(Lead.stage != "new").count()
    replied = session.query(Lead).filter(Lead.stage.in_(["replied", "call_booked", "closed"])).count()
    closed = session.query(Lead).filter(Lead.stage == "closed").count()

    # Pitch variant performance
    variants = session.query(PitchVariant).filter(PitchVariant.sends > 0).all()
    variant_stats = []
    for v in variants:
        reply_rate = v.replies / v.sends if v.sends > 0 else 0
        close_rate = v.deals_closed / v.sends if v.sends > 0 else 0
        variant_stats.append({
            "variant_id": v.variant_id,
            "sends": v.sends,
            "replies": v.replies,
            "deals_closed": v.deals_closed,
            "reply_rate": round(reply_rate, 3),
            "close_rate": round(close_rate, 3),
            "revenue": v.revenue_generated,
        })

    session.close()
    return {
        "mrr_last_30_days": round(mrr, 2),
        "total_leads": total_leads,
        "contacted": contacted,
        "replied": replied,
        "deals_closed": closed,
        "lead_to_close_rate": round(closed / max(contacted, 1), 3),
        "variant_stats": sorted(variant_stats, key=lambda x: x["reply_rate"], reverse=True),
    }
