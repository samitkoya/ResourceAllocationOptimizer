"""
Synthetic Data Generator — Creates 10 realistic panchayats with
demographic data and allocation requests for demo/testing.

This data simulates a single district in Rajasthan with a mix of
rural and urban panchayats. All monetary values are in INR (₹).
"""

from decimal import Decimal

from backend.models.schemas import (
    AllocationCategory,
    AllocationRequest,
    Budget,
    Demographics,
    IncomeLevel,
    Panchayat,
    UrgencyLevel,
)


def get_panchayats():
    """Return 10 synthetic panchayats — 7 rural, 3 urban."""
    return [
        Panchayat(
            panchayat_id="PANCH-001",
            name="Sarpanch Nagar",
            state="Rajasthan",
            district="Jaipur",
            population=8500,
            rural_classification=True,
            demographics=Demographics(
                sc_population=1200, st_population=800,
                obc_population=3500, general_population=3000,
                literacy_rate=52.3, income_level=IncomeLevel.BPL,
            ),
            utilization_rate=0.72,
        ),
        Panchayat(
            panchayat_id="PANCH-002",
            name="Kishanganj Gram",
            state="Rajasthan",
            district="Jaipur",
            population=12000,
            rural_classification=True,
            demographics=Demographics(
                sc_population=2000, st_population=1500,
                obc_population=4000, general_population=4500,
                literacy_rate=61.8, income_level=IncomeLevel.BPL,
            ),
            utilization_rate=0.85,
        ),
        Panchayat(
            panchayat_id="PANCH-003",
            name="Sunderpura",
            state="Rajasthan",
            district="Jaipur",
            population=5200,
            rural_classification=True,
            demographics=Demographics(
                sc_population=900, st_population=1100,
                obc_population=1800, general_population=1400,
                literacy_rate=44.1, income_level=IncomeLevel.BPL,
            ),
            utilization_rate=0.60,
        ),
        Panchayat(
            panchayat_id="PANCH-004",
            name="Ramgarh Mod",
            state="Rajasthan",
            district="Jaipur",
            population=6800,
            rural_classification=True,
            demographics=Demographics(
                sc_population=700, st_population=600,
                obc_population=2800, general_population=2700,
                literacy_rate=58.5, income_level=IncomeLevel.BPL,
            ),
            utilization_rate=0.78,
        ),
        Panchayat(
            panchayat_id="PANCH-005",
            name="Neemrana Block",
            state="Rajasthan",
            district="Jaipur",
            population=15000,
            rural_classification=False,  # peri-urban
            demographics=Demographics(
                sc_population=1500, st_population=500,
                obc_population=5000, general_population=8000,
                literacy_rate=74.2, income_level=IncomeLevel.APL,
            ),
            utilization_rate=0.90,
        ),
        Panchayat(
            panchayat_id="PANCH-006",
            name="Dantli Village",
            state="Rajasthan",
            district="Jaipur",
            population=3800,
            rural_classification=True,
            demographics=Demographics(
                sc_population=600, st_population=1200,
                obc_population=1200, general_population=800,
                literacy_rate=38.7, income_level=IncomeLevel.BPL,
            ),
            utilization_rate=0.55,
        ),
        Panchayat(
            panchayat_id="PANCH-007",
            name="Maharajpura Ward",
            state="Rajasthan",
            district="Jaipur",
            population=22000,
            rural_classification=False,  # urban
            demographics=Demographics(
                sc_population=2200, st_population=800,
                obc_population=7000, general_population=12000,
                literacy_rate=81.4, income_level=IncomeLevel.APL,
            ),
            utilization_rate=0.92,
        ),
        Panchayat(
            panchayat_id="PANCH-008",
            name="Bhanpur Kalan",
            state="Rajasthan",
            district="Jaipur",
            population=7200,
            rural_classification=True,
            demographics=Demographics(
                sc_population=1000, st_population=900,
                obc_population=2800, general_population=2500,
                literacy_rate=55.0, income_level=IncomeLevel.BPL,
            ),
            utilization_rate=0.70,
        ),
        Panchayat(
            panchayat_id="PANCH-009",
            name="Govindpura Extension",
            state="Rajasthan",
            district="Jaipur",
            population=18500,
            rural_classification=False,  # urban
            demographics=Demographics(
                sc_population=1800, st_population=700,
                obc_population=6000, general_population=10000,
                literacy_rate=78.9, income_level=IncomeLevel.APL,
            ),
            utilization_rate=0.88,
        ),
        Panchayat(
            panchayat_id="PANCH-010",
            name="Kalwar Gram",
            state="Rajasthan",
            district="Jaipur",
            population=4100,
            rural_classification=True,
            demographics=Demographics(
                sc_population=500, st_population=1500,
                obc_population=1200, general_population=900,
                literacy_rate=41.2, income_level=IncomeLevel.BPL,
            ),
            utilization_rate=0.58,
        ),
    ]


