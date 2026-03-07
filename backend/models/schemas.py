"""
Pydantic data models for the AI Resource Allocation Optimizer.

These models define the "shapes" of all data flowing through the system.
If data doesn't match the template, Pydantic will reject it with clear errors.

AWS Context:
-----------
- These models are used inside AWS Lambda functions for request/response validation.
- FastAPI (which runs on Lambda via Mangum adapter) uses these for automatic
  OpenAPI docs and request validation.
- The same models serialize to JSON for DynamoDB storage and API Gateway responses.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


# ──────────────────────────────────────────────
#  Enums
# ──────────────────────────────────────────────

class AllocationCategory(str, Enum):
    INFRASTRUCTURE = "infrastructure"
    EDUCATION = "education"
    HEALTHCARE = "healthcare"
    AGRICULTURE = "agriculture"
    WATER_SANITATION = "water_sanitation"
    ROAD_TRANSPORT = "road_transport"
    SOCIAL_WELFARE = "social_welfare"
    EMPLOYMENT = "employment"
    HOUSING = "housing"
    OTHER = "other"


class UrgencyLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"          # Floods, droughts, health crises


class RequestStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    OPTIMIZED = "optimized"
    APPROVED = "approved"
    REJECTED = "rejected"


class IncomeLevel(str, Enum):
    BPL = "bpl"                    # Below Poverty Line
    APL = "apl"                    # Above Poverty Line


# ──────────────────────────────────────────────
#  Core Data Models
# ──────────────────────────────────────────────

class Demographics(BaseModel):
    """Breakdown of a panchayat's population by caste category."""
    sc_population: int = Field(ge=0, description="Scheduled Caste population")
    st_population: int = Field(ge=0, description="Scheduled Tribe population")
    obc_population: int = Field(ge=0, description="Other Backward Class population")
    general_population: int = Field(ge=0, description="General category population")
    literacy_rate: float = Field(ge=0.0, le=100.0, description="Literacy rate %")
    income_level: IncomeLevel = IncomeLevel.BPL

    @property
    def total(self) -> int:
        return (
            self.sc_population
            + self.st_population
            + self.obc_population
            + self.general_population
        )


class Panchayat(BaseModel):
    """A village government's profile."""
    panchayat_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    state: str
    district: str
    population: int = Field(gt=0)
    rural_classification: bool = True   # True = rural, False = urban
    demographics: Demographics
    utilization_rate: float = Field(
        default=0.75, ge=0.0, le=1.0,
        description="Historical budget utilization rate (0-1)",
    )


class AllocationRequest(BaseModel):
    """A panchayat asking for money (amount, purpose, urgency)."""
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    panchayat_id: str
    submitted_by: str = "panchayat_leader"
    submission_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    amount_requested: Decimal = Field(gt=0)
    purpose: str
    category: AllocationCategory = AllocationCategory.OTHER
    urgency_level: UrgencyLevel = UrgencyLevel.MEDIUM
    is_emergency: bool = False
    supporting_documents: List[str] = Field(default_factory=list)
    status: RequestStatus = RequestStatus.PENDING


class Budget(BaseModel):
    """Available budget for allocation."""
    total_amount: Decimal = Field(gt=0)
    fiscal_year: str = "2025-26"
    reserved_ratio: float = Field(
        default=0.0, ge=0.0, le=1.0,
        description="Fraction already committed / reserved",
    )

    @property
    def available(self) -> Decimal:
        return self.total_amount * Decimal(str(1 - self.reserved_ratio))


class AllocationContext(BaseModel):
    """Everything an agent needs to generate a proposal."""
    requests: List[AllocationRequest]
    panchayats: List[Panchayat]
    budget: Budget
    weights: Optional[Dict[str, float]] = None  # α, β, γ overrides

    @property
    def panchayat_map(self) -> Dict[str, Panchayat]:
        return {p.panchayat_id: p for p in self.panchayats}


# ──────────────────────────────────────────────
#  Agent Output Models
# ──────────────────────────────────────────────

