"""
Patient History Integration, AI Relevance Search, AI Medical History Summary,
and Department / Hospital Recommendation Service.
"""

import json
from typing import List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
import models

DEPARTMENT_RULES = [
    {"keywords": ["skin", "rash", "itching", "red patches"], "department": "Dermatology"},
    {"keywords": ["chest pain", "heart", "palpitation"], "department": "Cardiology"},
    {"keywords": ["stomach pain", "vomiting", "nausea", "acidity"], "department": "Gastroenterology"},
    {"keywords": ["joint pain", "swelling", "bone", "back pain"], "department": "Orthopedics"},
    {"keywords": ["vision", "eye"], "department": "Ophthalmology"},
    {"keywords": ["headache", "dizziness", "seizure", "weakness"], "department": "Neurology"},
    {"keywords": ["fever", "cough", "sore throat", "cold", "fatigue"], "department": "General Medicine"},
]


def recommend_department(symptoms: List[str], normalized_text: str) -> Dict[str, str]:
    lower_text = (normalized_text + " " + " ".join(symptoms)).lower()
    for rule in DEPARTMENT_RULES:
        if any(kw in lower_text for kw in rule["keywords"]):
            dept = rule["department"]
            return {
                "department": dept,
                "reason": f"Based on the symptoms you entered, {dept} may be an appropriate department.",
                "disclaimer": "This is a department recommendation based on your entered symptoms, not a medical diagnosis.",
            }
    return {
        "department": "General Medicine",
        "reason": "Based on the symptoms you entered, General Medicine may be an appropriate starting department.",
        "disclaimer": "This is a department recommendation based on your entered symptoms, not a medical diagnosis.",
    }


