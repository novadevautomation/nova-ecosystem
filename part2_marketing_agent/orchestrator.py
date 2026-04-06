"""
Orchestrator — daily campaign runner.
Sequence: leads → outreach → follow-ups → log → optimize
Run: python -m part2_marketing_agent.orchestrator
"""
import sys
from datetime import datetime, timedelta
from pathlib import Path
from config.settings import DRY_RUN
from shared.database import get_session, Lead
from shared.logger import get_logger
from part2_marketing_agent.lead_generator import get_leads_for_outreach
from part2_marketing_agent.pitch_optimizer import (
    get_best_variant, render_email, optimize_pitches, seed_default_variants
)
from part2_marketing_agent.email_sender import send_email
from part2_marketing_agent.revenue_tracker import log_event, increment_sends, summary

log = get_logger("orchestrator")

DAILY_EMAIL_LIMIT = 30  # Stay well within SendGrid free tier (100/day)
FOLLOW_UP_DAYS = [3, 7]  # Days after initial contact to follow up


def run_outreach_campaign(limit: int = 20) -> dict:
    """Send initial outreach to new high-score leads."""
    seed_default_variants()
    variant = get_best_variant()
    if not variant:
        log.error("No pitch variants available")
        return {"sent": 0, "failed": 0}

    leads = get_leads_for_outreach(limit=min(limit, DAILY_EMAIL_LIMIT))
    sent = 0
    failed = 0
    session = get_session()

    for lead in leads:
        subject, body = render_email(variant, lead)

        log.info(f"Outreach → {lead.business_name} ({lead.email})")
        result = send_email(
            to_email=lead.email,
            to_name=lead.contact_name or lead.business_name,
            subject=subject,
            body_text=body,
        )

        if result["success"]:
            # Update lead stage
            lead.stage = "contacted"
            lead.outreach_date = datetime.utcnow()
            lead.last_contact = datetime.utcnow()
            lead.pitch_variant = variant.variant_id
            sent += 1
            increment_sends(variant.variant_id)
        else:
            log.warning(f"Email failed to {lead.email}: {result['message']}")
            failed += 1

    session.commit()
    session.close()
    log.info(f"Outreach complete: {sent} sent, {failed} failed")
    return {"sent": sent, "failed": failed}


def run_followups() -> dict:
    """Send follow-up emails to leads who haven't replied after 3 and 7 days."""
    session = get_session()
    sent = 0
    now = datetime.utcnow()

    for days in FOLLOW_UP_DAYS:
        cutoff = now - timedelta(days=days)
        # Find leads contacted ~N days ago with no reply
        candidates = (
            session.query(Lead)
            .filter(Lead.stage == "contacted")
            .filter(Lead.last_contact <= cutoff)
            .filter(Lead.last_contact > cutoff - timedelta(days=1))
            .all()
        )

        for lead in candidates:
            variant = get_best_variant(lead.industry)
            if not variant:
                continue

            subject, body = render_email(variant, lead)
            follow_up_subject = f"Re: {subject}"
            follow_up_body = f"Hi {lead.contact_name.split()[0] if lead.contact_name else 'there'},\n\nJust following up on my previous note about {lead.business_name}.\n\nWould a quick 15-min call this week work?\n\n— Frank"

            log.info(f"Follow-up ({days}d) → {lead.business_name}")
            result = send_email(
                to_email=lead.email,
                to_name=lead.contact_name or lead.business_name,
                subject=follow_up_subject,
                body_text=follow_up_body,
            )
            if result["success"]:
                lead.last_contact = now
                sent += 1

    session.commit()
    session.close()
    log.info(f"Follow-ups sent: {sent}")
    return {"sent": sent}


def run_optimization() -> None:
    """Run pitch optimizer if there's enough data."""
    result = optimize_pitches(min_sends=10)
    if result:
        log.info(f"Optimization run: new variant created")
    else:
        log.info("Optimization skipped — not enough data yet")


def print_daily_summary() -> None:
    """Print today's revenue and pipeline summary."""
    s = summary()
    print("\n" + "="*50)
    print("  NOVA DEV AUTOMATION — Daily Summary")
    print("="*50)
    print(f"  MRR (last 30 days):  ${s['mrr_last_30_days']:,.0f}")
    print(f"  Total leads:         {s['total_leads']}")
    print(f"  Contacted:           {s['contacted']}")
    print(f"  Replied:             {s['replied']}")
    print(f"  Deals closed:        {s['deals_closed']}")
    print(f"  Lead→close rate:     {s['lead_to_close_rate']*100:.1f}%")
    print("\n  Top Pitch Variants:")
    for v in s['variant_stats'][:3]:
        print(f"    {v['variant_id']}: {v['reply_rate']*100:.1f}% reply | {v['sends']} sends")
    print("="*50 + "\n")


def run_daily() -> None:
    """Full daily campaign run."""
    log.info(f"=== Daily Campaign Run | DRY_RUN={DRY_RUN} ===")

    # 1. Outreach to new leads
    outreach = run_outreach_campaign(limit=15)
    # 2. Follow-ups
    followups = run_followups()
    # 3. Optimize pitches
    run_optimization()
    # 4. Summary
    print_daily_summary()

    log.info(f"Daily run complete: {outreach['sent']} outreach + {followups['sent']} follow-ups sent")


if __name__ == "__main__":
    run_daily()