def get_requests():
    """Return 10 allocation requests — one per panchayat."""
    return [
        AllocationRequest(
            request_id="REQ-001",
            panchayat_id="PANCH-001",
            amount_requested=Decimal("500000"),
            purpose="Road repair connecting village to district highway",
            category=AllocationCategory.ROAD_TRANSPORT,
            urgency_level=UrgencyLevel.HIGH,
        ),
        AllocationRequest(
            request_id="REQ-002",
            panchayat_id="PANCH-002",
            amount_requested=Decimal("750000"),
            purpose="Construction of primary health centre",
            category=AllocationCategory.HEALTHCARE,
            urgency_level=UrgencyLevel.HIGH,
        ),
        AllocationRequest(
            request_id="REQ-003",
            panchayat_id="PANCH-003",
            amount_requested=Decimal("300000"),
            purpose="Flood damage repair — emergency water drainage",
            category=AllocationCategory.WATER_SANITATION,
            urgency_level=UrgencyLevel.CRITICAL,
        ),
        AllocationRequest(
            request_id="REQ-004",
            panchayat_id="PANCH-004",
            amount_requested=Decimal("600000"),
            purpose="Anganwadi centre renovation and expansion",
            category=AllocationCategory.EDUCATION,
            urgency_level=UrgencyLevel.MEDIUM,
        ),
        AllocationRequest(
            request_id="REQ-005",
            panchayat_id="PANCH-005",
            amount_requested=Decimal("800000"),
            purpose="Underground sewage pipeline extension",
            category=AllocationCategory.INFRASTRUCTURE,
            urgency_level=UrgencyLevel.MEDIUM,
        ),
        AllocationRequest(
            request_id="REQ-006",
            panchayat_id="PANCH-006",
            amount_requested=Decimal("250000"),
            purpose="Drought relief — bore well installation (emergency)",
            category=AllocationCategory.WATER_SANITATION,
            urgency_level=UrgencyLevel.CRITICAL,
        ),
        AllocationRequest(
            request_id="REQ-007",
            panchayat_id="PANCH-007",
            amount_requested=Decimal("900000"),
            purpose="Smart streetlight and CCTV installation",
            category=AllocationCategory.INFRASTRUCTURE,
            urgency_level=UrgencyLevel.LOW,
        ),
        AllocationRequest(
            request_id="REQ-008",
            panchayat_id="PANCH-008",
            amount_requested=Decimal("450000"),
            purpose="MGNREGA employment programme — farm pond digging",
            category=AllocationCategory.EMPLOYMENT,
            urgency_level=UrgencyLevel.MEDIUM,
        ),
        AllocationRequest(
            request_id="REQ-009",
            panchayat_id="PANCH-009",
            amount_requested=Decimal("700000"),
            purpose="Community hall construction",
            category=AllocationCategory.SOCIAL_WELFARE,
            urgency_level=UrgencyLevel.LOW,
        ),
        AllocationRequest(
            request_id="REQ-010",
            panchayat_id="PANCH-010",
            amount_requested=Decimal("200000"),
            purpose="Tribal housing scheme — 20 pucca houses",
            category=AllocationCategory.HOUSING,
            urgency_level=UrgencyLevel.HIGH,
        ),
    ]


def get_budget():
    """Return a budget of ₹30,00,000 (₹30 Lakh)."""
    return Budget(
        total_amount=Decimal("3000000"),
        fiscal_year="2025-26",
        reserved_ratio=0.0,
    )
