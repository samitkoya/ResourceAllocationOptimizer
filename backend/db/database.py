"""
Database Layer — SQLAlchemy ORM models mapped to the PostgreSQL/SQLite schema.

Provides database session management and ORM mapping for:
- Panchayats
- Allocation Requests
- Allocations (Solutions)
- Bias Audit Logs
"""

import os
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

# Use SQLite for local development, fallback to PostgreSQL if URL provided
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{os.path.join(os.path.dirname(__file__), 'app.db')}",
)

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency for database sessions."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def db_session():
    """Context manager for non-FastAPI database access."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ── ORM Models ────────────────────────────────


class PanchayatModel(Base):
    __tablename__ = "panchayats"

    panchayat_id = Column(String(50), primary_key=True)
    name = Column(String(200), nullable=False)
    state = Column(String(50), nullable=False)
    district = Column(String(100), nullable=False)
    population = Column(Integer, nullable=False)
    rural_classification = Column(Boolean, nullable=False, default=True)

    sc_population = Column(Integer, default=0)
    st_population = Column(Integer, default=0)
    obc_population = Column(Integer, default=0)
    general_population = Column(Integer, default=0)
    literacy_rate = Column(Numeric(5, 2))
    income_level = Column(String(20), default="bpl")

    utilization_rate = Column(Numeric(3, 2), default=0.75)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class AllocationRequestModel(Base):
    __tablename__ = "allocation_requests"

    request_id = Column(String(50), primary_key=True)
    panchayat_id = Column(String(50), ForeignKey("panchayats.panchayat_id", ondelete="CASCADE"), nullable=False)
    submitted_by = Column(String(100), nullable=False)
    submission_date = Column(DateTime, nullable=False)
    amount_requested = Column(Numeric(15, 2), nullable=False)
    purpose = Column(Text, nullable=False)
    category = Column(String(50), nullable=False)
    urgency_level = Column(String(20), nullable=False)
    is_emergency = Column(Boolean, nullable=False, default=False)
    status = Column(String(20), nullable=False, default="pending")

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    panchayat = relationship("PanchayatModel")


class AllocationModel(Base):
    __tablename__ = "allocations"

    allocation_id = Column(String(50), primary_key=True)
    request_id = Column(String(50), ForeignKey("allocation_requests.request_id"))
    panchayat_id = Column(String(50), ForeignKey("panchayats.panchayat_id"), nullable=False)
    amount_allocated = Column(Numeric(15, 2), nullable=False)
    solution_id = Column(String(50), nullable=False, index=True)
    approved_by = Column(String(100), nullable=False, default="ai_system")
    approval_date = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    fiscal_year = Column(String(10), nullable=False, default="2025-26")

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    panchayat = relationship("PanchayatModel")


class OutcomeModel(Base):
    __tablename__ = "outcomes"

    outcome_id = Column(String(50), primary_key=True)
    allocation_id = Column(String(50), ForeignKey("allocations.allocation_id"))
    actual_impact = Column(Numeric(10, 2))
    predicted_impact = Column(Numeric(10, 2))
    employment_generated = Column(Integer, default=0)
    infrastructure_completed = Column(Integer, default=0)
    services_delivered = Column(Integer, default=0)
    citizen_satisfaction = Column(Numeric(3, 2))
    measurement_date = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class BiasAuditLogModel(Base):
    __tablename__ = "bias_audit_logs"

    audit_id = Column(String(50), primary_key=True)
    solution_id = Column(String(50), nullable=False, index=True)
    demographic_parity_difference = Column(Numeric(5, 4))
    equal_opportunity_difference = Column(Numeric(5, 4))
    disparate_impact_ratio = Column(Numeric(5, 4))
    rural_allocation_percentage = Column(Numeric(5, 2))
    sc_st_allocation_ratio = Column(Numeric(5, 4), default=0.0)
    bpl_allocation_ratio = Column(Numeric(5, 4), default=0.0)
    gini_coefficient = Column(Numeric(5, 4))
    flagged = Column(Boolean, nullable=False, default=False)
    audit_date = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class AppealModel(Base):
    __tablename__ = "appeals"

    appeal_id = Column(String(50), primary_key=True)
    allocation_id = Column(String(50), ForeignKey("allocations.allocation_id"))
    appellant_name = Column(String(200), nullable=False)
    appeal_reason = Column(Text, nullable=False)
    status = Column(String(20), nullable=False, default="pending")
    submitted_date = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    resolved_date = Column(DateTime)
    resolution = Column(Text)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class ExplanationModel(Base):
    __tablename__ = "explanations"
    # Added this table missing from raw schema, handy for the UI to retrieve text easily
    explanation_id = Column(String(50), primary_key=True)
    solution_id = Column(String(50), nullable=False, index=True)
    language = Column(String(10), nullable=False, default="en")
    text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


# Initialize tables
Base.metadata.create_all(bind=engine)
