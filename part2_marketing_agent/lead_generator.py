"""
Lead Generator — creates, scores, and imports leads from CSV or manual input.
"""
import csv
import json
from datetime import datetime
from pathlib import Path
from shared.database import get_session, Lead
from shared.claude_client import chat
from shared.logger import get_logger
from config.settings import DRY_RUN

log = get_logger("lead_generator")

SCORE_SYSTEM = "You are a B2B lead scoring expert for an AI automation agency targeting small businesses."

SCORE_PROMPT = """
Score this small business lead for an AI automation pitch (0-100):

Business: {business_name}
Industry: {industry}
Location: {location}
Notes: {notes}

Scoring criteria:
- Service-based business (plumber, vet, electrician, restaurant) = +30
- Has a website but no chatbot = +20
- Likely gets after-hours calls = +20
- Small team (1-20 employees) = +15
- Located in North America = +15

Return ONLY a JSON: {{"score": 75, "reason": "brief reason", "primary_pain_point": "missed after-hours calls"}}
"""


def score_lead(business_name: str, industry: str, location: str, notes: str = "") -> dict:
    """Score a lead using Claude. Returns score dict."""
    prompt = SCORE_PROMPT.format(
        business_name=business_name, industry=industry,
        location=location, notes=notes
    )
    try:
        raw = chat(prompt, system=SCORE_SYSTEM, max_tokens=200, temperature=0.2)
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return json.loads(raw)
    except Exception as e:
        log.warning(f"Lead scoring failed for {business_name}: {e}")
        return {"score": 50, "reason": "Default score", "primary_pain_point": "unknown"}


def import_from_csv(csv_path: str, score: bool = True) -> int:
    """
    Import leads from a CSV file. Expected columns:
    business_name, contact_name, email, industry, location, notes (optional)
    Returns count of leads imported.
    """
    path = Path(csv_path)
    if not path.exists():
        log.error(f"CSV not found: {csv_path}")
        return 0

    session = get_session()
    imported = 0
    skipped = 0

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            email = row.get("email", "").strip().lower()
            if not email:
                continue

            # Check for duplicate
            existing = session.query(Lead).filter_by(email=email).first()
            if existing:
                skipped += 1
                continue

            # Score the lead
            score_result = {"score": 50, "primary_pain_point": ""}
            if score:
                score_result = score_lead(
                    row.get("business_name", ""),
                    row.get("industry", ""),
                    row.get("location", ""),
                    row.get("notes", ""),
                )

            lead = Lead(
                business_name=row.get("business_name", ""),
                contact_name=row.get("contact_name", ""),
                email=email,
                industry=row.get("industry", ""),
                location=row.get("location", ""),
                score=score_result.get("score", 50),
                stage="new",
                notes=score_result.get("primary_pain_point", row.get("notes", "")),
                created_at=datetime.utcnow(),
            )

            if not DRY_RUN:
                session.add(lead)
                session.commit()
            imported += 1
            log.info(f"Lead imported: {row.get('business_name')} (score={score_result.get('score')})")

    session.close()
    log.info(f"Import complete: {imported} new, {skipped} duplicates skipped")
    return imported


def add_lead_manually(
    business_name: str,
    contact_name: str,
    email: str,
    industry: str,
    location: str,
    notes: str = "",
    score_it: bool = True,
) -> Lead | None:
    """Add a single lead to the database."""
    session = get_session()
    existing = session.query(Lead).filter_by(email=email).first()
    if existing:
        log.warning(f"Lead already exists: {email}")
        session.close()
        return existing

    score_result = score_lead(business_name, industry, location, notes) if score_it else {"score": 50}

    lead = Lead(
        business_name=business_name,
        contact_name=contact_name,
        email=email,
        industry=industry,
        location=location,
        score=score_result.get("score", 50),
        stage="new",
        notes=score_result.get("primary_pain_point", notes),
        created_at=datetime.utcnow(),
    )
    if not DRY_RUN:
        session.add(lead)
        session.commit()
        session.refresh(lead)
    log.info(f"Lead added: {business_name} | score={lead.score}")
    session.close()
    return lead


def get_leads_for_outreach(limit: int = 20) -> list[Lead]:
    """Get new leads sorted by score, ready for outreach."""
    session = get_session()
    leads = (
        session.query(Lead)
        .filter(Lead.stage == "new")
        .filter(Lead.score >= 40)
        .order_by(Lead.score.desc())
        .limit(limit)
        .all()
    )
    session.close()
    return leads


def create_sample_csv(output_path: str = "sample_leads.csv") -> None:
    """Create a sample CSV with 10 test leads for testing."""
    sample_data = [
        {"business_name": "Paw & Care Veterinary", "contact_name": "Dr. Sarah Chen", "email": "sarah@pawcare.com", "industry": "veterinary", "location": "Toronto, ON", "notes": "No chatbot, busy clinic"},
        {"business_name": "Mike's Plumbing Services", "contact_name": "Mike Johnson", "email": "mike@mikesplumbing.com", "industry": "plumber", "location": "Austin, TX", "notes": "Gets calls after hours"},
        {"business_name": "Spark Electric", "contact_name": "Tom Rivera", "email": "tom@sparkelectric.com", "industry": "electrician", "location": "Phoenix, AZ", "notes": "Small team of 3"},
        {"business_name": "The Corner Bistro", "contact_name": "Anna Park", "email": "anna@cornerbistro.com", "industry": "restaurant", "location": "Chicago, IL", "notes": "Takes reservations by phone only"},
        {"business_name": "GreenThumb Landscaping", "contact_name": "Carlos Mendez", "email": "carlos@greenthumb.com", "industry": "landscaping", "location": "Denver, CO", "notes": "Seasonal business, misses quote requests"},
        {"business_name": "Happy Pets Grooming", "contact_name": "Lisa White", "email": "lisa@happypets.com", "industry": "pet grooming", "location": "Seattle, WA", "notes": "Books appointments manually"},
        {"business_name": "ClearView Windows", "contact_name": "James Brown", "email": "james@clearviewwindows.com", "industry": "home services", "location": "Atlanta, GA", "notes": "No automated follow-up"},
        {"business_name": "Sunrise Dental", "contact_name": "Dr. Kim Lee", "email": "kim@sunrisedental.com", "industry": "dental", "location": "Miami, FL", "notes": "Reminder calls done manually"},
        {"business_name": "FastFix Auto Repair", "contact_name": "Ray Santos", "email": "ray@fastfixauto.com", "industry": "auto repair", "location": "Houston, TX", "notes": "Misses calls when busy"},
        {"business_name": "Bloom Floral Studio", "contact_name": "Emma Davis", "email": "emma@bloomfloral.com", "industry": "florist", "location": "Portland, OR", "notes": "Event bookings by email only"},
    ]

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["business_name", "contact_name", "email", "industry", "location", "notes"])
        writer.writeheader()
        writer.writerows(sample_data)
    print(f"Sample CSV created: {output_path}")
