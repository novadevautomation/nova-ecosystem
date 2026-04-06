"""
Pitch Optimizer — self-improves email pitches by analyzing conversion data.
Requires at least 10 sends on a variant before suggesting improvements.
"""
import json
from shared.claude_client import chat
from shared.database import get_session, PitchVariant
from part2_marketing_agent.revenue_tracker import summary, seed_default_variants
from shared.logger import get_logger

log = get_logger("pitch_optimizer")

OPTIMIZER_SYSTEM = (
    "You are an expert B2B sales copywriter analyzing email campaign performance data. "
    "Output ONLY valid JSON."
)

OPTIMIZE_PROMPT = """
Here are the current email pitch variants and their performance data for a B2B AI automation agency
targeting small businesses:

{variant_data}

Overall metrics:
{overall_metrics}

Based on the data:
1. Identify what makes the highest-converting variants effective
2. Identify weaknesses in low-performing variants
3. Generate ONE improved pitch variant that combines the best elements

Return this JSON:
{{
  "analysis": {{
    "top_performer": "variant_id of best performer",
    "what_works": "what makes it effective (2-3 sentences)",
    "what_to_avoid": "what to avoid (1-2 sentences)"
  }},
  "new_variant": {{
    "variant_id": "v_optimized_{timestamp}",
    "subject": "subject line for the new variant",
    "body": "full email body — keep under 150 words, sign as Frank Gerv",
    "industry": "general",
    "hypothesis": "why this variant should outperform the current best"
  }}
}}
"""


def optimize_pitches(min_sends: int = 10) -> dict | None:
    """
    Run the pitch optimization cycle.
    Returns the new variant dict, or None if not enough data.
    """
    metrics = summary()
    variants = metrics.get("variant_stats", [])

    # Filter to variants with enough data
    qualified = [v for v in variants if v["sends"] >= min_sends]
    if not qualified:
        log.info(f"Not enough data to optimize (need {min_sends} sends per variant, have {[v['sends'] for v in variants]})")
        return None

    # Format data for Claude
    variant_data = json.dumps(qualified, indent=2)
    overall = (
        f"Total leads contacted: {metrics['contacted']}, "
        f"Reply rate: {metrics['replied']}/{metrics['contacted']}, "
        f"Close rate: {metrics['deals_closed']}/{metrics['contacted']}, "
        f"MRR: ${metrics['mrr_last_30_days']}"
    )

    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d%H%M")
    prompt = OPTIMIZE_PROMPT.format(
        variant_data=variant_data,
        overall_metrics=overall,
        timestamp=timestamp,
    )

    try:
        raw = chat(prompt, system=OPTIMIZER_SYSTEM, max_tokens=1000, temperature=0.5)
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        result = json.loads(raw)
        new_v = result.get("new_variant", {})
        analysis = result.get("analysis", {})

        log.info(f"Optimization analysis: top={analysis.get('top_performer')}")
        log.info(f"New variant: {new_v.get('variant_id')}")
        log.info(f"Hypothesis: {new_v.get('hypothesis')}")

        # Save new variant to DB
        if new_v:
            session = get_session()
            existing = session.query(PitchVariant).filter_by(variant_id=new_v["variant_id"]).first()
            if not existing:
                pv = PitchVariant(
                    variant_id=new_v["variant_id"],
                    subject=new_v["subject"],
                    body=new_v["body"],
                    industry=new_v.get("industry", "general"),
                )
                session.add(pv)
                session.commit()
                log.info(f"New pitch variant saved: {new_v['variant_id']}")
            session.close()

        return result

    except Exception as e:
        log.error(f"Pitch optimization failed: {e}")
        return None


def get_best_variant(industry: str = "general") -> PitchVariant | None:
    """Return the best-performing active variant for an industry."""
    session = get_session()
    variants = (
        session.query(PitchVariant)
        .filter(PitchVariant.is_active == True)
        .filter(PitchVariant.sends > 0)
        .all()
    )
    if not variants:
        # Fall back to first available variant
        variants = session.query(PitchVariant).filter(PitchVariant.is_active == True).all()

    if not variants:
        seed_default_variants()
        variants = session.query(PitchVariant).filter(PitchVariant.is_active == True).all()

    session.close()
    if not variants:
        return None

    # Score by reply rate, with minimum 1 send to be considered
    def score(v: PitchVariant) -> float:
        if v.sends == 0:
            return 0.5  # untested variant gets a neutral score (A/B testing)
        return v.replies / v.sends

    return max(variants, key=score)


def render_email(variant: PitchVariant, lead) -> tuple[str, str]:
    """
    Render subject and body with lead-specific variables substituted.
    Returns (subject, body).
    """
    from config.settings import WEBSITE
    replacements = {
        "{business_name}": lead.business_name or "your business",
        "{contact_name}": lead.contact_name.split()[0] if lead.contact_name else "there",
        "{industry}": lead.industry or "your industry",
        "{location}": lead.location or "your area",
        "{website}": WEBSITE,
    }
    subject = variant.subject
    body = variant.body
    for key, val in replacements.items():
        subject = subject.replace(key, val)
        body = body.replace(key, val)
    return subject, body
