import uuid
import random
from datetime import datetime, timedelta, timezone

# IST Offset (GMT+5:30)
IST = timezone(timedelta(hours=5, minutes=30))
from decimal import Decimal
from sqlalchemy.orm import Session
from backend.db.database import SessionLocal, PanchayatModel, AllocationModel, BiasAuditLogModel, ExplanationModel
from backend.utils.seed_data import get_panchayats, get_requests

def seed_database():
    db = SessionLocal()
    try:
        # Check if already seeded
        if db.query(PanchayatModel).first():
            print("Database already contains data. Skipping seeding.")
            return

        print("Seeding database with initial data...")
        
        # 1. Seed Panchayats
        panchayats = get_panchayats()
        for p in panchayats:
            db_p = PanchayatModel(
                panchayat_id=p.panchayat_id,
                name=p.name,
                state=p.state,
                district=p.district,
                population=p.population,
                rural_classification=p.rural_classification,
                sc_population=p.demographics.sc_population,
                st_population=p.demographics.st_population,
                obc_population=p.demographics.obc_population,
                general_population=p.demographics.general_population,
                literacy_rate=p.demographics.literacy_rate,
                income_level=p.demographics.income_level.value,
                utilization_rate=p.utilization_rate
            )
            db.merge(db_p)
        db.commit()

        # 2. Seed Historical Solutions (6 rounds)
        for i in range(6):
            sol_id = str(uuid.uuid4())
            ts = datetime.now(IST) - timedelta(days=(6-i))
            
            # Gini coefficient trend: getting better (lower)
            gini = 0.15 - (i * 0.02) + random.uniform(-0.01, 0.01)
            dpd = 0.08 - (i * 0.01)
            
            # Bias Log
            db_bias = BiasAuditLogModel(
                audit_id=str(uuid.uuid4()),
                solution_id=sol_id,
                demographic_parity_difference=Decimal(str(round(max(0.02, dpd), 3))),
                equal_opportunity_difference=Decimal("0.04"),
                disparate_impact_ratio=Decimal("0.85"),
                rural_allocation_percentage=Decimal(str(round(28.0 + (i * 1.5), 1))),
                sc_st_allocation_ratio=Decimal("0.18"),
                bpl_allocation_ratio=Decimal("0.42"),
                gini_coefficient=Decimal(str(round(gini, 3))),
                flagged=False,
                audit_date=ts
            )
            db.add(db_bias)

            # Explanation
            db_exp = ExplanationModel(
                explanation_id=str(uuid.uuid4()),
                solution_id=sol_id,
                language="en",
                text=f"Historical allocation run {i+1}. Focus was on increasing infrastructure efficiency and rural reach.",
                created_at=ts
            )
            db.add(db_exp)

            # Dummy Allocations
            for p in panchayats[:5]:
                db_alloc = AllocationModel(
                    allocation_id=str(uuid.uuid4()),
                    request_id=f"HIST-REQ-{i}-{p.panchayat_id}",
                    panchayat_id=p.panchayat_id,
                    amount_allocated=Decimal(str(random.randint(8000000, 25000000))),
                    solution_id=sol_id,
                    approval_date=ts
                )
                db.add(db_alloc)
        
        db.commit()
        print("Database seeded successfully with 6 historical runs.")

    except Exception as e:
        print(f"Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
