from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.clinical import DiseaseCategory, Medication
from app.models.core import Hospital, Permission, Role, RolePermission, User

ROLE_PERMISSIONS_MAP: dict[str, list[str]] = {
    "Super Administrator": [
        "hospitals:manage",
        "staff:manage",
        "patients:read",
        "patients:write",
        "patients:cross_hospital",
        "consultations:read",
        "consultations:write",
        "diagnoses:write",
        "prescriptions:read",
        "prescriptions:write",
        "appointments:read",
        "appointments:write",
        "laboratory:read",
        "laboratory:write",
        "sync:manage",
        "analytics:read",
        "audit:read",
    ],
    "Regional Administrator": [
        "hospitals:manage",
        "staff:manage",
        "patients:read",
        "patients:cross_hospital",
        "consultations:read",
        "prescriptions:read",
        "appointments:read",
        "laboratory:read",
        "sync:manage",
        "analytics:read",
        "audit:read",
    ],
    "Hospital Administrator": [
        "staff:manage",
        "patients:read",
        "patients:write",
        "patients:cross_hospital",
        "consultations:read",
        "appointments:read",
        "appointments:write",
        "laboratory:read",
        "sync:manage",
        "analytics:read",
        "audit:read",
    ],
    "Doctor": [
        "patients:read",
        "patients:write",
        "patients:cross_hospital",
        "consultations:read",
        "consultations:write",
        "diagnoses:write",
        "prescriptions:read",
        "prescriptions:write",
        "appointments:read",
        "appointments:write",
        "laboratory:read",
        "laboratory:write",
        "analytics:read",
    ],
    "Nurse": [
        "patients:read",
        "patients:write",
        "consultations:read",
        "consultations:write",
        "prescriptions:read",
        "appointments:read",
        "appointments:write",
        "laboratory:read",
    ],
    "Receptionist": [
        "patients:read",
        "patients:write",
        "appointments:read",
        "appointments:write",
    ],
    "Laboratory Technician": [
        "patients:read",
        "laboratory:read",
        "laboratory:write",
    ],
}


