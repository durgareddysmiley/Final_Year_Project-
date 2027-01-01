from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

from database import get_db
import models

router = APIRouter(
    prefix="/patients",
    tags=["patients"]
)

# ─── Schemas ──────────────────────────────────────────────
class PrescriptionOut(BaseModel):
    id: int
    medicine_name: str
    dosage: Optional[str]
    frequency: Optional[str]
    duration_days: Optional[int]
    notes: Optional[str]
    class Config: from_attributes = True

class EquipmentOut(BaseModel):
    id: int
    equipment_name: str
    result_summary: Optional[str]
    performed_at: Optional[datetime]
    class Config: from_attributes = True

class VisitSummary(BaseModel):
    appointment_id: int
    visit_date: datetime
    symptoms: Optional[str]
    department: Optional[str]
    ai_priority: Optional[str]
    final_priority: Optional[str]
    diagnosis: Optional[str]
    doctor_notes: Optional[str]
    follow_up_required: Optional[bool]
    follow_up_date: Optional[datetime]
    prescriptions: List[PrescriptionOut] = []
    equipment_used: List[EquipmentOut] = []

class PatientProfile(BaseModel):
    user_id: int
    full_name: str
    age: Optional[int]
    gender: Optional[str]
    blood_group: Optional[str]
    allergies: Optional[str]
    chronic_conditions: Optional[str]
    emergency_contact: Optional[str]

class PatientHistoryResponse(BaseModel):
    profile: PatientProfile
    total_visits: int
    visits: List[VisitSummary]
    ai_patterns: List[str]

# ─── AI Pattern Analyzer ──────────────────────────────────
def analyze_patterns(visits: List[VisitSummary]) -> List[str]:
    patterns = []
    if not visits:
        return patterns

    # 1. Emergency frequency
    emergency_count = sum(1 for v in visits if v.final_priority == "EMERGENCY" or v.ai_priority == "EMERGENCY")
    if emergency_count >= 2:
        patterns.append(f"⚠️ High-risk: Patient has had {emergency_count} EMERGENCY visits — monitor closely.")

    # 2. Recurring symptoms
    symptom_words = {}
    for v in visits:
        if v.symptoms:
            for word in v.symptoms.lower().split():
                if len(word) > 4:
                    symptom_words[word] = symptom_words.get(word, 0) + 1
    recurring = [word for word, count in symptom_words.items() if count >= 2]
    if recurring:
        patterns.append(f"🔁 Recurring symptoms detected: {', '.join(recurring[:5])}.")

    # 3. Visit frequency
    if len(visits) >= 5:
        patterns.append(f"📈 Frequent visitor: {len(visits)} visits recorded — potential chronic condition.")

    # 4. Follow-up compliance
    follow_ups = [v for v in visits if v.follow_up_required]
    if len(follow_ups) >= 2:
        patterns.append(f"📋 Multiple follow-ups required ({len(follow_ups)}) — ensure compliance tracking.")

    # 5. Escalating priority
    if len(visits) >= 3:
        recent = visits[:3]
        prio_map = {"NORMAL": 1, "URGENT": 2, "EMERGENCY": 3}
        scores = [prio_map.get(v.final_priority or v.ai_priority or "NORMAL", 1) for v in recent]
        if scores[0] > scores[-1]:
            patterns.append("📉 Priority escalating over recent visits — patient condition may be worsening.")

    # 6. Cardiac flag
    cardiac_keywords = ["chest", "heart", "cardiac", "ecg", "echo", "palpitation"]
    cardiac_hits = sum(
        1 for v in visits
        if v.symptoms and any(k in v.symptoms.lower() for k in cardiac_keywords)
    )
    if cardiac_hits >= 2:
        patterns.append(f"❤️ Repeated cardiac-related symptoms ({cardiac_hits} visits) — Cardiology review advised.")

    # 7. No diagnosis recorded warning
    no_diagnosis = sum(1 for v in visits if not v.diagnosis)
    if no_diagnosis > 0:
        patterns.append(f"📝 {no_diagnosis} visit(s) have no recorded diagnosis — medical record incomplete.")

    if not patterns:
        patterns.append("✅ No significant recurring patterns detected in visit history.")

    return patterns

