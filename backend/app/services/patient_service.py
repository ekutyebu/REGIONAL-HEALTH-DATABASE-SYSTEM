from datetime import date

from sqlalchemy import func, text
from sqlalchemy.orm import Session

from app.models.patient import Patient


def generate_next_regional_patient_id(db: Session) -> str:
    """Generate a globally unique regional Patient ID formatted as RHD-PAT-000001."""
    dialect = db.bind.dialect.name if db.bind else "sqlite"
    if dialect == "postgresql":
        # Ensure sequence exists if tables were created via SQLAlchemy metadata
        db.execute(text("CREATE SEQUENCE IF NOT EXISTS regional_patient_id_seq START WITH 1 INCREMENT BY 1"))
        next_val = db.execute(text("SELECT nextval('regional_patient_id_seq')")).scalar_one()
        candidate = f"RHD-PAT-{int(next_val):06d}"
        while db.query(Patient).filter(Patient.patient_id == candidate).first():
            next_val = db.execute(text("SELECT nextval('regional_patient_id_seq')")).scalar_one()
            candidate = f"RHD-PAT-{int(next_val):06d}"
        return candidate

    # Portable fallback for SQLite/other engines
    last_id = db.query(func.max(Patient.patient_id)).scalar()
    if last_id and last_id.startswith("RHD-PAT-"):
        try:
            num = int(last_id.split("-")[-1]) + 1
        except ValueError:
            num = db.query(func.count(Patient.id)).scalar() + 1
    else:
        num = 1
    return f"RHD-PAT-{num:06d}"


def find_potential_duplicates(
    db: Session,
    first_name: str,
    last_name: str,
    dob: date,
    phone: str | None = None,
) -> list[Patient]:
    """Detect possible duplicate patient registrations by name + DOB or phone."""
    fn = first_name.strip().lower()
    ln = last_name.strip().lower()

    matches = (
        db.query(Patient)
        .filter(
            func.lower(Patient.first_name) == fn,
            func.lower(Patient.last_name) == ln,
            Patient.date_of_birth == dob,
        )
        .all()
    )
    if phone and phone.strip():
        phone_matches = db.query(Patient).filter(Patient.phone == phone.strip()).all()
        seen_ids = {p.id for p in matches}
        for pm in phone_matches:
            if pm.id not in seen_ids:
                matches.append(pm)
    return matches