def seed_initial_data(db: Session) -> None:
    # 1. Permissions
    all_perms: dict[str, Permission] = {}
    perm_codes = sorted({code for codes in ROLE_PERMISSIONS_MAP.values() for code in codes})
    for code in perm_codes:
        perm = db.query(Permission).filter(Permission.code == code).first()
        if not perm:
            perm = Permission(code=code, description=code.replace(":", " ").title())
            db.add(perm)
            db.flush()
        all_perms[code] = perm

    # 2. Roles & RolePermissions
    roles_by_name: dict[str, Role] = {}
    for role_name, codes in ROLE_PERMISSIONS_MAP.items():
        role = db.query(Role).filter(Role.name == role_name).first()
        if not role:
            role = Role(name=role_name, description=f"{role_name} role")
            db.add(role)
            db.flush()
        roles_by_name[role_name] = role
        for code in codes:
            exists = (
                db.query(RolePermission)
                .filter(RolePermission.role_id == role.id, RolePermission.permission_id == all_perms[code].id)
                .first()
            )
            if not exists:
                db.add(RolePermission(role_id=role.id, permission_id=all_perms[code].id))

    # 3. Littoral Region Hospitals
    hospitals_seed = [
        ("REGIONAL-CENTRAL", "Littoral Regional Health Coordination Center", "Regional Hub", "Wouri", "Douala I", True),
        ("HOSP-LAQUINTINIE", "Hôpital Laquintinie de Douala", "Reference Hospital", "Wouri", "Douala I", False),
        ("HOSP-BONASSAMA", "Hôpital de District de Bonassama", "District Hospital", "Wouri", "Douala IV", False),
        ("HOSP-EDEA", "Hôpital Régional Annexe d'Edéa", "Regional Annex Hospital", "Sanaga-Maritime", "Edéa I", False),
        ("HOSP-NKONGSAMBA", "Hôpital Régional de Nkongsamba", "Regional Hospital", "Moungo", "Nkongsamba I", False),
    ]
    hospitals_by_code: dict[str, Hospital] = {}
    for code, name, htype, division, subdiv, is_central in hospitals_seed:
        hosp = db.query(Hospital).filter(Hospital.code == code).first()
        if not hosp:
            hosp = Hospital(
                code=code,
                name=name,
                hospital_type=htype,
                division=division,
                subdivision=subdiv,
                is_central=is_central,
                is_active=True,
            )
            db.add(hosp)
            db.flush()
        hospitals_by_code[code] = hosp

    # 4. ICD-10 Disease Categories
    diseases_seed = [
        ("B50.9", "Plasmodium falciparum malaria, unspecified", "Infectious & Parasitic"),
        ("A01.0", "Typhoid fever", "Infectious & Parasitic"),
        ("I10", "Essential (primary) hypertension", "Cardiovascular"),
        ("E11.9", "Type 2 diabetes mellitus without complications", "Endocrine & Metabolic"),
        ("J18.9", "Pneumonia, unspecified organism", "Respiratory"),
        ("J06.9", "Acute upper respiratory infection, unspecified", "Respiratory"),
        ("A09", "Infectious gastroenteritis and colitis", "Digestive"),
        ("O80", "Encounter for full-term uncomplicated delivery", "Maternal Health"),
    ]
    for icd, name, group in diseases_seed:
        if not db.query(DiseaseCategory).filter(DiseaseCategory.icd10_code == icd).first():
            db.add(DiseaseCategory(icd10_code=icd, name=name, category_group=group))

    # 5. Medications
    meds_seed = [
        ("MED-ACT-01", "Coartem (Artemether/Lumefantrine)", "Artemether + Lumefantrine", "Tablet", "20mg/120mg"),
        ("MED-AMX-01", "Amoxicillin", "Amoxicillin", "Capsule", "500mg"),
        ("MED-PAR-01", "Paracetamol", "Acetaminophen", "Tablet", "500mg"),
        ("MED-CIP-01", "Ciprofloxacin", "Ciprofloxacin", "Tablet", "500mg"),
        ("MED-MET-01", "Metformin", "Metformin Hydrochloride", "Tablet", "850mg"),
        ("MED-AML-01", "Amlodipine", "Amlodipine Besylate", "Tablet", "5mg"),
        ("MED-ORS-01", "Oral Rehydration Salts (ORS)", "Electrolytes + Glucose", "Sachet", "20.5g"),
    ]
    for code, name, generic, form, strength in meds_seed:
        if not db.query(Medication).filter(Medication.code == code).first():
            db.add(Medication(code=code, name=name, generic_name=generic, dosage_form=form, strength=strength))

    # 6. Default Users (for all 7 roles so evaluation/testing works out of the box)
    default_pw = hash_password("Rhds@2026!")
    users_seed = [
        ("superadmin", "superadmin@rhds-littoral.cm", "Dr. Samuel Mbarga", "Super Administrator", "REGIONAL-CENTRAL"),
        ("regionaladmin", "regional@rhds-littoral.cm", "Claire Ngo Bell", "Regional Administrator", "REGIONAL-CENTRAL"),
        ("hospadmin", "admin@laquintinie.cm", "Jean-Paul Ekani", "Hospital Administrator", "HOSP-LAQUINTINIE"),
        ("doctor", "doctor@laquintinie.cm", "Dr. Nadine Fotso", "Doctor", "HOSP-LAQUINTINIE"),
        ("nurse", "nurse@laquintinie.cm", "Marie-Louise Tchoupo", "Nurse", "HOSP-LAQUINTINIE"),
        ("receptionist", "reception@laquintinie.cm", "Pauline Moukouri", "Receptionist", "HOSP-LAQUINTINIE"),
        ("labtech", "lab@laquintinie.cm", "Henriette Njoya", "Laboratory Technician", "HOSP-LAQUINTINIE"),
    ]
    for username, email, full_name, role_name, hosp_code in users_seed:
        if not db.query(User).filter(User.username == username).first():
            db.add(
                User(
                    username=username,
                    email=email,
                    password_hash=default_pw,
                    full_name=full_name,
                    role_id=roles_by_name[role_name].id,
                    hospital_id=hospitals_by_code[hosp_code].id,
                    is_active=True,
                )
            )

    db.commit()
