import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import Optional

from database import get_db
import models, schemas, auth
from services.translator import normalize_to_english
from services.symptom_extractor import extract_structured_symptoms
from services.history_service import (
    recommend_department,
    get_patient_history_and_summary,
    recommend_hospitals,
)

router = APIRouter(prefix="/ai", tags=["AI Health Assistant"])


@router.post("/analyze-symptoms", response_model=schemas.MedicalSummaryResponse)
async def analyze_symptoms(
    request: schemas.SymptomAnalysisRequest,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[models.User] = Depends(auth.get_current_user),
):
    if not request.is_confirmed:
        raise HTTPException(
            status_code=400,
            detail="Please confirm the transcribed or typed text before AI analysis.",
        )

    patient_id = current_user.id if current_user else 1

    # 1. Store VoiceInput record if voice was used (no raw audio stored)
    if request.input_method == "voice":
        voice_record = models.VoiceInput(
            patient_id=patient_id,
            original_language=request.language,
            transcribed_text=request.transcribed_text or request.text,
            input_method="voice",
            confirmation_status="confirmed",
        )
        db.add(voice_record)

    # 2. Multilingual normalization
    normalized_text, detected_lang = normalize_to_english(request.text, request.language)

    # 3. Structured symptom extraction + Emergency safety notice (NO priority scoring)
    structured = extract_structured_symptoms(
        normalized_text=normalized_text,
        original_text=request.text,
        language=detected_lang,
        transcribed_text=request.transcribed_text,
    )

    # 4. Save SymptomRecord
    sym_record = models.SymptomRecord(
        patient_id=patient_id,
        symptoms_json=json.dumps(structured["symptoms"]),
        duration=structured["duration"],
        severity_if_provided=structured["severity_if_provided"],
        language=detected_lang,
        previous_visit_mentioned=structured["previous_visit_mentioned"],
        original_text=request.text,
        transcribed_text=request.transcribed_text,
    )
    db.add(sym_record)

    # 5. Retrieve patient history & generate AI-assisted summary
    history_data = await get_patient_history_and_summary(
        db=db,
        patient_id=patient_id,
        current_symptoms=structured["symptoms"],
        duration=structured["duration"],
        original_statement=request.text,
    )

    # 6. Department & Hospital recommendations
    dept_rec = recommend_department(structured["symptoms"], normalized_text)
    hosp_recs = await recommend_hospitals(db, dept_rec["department"])

    # 7. Save MedicalSummary
    summary_record = models.MedicalSummary(
        patient_id=patient_id,
        current_symptoms=json.dumps(structured["symptoms"]),
        relevant_previous_visits=json.dumps(
            [v["visit_id"] for v in history_data["relevant_previous_visits"] if v["is_relevant"]]
        ),
        relevant_previous_symptoms=json.dumps(structured["symptoms"]),
        previous_prescriptions=json.dumps(history_data["previous_prescriptions"]),
        previous_tests=json.dumps(history_data["previous_tests"]),
        ai_generated_summary=history_data["ai_generated_summary"],
        original_patient_statement=request.text,
    )
    db.add(summary_record)
    await db.commit()

    return schemas.MedicalSummaryResponse(
        patient_id=patient_id,
        current_symptoms=structured["symptoms"],
        duration=structured["duration"],
        relevant_previous_visits=history_data["relevant_previous_visits"],
        previous_prescriptions=history_data["previous_prescriptions"],
        previous_tests=history_data["previous_tests"],
        ai_generated_summary=history_data["ai_generated_summary"],
        original_patient_statement=request.text,
        transcribed_text=request.transcribed_text,
        language=detected_lang,
        department_recommendation=schemas.DepartmentRecommendation(**dept_rec),
        hospital_recommendations=[schemas.HospitalRecommendation(**h) for h in hosp_recs],
        emergency_safety_notice=structured["emergency_safety_notice"],
    )


@router.get("/patient-history/{patient_id}")
async def get_patient_history(
    patient_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    # Privacy & RBAC: patients can only view their own records; doctors/admins can view authorized records
    if current_user.role == models.RoleEnum.PATIENT and current_user.id != patient_id:
        raise HTTPException(status_code=403, detail="Not authorized to view another patient's records.")

    # Get latest MedicalSummary if any
    sum_res = await db.execute(
        select(models.MedicalSummary)
        .where(models.MedicalSummary.patient_id == patient_id)
        .order_by(models.MedicalSummary.generated_timestamp.desc())
    )
    latest_summary = sum_res.scalars().first()

    history = await get_patient_history_and_summary(
        db=db,
        patient_id=patient_id,
        current_symptoms=json.loads(latest_summary.current_symptoms) if latest_summary else [],
        duration="Not provided",
        original_statement=latest_summary.original_patient_statement if latest_summary else "",
    )
    return {
        "patient_id": patient_id,
        "latest_summary": {
            "ai_generated_summary": latest_summary.ai_generated_summary if latest_summary else "No recent AI summary.",
            "original_patient_statement": latest_summary.original_patient_statement if latest_summary else "",
            "current_symptoms": json.loads(latest_summary.current_symptoms) if latest_summary else [],
        },
        "timeline": history["relevant_previous_visits"],
        "prescriptions": history["previous_prescriptions"],
        "tests": history["previous_tests"],
    }
