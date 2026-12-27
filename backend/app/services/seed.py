from sqlalchemy.orm import Session

from app.api.routes.records import _anchor_record_internal
from app.core.config import get_settings
from app.models.record import GovernmentRecord
from app.models.user import User
from app.schemas.record import RecordCreate
from app.services.auth import (
    ROLE_AUDITOR,
    ROLE_DEPARTMENT_ADMIN,
    ROLE_ISSUING_OFFICER,
    hash_password,
)

SYNTHETIC_DEMO_RECORDS = [
    RecordCreate(
        title="Domicile & Residence Certificate — Ward 14 (Synthetic Demo)",
        department="State Revenue & Land Records",
        category="Certificate",
        issued_by="Office of the Sub-Divisional Magistrate (Demo)",
        recipient_name="Aarav Sharma (Synthetic Demo)",
        summary="Official domicile certificate issued for educational scholarship verification. Synthetic demonstration record.",
        metadata={"certificate_type": "Domicile", "district": "Jaipur-Demo", "valid_until": "2031-12-31"},
    ),
    RecordCreate(
        title="Digital Land Mutation & Khatauni Extract — Plot 402/B",
        department="State Revenue & Land Records",
        category="Land Record",
        issued_by="Tehsildar Land Registry Authority (Demo)",
        recipient_name="Kaveri Agro Cooperative (Synthetic Demo)",
        summary="Mutation entry #402-B recorded following verified sale deed registration. Synthetic demonstration record.",
        metadata={"khasra_no": "402/B", "area_hectares": "1.45", "village": "Sanganer-Demo"},
    ),
    RecordCreate(
        title="Food Safety & Standards State Licence — FSS-2026-881",
        department="Ministry of Health & Family Welfare",
        category="Licence",
        issued_by="State Food Safety Commissionerate (Demo)",
        recipient_name="Narmada Dairy Producers Ltd. (Synthetic Demo)",
        summary="State manufacturing and packaging licence granted under FSSAI compliance norms. Synthetic demonstration record.",
        metadata={"licence_no": "FSS-2026-881", "tier": "State-Manufacturing"},
    ),
    RecordCreate(
        title="RTI Act 2005 Reply — District Solar Streetlight Expenditure",
        department="Ministry of Electronics & IT",
        category="RTI Reply",
        issued_by="Central Public Information Officer (CPIO-Demo)",
        recipient_name="Citizen Applicant #RTI-9042 (Synthetic Demo)",
        summary="Itemized public disclosure of tender amounts, vendor milestones, and utilization certificates for FY 2025-26.",
        metadata={"rti_reg_no": "RTI/MEITY/2026/9042", "disposal_days": "18"},
    ),
    RecordCreate(
        title="Academic Degree Credential — B.Tech Computer Science (2026)",
        department="Ministry of Education",
        category="Certificate",
        issued_by="National Academic Depository Cell (Demo)",
        recipient_name="Diya Verma (Synthetic Demo)",
        summary="Verified university degree credential anchored for employer and international attestation.",
        metadata={"roll_no": "DEMO-CS-2026-108", "honours": "First Class"},
    ),
    RecordCreate(
        title="Amended Food Safety Licence — Updated Cold-Storage Capacity",
        department="Ministry of Health & Family Welfare",
        category="Licence",
        issued_by="State Food Safety Commissionerate (Demo)",
        recipient_name="Narmada Dairy Producers Ltd. (Synthetic Demo)",
        summary="Linked amendment updating cold-storage capacity from 20 MT to 35 MT; original record remains immutable in log.",
        metadata={"licence_no": "FSS-2026-881", "amendment_reason": "Capacity Expansion"},
        record_action="AMENDED",
        parent_record_number="BTL-2026-000003",
    ),
]


def seed_demo_records_if_empty(db: Session) -> int:
    """Populate realistic synthetic government records if the database is empty."""
    existing_count = db.query(GovernmentRecord).count()
    if existing_count > 0:
        return 0

    created = 0
    for payload in SYNTHETIC_DEMO_RECORDS:
        _anchor_record_internal(payload, db)
        created += 1
    return created


def seed_demo_users_if_empty(db: Session) -> int:
    """Populate synthetic dev users ONLY in local/dev environments when users table is empty."""
    settings = get_settings()
    if settings.APP_ENV.strip().lower() not in {"development", "dev", "local", "test"}:
        return 0
    if db.query(User).count() > 0:
        return 0

    dev_pw = settings.DEMO_USER_PASSWORD.strip() or "DemoPass#2026"
    pw_hash = hash_password(dev_pw)
    demo_users = [
        User(
            username="officer.revenue",
            full_name="Synthetic Revenue Officer (Demo)",
            department="State Revenue & Land Records",
            role=ROLE_ISSUING_OFFICER,
            password_hash=pw_hash,
        ),
        User(
            username="officer.education",
            full_name="Synthetic Education Officer (Demo)",
            department="Ministry of Education",
            role=ROLE_ISSUING_OFFICER,
            password_hash=pw_hash,
        ),
        User(
            username="admin.revenue",
            full_name="Synthetic Revenue Admin (Demo)",
            department="State Revenue & Land Records",
            role=ROLE_DEPARTMENT_ADMIN,
            password_hash=pw_hash,
        ),
        User(
            username="auditor.demo",
            full_name="Synthetic Public Auditor (Demo)",
            department="Independent Audit Cell (Demo)",
            role=ROLE_AUDITOR,
            password_hash=pw_hash,
        ),
    ]
    for u in demo_users:
        db.add(u)
    db.commit()
    return len(demo_users)
