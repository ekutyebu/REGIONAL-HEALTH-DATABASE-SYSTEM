import csv
import io
import uuid
from datetime import date

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_permissions
from app.models.clinical import Appointment, Consultation, Diagnosis, LaboratoryRequest
from app.models.core import Hospital, Staff, User
from app.models.patient import Patient
from app.models.sync_audit import RecordConflict, SynchronizationQueue

router = APIRouter(prefix="/analytics", tags=["Regional Analytics & Exports"])


@router.get("/dashboard")
def get_dashboard_stats(
    hospital_id: uuid.UUID | None = None,
    division: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    hosp_q = db.query(Hospital).filter(Hospital.is_active.is_(True))
    if division:
        hosp_q = hosp_q.filter(Hospital.division == division)
    active_hospitals = hosp_q.all()
    hosp_ids = [h.id for h in active_hospitals]
    if hospital_id:
        hosp_ids = [hospital_id]

    p_q = db.query(Patient).filter(Patient.is_active.is_(True))
    c_q = db.query(Consultation)
    a_q = db.query(Appointment).filter(Appointment.status.in_(["scheduled", "confirmed"]))
    l_q = db.query(LaboratoryRequest).filter(LaboratoryRequest.status.in_(["pending", "in_progress"]))
    s_q = db.query(Staff).filter(Staff.is_active.is_(True))

    if hospital_id or division:
        p_q = p_q.filter(Patient.registration_hospital_id.in_(hosp_ids))
        c_q = c_q.filter(Consultation.hospital_id.in_(hosp_ids))
        a_q = a_q.filter(Appointment.hospital_id.in_(hosp_ids))
        l_q = l_q.filter(LaboratoryRequest.hospital_id.in_(hosp_ids))
        s_q = s_q.filter(Staff.hospital_id.in_(hosp_ids))

    if start_date:
        c_q = c_q.filter(func.date(Consultation.consultation_date) >= start_date)
    if end_date:
        c_q = c_q.filter(func.date(Consultation.consultation_date) <= end_date)

    # Disease distribution from real diagnoses
    diag_rows = (
        db.query(Diagnosis.diagnosis_name, func.count(Diagnosis.id))
        .group_by(Diagnosis.diagnosis_name)
        .order_by(func.count(Diagnosis.id).desc())
        .limit(8)
        .all()
    )

    # Hospital activity breakdown
    hospital_stats = []
    for h in active_hospitals:
        pat_count = db.query(Patient).filter(Patient.registration_hospital_id == h.id).count()
        con_count = db.query(Consultation).filter(Consultation.hospital_id == h.id).count()
        hospital_stats.append(
            {
                "hospital_id": str(h.id),
                "hospital_name": h.name,
                "division": h.division,
                "patients": pat_count,
                "consultations": con_count,
            }
        )

    return {
        "totals": {
            "patients": p_q.count(),
            "hospitals": len(active_hospitals),
            "staff": s_q.count(),
            "consultations": c_q.count(),
            "upcoming_appointments": a_q.count(),
            "pending_lab_requests": l_q.count(),
            "pending_sync": db.query(SynchronizationQueue).filter(SynchronizationQueue.status == "pending").count(),
            "pending_conflicts": db.query(RecordConflict).filter(RecordConflict.resolution_status == "pending").count(),
        },
        "disease_distribution": [{"disease": name, "count": cnt} for name, cnt in diag_rows],
        "hospital_activity": hospital_stats,
    }


@router.get("/export/csv")
def export_regional_csv(
    _: User = Depends(require_permissions("analytics:read")),
    db: Session = Depends(get_db),
):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Hospital Code", "Hospital Name", "Division", "Registered Patients", "Consultations", "Pending Labs"])

    for h in db.query(Hospital).filter(Hospital.is_active.is_(True)).order_by(Hospital.name.asc()).all():
        pats = db.query(Patient).filter(Patient.registration_hospital_id == h.id).count()
        cons = db.query(Consultation).filter(Consultation.hospital_id == h.id).count()
        labs = (
            db.query(LaboratoryRequest)
            .filter(LaboratoryRequest.hospital_id == h.id, LaboratoryRequest.status == "pending")
            .count()
        )
        writer.writerow([h.code, h.name, h.division, pats, cons, labs])

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=rhds_littoral_regional_report.csv"},
    )


@router.get("/export/pdf")
def export_regional_pdf(
    _: User = Depends(require_permissions("analytics:read")),
    db: Session = Depends(get_db),
):
    buf = io.BytesIO()
    pdf = canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(40, height - 50, "REGIONAL HEALTH DATABASE SYSTEM (RHDS)")
    pdf.setFont("Helvetica", 11)
    pdf.drawString(40, height - 70, "Littoral Region of Cameroon — Aggregated Regional Health Report")
    pdf.line(40, height - 80, width - 40, height - 80)

    y = height - 110
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(40, y, "Hospital")
    pdf.drawString(280, y, "Division")
    pdf.drawString(390, y, "Patients")
    pdf.drawString(460, y, "Consultations")
    y -= 20

    pdf.setFont("Helvetica", 10)
    for h in db.query(Hospital).filter(Hospital.is_active.is_(True)).order_by(Hospital.name.asc()).all():
        pats = db.query(Patient).filter(Patient.registration_hospital_id == h.id).count()
        cons = db.query(Consultation).filter(Consultation.hospital_id == h.id).count()
        pdf.drawString(40, y, h.name[:38])
        pdf.drawString(280, y, h.division[:16])
        pdf.drawString(400, y, str(pats))
        pdf.drawString(480, y, str(cons))
        y -= 18
        if y < 60:
            pdf.showPage()
            y = height - 50

    pdf.save()
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=rhds_littoral_regional_report.pdf"},
    )