# ─── Endpoints ────────────────────────────────────────────
@router.get("/{patient_user_id}/history", response_model=PatientHistoryResponse)
async def get_patient_history(patient_user_id: int, db: AsyncSession = Depends(get_db)):
    # 1. Fetch user
    user_q = await db.execute(select(models.User).where(models.User.id == patient_user_id))
    user = user_q.scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="Patient not found")

    # 2. Fetch patient profile
    pat_q = await db.execute(select(models.Patient).where(models.Patient.user_id == patient_user_id))
    patient = pat_q.scalars().first()

    profile = PatientProfile(
        user_id=user.id,
        full_name=user.full_name,
        age=patient.age if patient else None,
        gender=patient.gender if patient else None,
        blood_group=patient.blood_group if patient else None,
        allergies=patient.allergies if patient else None,
        chronic_conditions=patient.chronic_conditions if patient else None,
        emergency_contact=patient.emergency_contact if patient else None,
    )

    # 3. Fetch all appointments for patient ordered by newest first
    apt_q = await db.execute(
        select(models.Appointment).where(
            models.Appointment.patient_id == patient_user_id
        ).order_by(models.Appointment.scheduled_time.desc())
    )
    appointments = apt_q.scalars().all()

    # 4. For each appointment fetch medical record with prescriptions + equipment
    visits: List[VisitSummary] = []
    for apt in appointments:
        dept_name = None
        if apt.hospital_id:
            # Try get dept via doctor
            doc_q = await db.execute(select(models.Doctor).where(models.Doctor.id == apt.doctor_id))
            doc = doc_q.scalars().first()
            if doc and doc.department_id:
                dept_q = await db.execute(select(models.Department).where(models.Department.id == doc.department_id))
                dept = dept_q.scalars().first()
                if dept:
                    dept_name = dept.name

        # Fetch medical record
        rec_q = await db.execute(
            select(models.MedicalRecord).where(
                models.MedicalRecord.appointment_id == apt.id
            )
        )
        record = rec_q.scalars().first()

        prescriptions = []
        equipment_list = []

        if record:
            # Fetch prescriptions
            p_q = await db.execute(
                select(models.Prescription).where(models.Prescription.record_id == record.id)
            )
            prescriptions = [PrescriptionOut.model_validate(p) for p in p_q.scalars().all()]

            # Fetch equipment
            e_q = await db.execute(
                select(models.EquipmentUsed).where(models.EquipmentUsed.record_id == record.id)
            )
            equipment_list = [EquipmentOut.model_validate(e) for e in e_q.scalars().all()]

        visits.append(VisitSummary(
            appointment_id=apt.id,
            visit_date=apt.scheduled_time,
            symptoms=apt.symptoms,
            department=dept_name,
            ai_priority=apt.ai_priority.value if apt.ai_priority else None,
            final_priority=apt.final_priority.value if apt.final_priority else None,
            diagnosis=record.diagnosis if record else None,
            doctor_notes=record.doctor_notes if record else None,
            follow_up_required=record.follow_up_required if record else None,
            follow_up_date=record.follow_up_date if record else None,
            prescriptions=prescriptions,
            equipment_used=equipment_list,
        ))

    ai_patterns = analyze_patterns(visits)

    return PatientHistoryResponse(
        profile=profile,
        total_visits=len(visits),
        visits=visits,
        ai_patterns=ai_patterns,
    )

@router.post("/{patient_user_id}/medical-record")
async def create_medical_record(
    patient_user_id: int,
    appointment_id: int,
    doctor_id: int,
    diagnosis: str,
    doctor_notes: str = "",
    follow_up_required: bool = False,
    follow_up_date: Optional[datetime] = None,
    db: AsyncSession = Depends(get_db)
):
    # Prevent duplicate records
    existing = await db.execute(
        select(models.MedicalRecord).where(models.MedicalRecord.appointment_id == appointment_id)
    )
    if existing.scalars().first():
        raise HTTPException(status_code=400, detail="Medical record already exists for this appointment")

    record = models.MedicalRecord(
        appointment_id=appointment_id,
        patient_id=patient_user_id,
        doctor_id=doctor_id,
        diagnosis=diagnosis,
        doctor_notes=doctor_notes,
        follow_up_required=follow_up_required,
        follow_up_date=follow_up_date
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return {"message": "Medical record created", "record_id": record.id}

@router.post("/medical-record/{record_id}/prescription")
async def add_prescription(
    record_id: int,
    medicine_name: str,
    dosage: str = "",
    frequency: str = "",
    duration_days: int = 0,
    notes: str = "",
    db: AsyncSession = Depends(get_db)
):
    rec_q = await db.execute(select(models.MedicalRecord).where(models.MedicalRecord.id == record_id))
    if not rec_q.scalars().first():
        raise HTTPException(status_code=404, detail="Medical record not found")

    rx = models.Prescription(
        record_id=record_id,
        medicine_name=medicine_name,
        dosage=dosage,
        frequency=frequency,
        duration_days=duration_days,
        notes=notes
    )
    db.add(rx)
    await db.commit()
    return {"message": "Prescription added"}

@router.post("/medical-record/{record_id}/equipment")
async def add_equipment(
    record_id: int,
    equipment_name: str,
    result_summary: str = "",
    db: AsyncSession = Depends(get_db)
):
    rec_q = await db.execute(select(models.MedicalRecord).where(models.MedicalRecord.id == record_id))
    if not rec_q.scalars().first():
        raise HTTPException(status_code=404, detail="Medical record not found")

    eq = models.EquipmentUsed(
        record_id=record_id,
        equipment_name=equipment_name,
        result_summary=result_summary
    )
    db.add(eq)
    await db.commit()
    return {"message": "Equipment record added"}