class Proposal(BaseModel):
    """One agent's suggested allocation split."""
    agent_name: str
    allocations: Dict[str, Decimal]       # panchayat_id → amount
    score: float = Field(ge=0.0, le=100.0, description="Agent satisfaction 0-100")
    rationale: str = ""
    constraints_satisfied: List[str] = Field(default_factory=list)

    @field_validator("allocations")
    @classmethod
    def no_negative_allocations(cls, v: Dict[str, Decimal]) -> Dict[str, Decimal]:
        for pid, amount in v.items():
            if amount < 0:
                raise ValueError(
                    f"Allocation for {pid} is negative ({amount}). "
                    "All allocations must be ≥ 0."
                )
        return v


class Solution(BaseModel):
    """The final optimized allocation after negotiation."""
    solution_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    allocations: Dict[str, Decimal]       # panchayat_id → amount
    objective_value: float = 0.0
    impact_score: float = Field(default=0.0, ge=0.0, le=100.0)
    equity_score: float = Field(default=0.0, ge=0.0, le=100.0)
    efficiency_score: float = Field(default=0.0, ge=0.0, le=100.0)
    constraints_satisfied: List[str] = Field(default_factory=list)
    pareto_rank: int = Field(default=1, ge=1)


class Explanation(BaseModel):
    """The 'why' behind a decision, in plain language."""
    solution_id: str
    language: str = "en"
    text: str
    audio_url: Optional[str] = None       # S3 URL for audio (Polly)
    visualizations: List[str] = Field(default_factory=list)
    agent_contributions: Dict[str, float] = Field(default_factory=dict)
    binding_constraints: List[str] = Field(default_factory=list)
    structured_data: Dict = Field(default_factory=dict)


class BiasMetrics(BaseModel):
    """Fairness scores for a solution."""
    demographic_parity_difference: float = Field(ge=-1.0, le=1.0)
    equal_opportunity_difference: float = Field(ge=-1.0, le=1.0)
    disparate_impact_ratio: float = Field(ge=0.0)
    rural_allocation_percentage: float = Field(ge=0.0, le=100.0)
    sc_st_allocation_ratio: float = Field(default=0.0, ge=0.0)
    bpl_allocation_ratio: float = Field(default=0.0, ge=0.0)
    gini_coefficient: float = Field(ge=0.0, le=1.0)
    flagged: bool = False


class Outcome(BaseModel):
    """Actual results vs predicted results after allocation."""
    allocation_id: str
    actual_impact: float = 0.0
    predicted_impact: float = 0.0
    employment_generated: int = 0
    infrastructure_completed: int = 0
    services_delivered: int = 0
    citizen_satisfaction: float = Field(default=0.0, ge=0.0, le=5.0)
    measurement_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ──────────────────────────────────────────────
#  API Request / Response Wrappers
# ──────────────────────────────────────────────

class AllocationPipelineRequest(BaseModel):
    """Top-level request sent to POST /allocate."""
    panchayat_ids: List[str]
    budget: Budget
    alpha: float = Field(default=0.30, ge=0.0, le=1.0, description="Impact weight")
    beta: float = Field(default=0.25, ge=0.0, le=1.0, description="Equity weight")
    gamma: float = Field(default=0.20, ge=0.0, le=1.0, description="Efficiency weight")
    delta: float = Field(default=0.25, ge=0.0, le=1.0, description="Urgency weight")
    max_negotiation_rounds: int = Field(default=10, ge=1, le=100)


class AllocationPipelineResponse(BaseModel):
    """Response from POST /allocate."""
    solutions: List[Solution]
    explanations: List[Explanation]
    bias_metrics: BiasMetrics
    agent_rationales: Dict[str, str] = Field(default_factory=dict)
    negotiation_rounds: int

class ApprovalRequest(BaseModel):
    """Payload for /approve-funds."""
    request_id: str
    solution_id: str = "OFFICIAL"
    amount: float
