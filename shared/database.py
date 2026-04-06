"""
SQLAlchemy + SQLite shared database.
Tables: leads, pitch_variants, revenue_events, trades
"""
from pathlib import Path
from datetime import datetime

from sqlalchemy import (
    Boolean, Column, DateTime, Float, Integer, String, Text, create_engine
)
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from config.settings import DB_PATH

Path(DB_PATH).parent.mkdir(exist_ok=True)

_engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)
SessionFactory = sessionmaker(bind=_engine)


class Base(DeclarativeBase):
    pass


class Lead(Base):
    __tablename__ = "leads"
    id = Column(Integer, primary_key=True)
    business_name = Column(String(200))
    contact_name = Column(String(200))
    email = Column(String(200), unique=True)
    industry = Column(String(100))
    location = Column(String(200))
    score = Column(Float, default=0.0)
    stage = Column(String(50), default="new")  # new, contacted, replied, call_booked, closed, lost
    pitch_variant = Column(String(50))
    outreach_date = Column(DateTime)
    last_contact = Column(DateTime)
    deal_value = Column(Float, default=0.0)
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class PitchVariant(Base):
    __tablename__ = "pitch_variants"
    id = Column(Integer, primary_key=True)
    variant_id = Column(String(50), unique=True)
    subject = Column(Text)
    body = Column(Text)
    industry = Column(String(100))
    sends = Column(Integer, default=0)
    replies = Column(Integer, default=0)
    calls_booked = Column(Integer, default=0)
    deals_closed = Column(Integer, default=0)
    revenue_generated = Column(Float, default=0.0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class RevenueEvent(Base):
    __tablename__ = "revenue_events"
    id = Column(Integer, primary_key=True)
    lead_id = Column(Integer)
    event_type = Column(String(50))  # pdf_sale, service_contract, upsell
    amount = Column(Float)
    pitch_variant = Column(String(50))
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class Trade(Base):
    __tablename__ = "trades"
    id = Column(Integer, primary_key=True)
    symbol = Column(String(20))
    side = Column(String(10))   # buy / sell
    qty = Column(Float)
    entry_price = Column(Float)
    exit_price = Column(Float)
    stop_loss = Column(Float)
    strategy = Column(String(50))
    mode = Column(String(10))   # PAPER / LIVE
    outcome = Column(String(10))  # win / loss / open
    pnl = Column(Float, default=0.0)
    pnl_pct = Column(Float, default=0.0)
    entry_time = Column(DateTime)
    exit_time = Column(DateTime)
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


def init_db():
    Base.metadata.create_all(_engine)


def get_session() -> Session:
    return SessionFactory()


# Auto-init on import
init_db()