async def get_patient_history_and_summary(
    db: AsyncSession,
    patient_id: int,
    current_symptoms: List[str],
    duration: str,
    original_statement: str,
) -> Dict[str, Any]:
    # Fetch previous visits
    visits_res = await db.execute(
        select(models.Visit)
        .where(models.Visit.patient_id == patient_id)
        .order_by(models.Visit.visit_date.desc())
    )
    visits = visits_res.scalars().all()

    current_lower = {s.lower() for s in current_symptoms}
    relevant_visits = []
    all_prescriptions = []
    all_tests = []

    for v in visits:
        # Symptoms for this visit
        sym_res = await db.execute(
            select(models.SymptomRecord).where(models.SymptomRecord.visit_id == v.id)
        )
        sym_records = sym_res.scalars().all()
        visit_symptoms: List[str] = []
        for sr in sym_records:
            try:
                visit_symptoms.extend(json.loads(sr.symptoms_json or "[]"))
            except Exception:
                pass

        # Prescriptions for this visit
        presc_res = await db.execute(
            select(models.Prescription).where(models.Prescription.visit_id == v.id)
        )
        prescs = presc_res.scalars().all()
        visit_prescs = [
            {
                "medicine": p.medicine_name,
                "dosage": p.dosage_info,
                "date": p.prescribed_date.strftime("%d %B %Y") if p.prescribed_date else "Unknown",
                "status": p.status,
            }
            for p in prescs
        ]
        all_prescriptions.extend(visit_prescs)

        # Tests & equipment for this visit
        test_res = await db.execute(
            select(models.MedicalTest).where(models.MedicalTest.visit_id == v.id)
        )
        tests = test_res.scalars().all()
        visit_tests = []
        for t in tests:
            eq_res = await db.execute(
                select(models.EquipmentUsage).where(models.EquipmentUsage.test_id == t.id)
            )
            eq = eq_res.scalars().first()
            t_dict = {
                "test_name": t.test_name,
                "date": t.test_date.strftime("%d %B %Y") if t.test_date else "Unknown",
                "report_status": t.report_status,
                "report_summary": t.report_summary or "Available",
                "equipment": eq.equipment_name if eq else None,
            }
            visit_tests.append(t_dict)
            all_tests.append(t_dict)

        # Procedures & equipment
        proc_res = await db.execute(
            select(models.MedicalProcedure).where(models.MedicalProcedure.visit_id == v.id)
        )
        procs = proc_res.scalars().all()
        visit_procs = []
        for pr in procs:
            eq_res = await db.execute(
                select(models.EquipmentUsage).where(models.EquipmentUsage.procedure_id == pr.id)
            )
            eq = eq_res.scalars().first()
            visit_procs.append({
                "procedure_name": pr.procedure_name,
                "date": pr.procedure_date.strftime("%d %B %Y") if pr.procedure_date else "Unknown",
                "equipment": eq.equipment_name if eq else None,
                "notes": pr.notes,
            })

        # Doctor notes
        notes_res = await db.execute(
            select(models.DoctorNote).where(models.DoctorNote.visit_id == v.id)
        )
        notes = [n.note_text for n in notes_res.scalars().all()]

        # Relevance check: overlap between current symptoms and previous visit symptoms/complaint
        visit_lower = {vs.lower() for vs in visit_symptoms}
        complaint_lower = (v.chief_complaint or "").lower()
        is_relevant = bool(current_lower & visit_lower) or any(
            cs in complaint_lower for cs in current_lower
        )

        relevant_visits.append({
            "visit_id": v.id,
            "visit_date": v.visit_date,
            "department_name": v.department_name,
            "chief_complaint": v.chief_complaint or "",
            "symptoms": visit_symptoms,
            "prescriptions": visit_prescs,
            "tests": visit_tests,
            "procedures": visit_procs,
            "doctor_notes": notes,
            "is_relevant": is_relevant,
        })

    # Prioritize relevant visits first
    relevant_visits.sort(key=lambda x: (not x["is_relevant"], x["visit_date"]), reverse=False)
    relevant_only = [rv for rv in relevant_visits if rv["is_relevant"]]

    # Build AI-Assisted Patient Summary (strictly non-diagnostic)
    sym_str = ", ".join(current_symptoms)
    dur_str = f"for {duration}" if duration != "Not provided" else "with duration not specified"
    summary_parts = [f"The patient reports {sym_str} {dur_str}."]

    if relevant_only:
        summary_parts.append(
            f"A similar symptom was recorded during {len(relevant_only)} previous visit(s) "
            f"(most recently in {relevant_only[0]['department_name']})."
        )
    elif visits:
        summary_parts.append(
            f"The patient has {len(visits)} previous hospital visit(s) on record."
        )
    else:
        summary_parts.append("No previous hospital visits are on record.")

    if all_prescriptions:
        summary_parts.append("Previous prescription records are available in the patient's medical history.")
    if all_tests:
        summary_parts.append("Previous test records are available for review.")

    summary_parts.append("The current symptoms should be evaluated by the attending doctor.")
    ai_summary = " ".join(summary_parts)

    return {
        "relevant_previous_visits": relevant_visits,
        "previous_prescriptions": all_prescriptions,
        "previous_tests": all_tests,
        "ai_generated_summary": ai_summary,
    }


async def recommend_hospitals(
    db: AsyncSession, department_name: str
) -> List[Dict[str, Any]]:
    hospitals_res = await db.execute(select(models.Hospital))
    hospitals = hospitals_res.scalars().all()

    recommendations = []
    for h in hospitals:
        reasons = [
            f"{department_name} department available",
            f"Distance: {h.distance_km} km",
            f"Rating: {h.rating}/5.0",
            f"Hours: {h.operating_hours}",
        ]
        recommendations.append({
            "id": h.id,
            "name": h.name,
            "location": h.location or "City Center",
            "distance_km": h.distance_km,
            "rating": h.rating,
            "facilities": h.facilities,
            "operating_hours": h.operating_hours,
            "reasons": reasons,
        })

    # Sort by rating desc, distance asc
    recommendations.sort(key=lambda x: (-x["rating"], x["distance_km"]))
    return recommendations
