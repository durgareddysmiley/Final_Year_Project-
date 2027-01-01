from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime, Float, Enum, Text
from sqlalchemy.orm import relationship
from database import Base
import enum
from datetime import datetime

class RoleEnum(str, enum.Enum):
    PATIENT = "PATIENT"
    DOCTOR = "DOCTOR"
    ADMIN = "ADMIN"
    STAFF = "STAFF"

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=False)
    role = Column(Enum(RoleEnum), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class Patient(Base):
    __tablename__ = "patients"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    age = Column(Integer)
    gender = Column(String)
    contact_number = Column(String)
    blood_group = Column(String)  # e.g. A+, O-, B+
    allergies = Column(Text)      # comma-separated or free text
    chronic_conditions = Column(Text)  # e.g. Diabetes, Hypertension
    emergency_contact = Column(String)
    
    user = relationship("User")

class Hospital(Base):
    __tablename__ = "hospitals"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)
    location = Column(String)
    distance_km = Column(Float, default=2.5)
    facilities = Column(Text, default="General Consultation, Pharmacy, Lab")
    operating_hours = Column(String, default="08:00 AM - 08:00 PM")
    has_emergency = Column(Boolean, default=False)
    rating = Column(Float, default=0.0)

class Department(Base):
    __tablename__ = "departments"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    description = Column(Text)

class Doctor(Base):
    __tablename__ = "doctors"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    department_id = Column(Integer, ForeignKey("departments.id"))
    specialization = Column(String)
    experience_years = Column(Integer)
    rating = Column(Float, default=0.0)
    
    user = relationship("User")
    department = relationship("Department")

class HospitalDoctor(Base):
    __tablename__ = "hospital_doctors"
    id = Column(Integer, primary_key=True, index=True)
    hospital_id = Column(Integer, ForeignKey("hospitals.id"))
    doctor_id = Column(Integer, ForeignKey("doctors.id"))

class AppointmentSlot(Base):
    __tablename__ = "appointment_slots"
    id = Column(Integer, primary_key=True, index=True)
    doctor_id = Column(Integer, ForeignKey("doctors.id"))
    hospital_id = Column(Integer, ForeignKey("hospitals.id"))
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    is_booked = Column(Boolean, default=False)

class AppointmentStatusEnum(str, enum.Enum):
    CONFIRMED = "CONFIRMED"
    WAITING = "WAITING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    RESCHEDULED = "RESCHEDULED"

class Appointment(Base):
    __tablename__ = "appointments"
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("users.id"))
    doctor_id = Column(Integer, ForeignKey("doctors.id"))
    hospital_id = Column(Integer, ForeignKey("hospitals.id"))
    slot_id = Column(Integer, ForeignKey("appointment_slots.id"))
    symptoms = Column(Text)
    language = Column(String, default="English")
    status = Column(Enum(AppointmentStatusEnum), default=AppointmentStatusEnum.CONFIRMED)
    scheduled_time = Column(DateTime, nullable=False)
    estimated_start_time = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)

class Queue(Base):
    __tablename__ = "queue"
    id = Column(Integer, primary_key=True, index=True)
    appointment_id = Column(Integer, ForeignKey("appointments.id"), unique=True)
    doctor_id = Column(Integer, ForeignKey("doctors.id"))
    position = Column(Integer)
    estimated_waiting_minutes = Column(Integer)
    
class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class MedicalRecord(Base):
    __tablename__ = "medical_records"
    id = Column(Integer, primary_key=True, index=True)
    appointment_id = Column(Integer, ForeignKey("appointments.id"), unique=True)
    patient_id = Column(Integer, ForeignKey("users.id"))
    doctor_id = Column(Integer, ForeignKey("doctors.id"))
    diagnosis = Column(Text)          # Doctor's final diagnosis
    doctor_notes = Column(Text)       # Free-form clinical notes
    follow_up_required = Column(Boolean, default=False)
    follow_up_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    appointment = relationship("Appointment")
    prescriptions = relationship("Prescription", back_populates="record")
    equipment_used = relationship("EquipmentUsed", back_populates="record")



class EquipmentUsed(Base):
    __tablename__ = "equipment_used"
    id = Column(Integer, primary_key=True, index=True)
    record_id = Column(Integer, ForeignKey("medical_records.id"))
    equipment_name = Column(String, nullable=False)  # e.g. ECG, X-Ray, MRI
    result_summary = Column(Text)     # Brief result notes by doctor
    performed_at = Column(DateTime, default=datetime.utcnow)
    
    record = relationship("MedicalRecord", back_populates="equipment_used")


