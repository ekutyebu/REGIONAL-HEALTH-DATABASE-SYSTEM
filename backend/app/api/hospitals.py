import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_permissions
from app.models.core import Doctor, Hospital, Nurse, Staff, User
from app.models.sync_audit import AuditLog
from app.schemas.clinical import HospitalCreate, HospitalOut, HospitalUpdate, StaffCreate, StaffOut

router = APIRouter(tags=["Hospitals & Staff"])


@router.get("/hospitals", response_model=list[HospitalOut])
def list_hospitals(
    include_inactive: bool = False,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Hospital)
    if not include_inactive:
        q = q.filter(Hospital.is_active.is_(True))
    return q.order_by(Hospital.is_central.desc(), Hospital.name.asc()).all()


@router.post("/hospitals", response_model=HospitalOut, status_code=status.HTTP_201_CREATED)
def create_hospital(
    payload: HospitalCreate,
    current_user: User = Depends(require_permissions("hospitals:manage")),
    db: Session = Depends(get_db),
):
    if db.query(Hospital).filter(Hospital.code == payload.code).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Hospital code already exists")
    hosp = Hospital(**payload.model_dump())
    db.add(hosp)
    db.flush()
    db.add(
        AuditLog(
            user_id=current_user.id,
            hospital_id=current_user.hospital_id,
            action="hospital.created",
            entity_type="hospital",
            entity_id=str(hosp.id),
            details={"code": hosp.code, "name": hosp.name},
        )
    )
    db.commit()
    db.refresh(hosp)
    return hosp


@router.patch("/hospitals/{hospital_id}", response_model=HospitalOut)
def update_hospital(
    hospital_id: uuid.UUID,
    payload: HospitalUpdate,
    current_user: User = Depends(require_permissions("hospitals:manage")),
    db: Session = Depends(get_db),
):
    hosp = db.query(Hospital).filter(Hospital.id == hospital_id).first()
    if not hosp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hospital not found")
    for key, val in payload.model_dump(exclude_unset=True).items():
        setattr(hosp, key, val)
    db.add(
        AuditLog(
            user_id=current_user.id,
            hospital_id=current_user.hospital_id,
            action="hospital.updated",
            entity_type="hospital",
            entity_id=str(hosp.id),
        )
    )
    db.commit()
    db.refresh(hosp)
    return hosp


@router.get("/staff", response_model=list[StaffOut])
def list_staff(
    hospital_id: uuid.UUID | None = None,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Staff)
    if hospital_id:
        q = q.filter(Staff.hospital_id == hospital_id)
    rows = q.order_by(Staff.last_name.asc()).all()
    return [
        StaffOut(
            id=s.id,
            hospital_id=s.hospital_id,
            hospital_name=s.hospital.name if s.hospital else None,
            staff_code=s.staff_code,
            first_name=s.first_name,
            last_name=s.last_name,
            role_title=s.role_title,
            phone=s.phone,
            email=s.email,
            department=s.department,
            is_active=s.is_active,
        )
        for s in rows
    ]


@router.post("/staff", response_model=StaffOut, status_code=status.HTTP_201_CREATED)
def create_staff(
    payload: StaffCreate,
    current_user: User = Depends(require_permissions("staff:manage")),
    db: Session = Depends(get_db),
):
    if db.query(Staff).filter(Staff.staff_code == payload.staff_code).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Staff code already exists")
    hosp = db.query(Hospital).filter(Hospital.id == payload.hospital_id).first()
    if not hosp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hospital not found")

    staff = Staff(
        hospital_id=payload.hospital_id,
        staff_code=payload.staff_code,
        first_name=payload.first_name,
        last_name=payload.last_name,
        role_title=payload.role_title,
        phone=payload.phone,
        email=payload.email,
        department=payload.department,
    )
    db.add(staff)
    db.flush()

    if payload.role_title.lower() == "doctor" and payload.license_number:
        db.add(
            Doctor(
                staff_id=staff.id,
                license_number=payload.license_number,
                specialization=payload.specialization or "General Practice",
            )
        )
    elif payload.role_title.lower() == "nurse" and payload.license_number:
        db.add(Nurse(staff_id=staff.id, license_number=payload.license_number, ward=payload.ward))

    db.add(
        AuditLog(
            user_id=current_user.id,
            hospital_id=current_user.hospital_id,
            action="staff.created",
            entity_type="staff",
            entity_id=str(staff.id),
            details={"staff_code": staff.staff_code, "role_title": staff.role_title},
        )
    )
    db.commit()
    db.refresh(staff)
    return StaffOut(
        id=staff.id,
        hospital_id=staff.hospital_id,
        hospital_name=hosp.name,
        staff_code=staff.staff_code,
        first_name=staff.first_name,
        last_name=staff.last_name,
        role_title=staff.role_title,
        phone=staff.phone,
        email=staff.email,
        department=staff.department,
        is_active=staff.is_active,
    )
