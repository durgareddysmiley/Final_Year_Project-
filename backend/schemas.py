
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime
from models import RoleEnum


# ==============================
# USER SCHEMAS
# ==============================

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: RoleEnum


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    role: RoleEnum
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ==============================
# TOKEN SCHEMAS
# ==============================

class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[RoleEnum] = None


# ==============================
# HOSPITAL SCHEMAS
# ==============================

class HospitalBase(BaseModel):
    name: str
    location: Optional[str] = None
    has_emergency: bool = False
    rating: float = 0.0


class HospitalResponse(HospitalBase):
    id: int

    class Config:
        from_attributes = True


# ==============================
# DEPARTMENT SCHEMAS
# ==============================

class DepartmentBase(BaseModel):
    name: str
    description: Optional[str] = None


class DepartmentResponse(DepartmentBase):
    id: int

    class Config:
        from_attributes = True


# ==============================
# DOCTOR SCHEMAS
# ==============================

class DoctorBase(BaseModel):
    specialization: Optional[str] = None
    experience_years: Optional[int] = 0
    rating: float = 0.0


class DoctorResponse(DoctorBase):
    id: int
    user_id: int
    department_id: Optional[int] = None

    class Config:
        from_attributes = True


# ==============================
# APPOINTMENT SLOT SCHEMAS
# ==============================

class AppointmentSlotBase(BaseModel):
    doctor_id: int
    hospital_id: int
    start_time: datetime
    end_time: datetime
    is_booked: bool = False


class AppointmentSlotResponse(AppointmentSlotBase):
    id: int

    class Config:
        from_attributes = True


# ==============================
# APPOINTMENT SCHEMAS
# ==============================

class AppointmentCreate(BaseModel):
    doctor_id: int
    hospital_id: int
    slot_id: int
    symptoms: str


class AppointmentResponse(AppointmentCreate):
    id: int
    patient_id: int
    status: str
    language: Optional[str] = "English"

    class Config:
        from_attributes = True


# ==============================
# VOICE INPUT SCHEMAS
# ==============================

class VoiceInputCreate(BaseModel):
    original_language: str = "English"
    transcribed_text: str
    input_method: str = "voice"
    confirmation_status: str = "confirmed"


# ==============================
# SYMPTOM ANALYSIS SCHEMAS
# ==============================

class SymptomAnalysisRequest(BaseModel):
    text: str
    language: str = "English"
    input_method: str = "text"
    transcribed_text: Optional[str] = None
    is_confirmed: bool = True


class StructuredSymptomOutput(BaseModel):
    symptoms: List[str]
    duration: str = "Not provided"
    severity_if_provided: str = "Not provided"
    language: str = "English"
    previous_visit_mentioned: bool = False
    patient_description: str
    original_text: str
    transcribed_text: Optional[str] = None
    normalized_english_text: str
    emergency_safety_notice: Optional[str] = None


# ==============================
# RECOMMENDATION SCHEMAS
# ==============================

class DepartmentRecommendation(BaseModel):
    department: str
    reason: str
    disclaimer: str = (
        "This is a department recommendation based on your entered "
        "symptoms, not a medical diagnosis."
    )


class HospitalRecommendation(BaseModel):
    id: int
    name: str
    location: str
    distance_km: float
    rating: float
    facilities: str
    operating_hours: str
    reasons: List[str]


# ==============================
# PREVIOUS VISIT SCHEMAS
# ==============================

class PreviousVisitItem(BaseModel):
    visit_id: int
    visit_date: datetime
    department_name: str
    chief_complaint: str
    symptoms: List[str]
    prescriptions: List[dict]
    tests: List[dict]
    procedures: List[dict]
    doctor_notes: List[str]
    is_relevant: bool = False


# ==============================
# MEDICAL SUMMARY SCHEMA
# ==============================

class MedicalSummaryResponse(BaseModel):
    patient_id: int
    current_symptoms: List[str]
    duration: str
    relevant_previous_visits: List[PreviousVisitItem]
    previous_prescriptions: List[dict]
    previous_tests: List[dict]
    ai_generated_summary: str
    original_patient_statement: str
    transcribed_text: Optional[str] = None
    language: str
    department_recommendation: DepartmentRecommendation
    hospital_recommendations: List[HospitalRecommendation]
    emergency_safety_notice: Optional[str] = None
    disclaimer: str = (
        "Preliminary AI-assisted summary — not a medical diagnosis. "
        "The attending doctor makes all clinical decisions."
    )