class DoctorAvailability(Base):
    __tablename__ = "doctor_availability"
    id = Column(Integer, primary_key=True, index=True)
    doctor_id = Column(Integer, ForeignKey("doctors.id"))
    hospital_id = Column(Integer, ForeignKey("hospitals.id"))
    day_of_week = Column(String, nullable=False)
    start_time = Column(String, nullable=False)
    end_time = Column(String, nullable=False)
    is_available = Column(Boolean, default=True)

class Visit(Base):
    __tablename__ = "visits"
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("users.id"))
    doctor_id = Column(Integer, ForeignKey("doctors.id"))
    hospital_id = Column(Integer, ForeignKey("hospitals.id"))
    appointment_id = Column(Integer, ForeignKey("appointments.id"), nullable=True)
    department_name = Column(String, default="General Medicine")
    chief_complaint = Column(Text)
    visit_date = Column(DateTime, default=datetime.utcnow)

class SymptomRecord(Base):
    __tablename__ = "symptom_records"
    id = Column(Integer, primary_key=True, index=True)
    visit_id = Column(Integer, ForeignKey("visits.id"), nullable=True)
    patient_id = Column(Integer, ForeignKey("users.id"))
    symptoms_json = Column(Text)  # JSON list of extracted symptoms
    duration = Column(String, default="Not provided")
    severity_if_provided = Column(String, default="Not provided")
    language = Column(String, default="English")
    previous_visit_mentioned = Column(Boolean, default=False)
    original_text = Column(Text)
    transcribed_text = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class Prescription(Base):
    __tablename__ = "prescriptions"
    id = Column(Integer, primary_key=True, index=True)
    visit_id = Column(Integer, ForeignKey("visits.id"))
    patient_id = Column(Integer, ForeignKey("users.id"))
    doctor_id = Column(Integer, ForeignKey("doctors.id"))
    medicine_name = Column(String, nullable=False)
    dosage_info = Column(String, default="As directed")
    prescribed_date = Column(DateTime, default=datetime.utcnow)
    status = Column(String, default="Historical record")

class MedicalTest(Base):
    __tablename__ = "medical_tests"
    id = Column(Integer, primary_key=True, index=True)
    visit_id = Column(Integer, ForeignKey("visits.id"))
    patient_id = Column(Integer, ForeignKey("users.id"))
    test_name = Column(String, nullable=False)
    test_date = Column(DateTime, default=datetime.utcnow)
    report_status = Column(String, default="Available")
    report_summary = Column(Text, nullable=True)

class MedicalProcedure(Base):
    __tablename__ = "medical_procedures"
    id = Column(Integer, primary_key=True, index=True)
    visit_id = Column(Integer, ForeignKey("visits.id"))
    patient_id = Column(Integer, ForeignKey("users.id"))
    procedure_name = Column(String, nullable=False)
    procedure_date = Column(DateTime, default=datetime.utcnow)
    notes = Column(Text, nullable=True)

class EquipmentUsage(Base):
    __tablename__ = "equipment_usage"
    id = Column(Integer, primary_key=True, index=True)
    procedure_id = Column(Integer, ForeignKey("medical_procedures.id"), nullable=True)
    test_id = Column(Integer, ForeignKey("medical_tests.id"), nullable=True)
    equipment_name = Column(String, nullable=False)
    usage_date = Column(DateTime, default=datetime.utcnow)

class DoctorNote(Base):
    __tablename__ = "doctor_notes"
    id = Column(Integer, primary_key=True, index=True)
    visit_id = Column(Integer, ForeignKey("visits.id"))
    doctor_id = Column(Integer, ForeignKey("doctors.id"))
    patient_id = Column(Integer, ForeignKey("users.id"))
    note_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class MedicalSummary(Base):
    __tablename__ = "medical_summaries"
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("users.id"))
    current_visit_id = Column(Integer, ForeignKey("visits.id"), nullable=True)
    current_symptoms = Column(Text)  # JSON
    relevant_previous_visits = Column(Text)  # JSON
    relevant_previous_symptoms = Column(Text)  # JSON
    previous_prescriptions = Column(Text)  # JSON
    previous_tests = Column(Text)  # JSON
    ai_generated_summary = Column(Text, nullable=False)
    original_patient_statement = Column(Text, nullable=False)
    generated_timestamp = Column(DateTime, default=datetime.utcnow)
    model_version = Column(String, default="multilingual-health-assistant-v1")

class VoiceInput(Base):
    __tablename__ = "voice_inputs"
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("users.id"))
    original_language = Column(String, default="English")
    transcribed_text = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    input_method = Column(String, default="voice")  # voice or text
    confirmation_status = Column(String, default="confirmed")  # pending, confirmed, edited
