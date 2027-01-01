"""
Fictional Demo Data Seeder for the Smart Hospital System.
Populates Hospitals, Departments, Doctors, Slots, and a Demo Patient with medical history.
"""

import json
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
import models, auth


async def seed_demo_data(db: AsyncSession):
    # Check if already seeded
    existing = await db.execute(select(models.Hospital))
    if existing.scalars().first():
        return

    # 1. Departments
    dept_names = [
        ("General Medicine", "Primary care and general health consultations"),
        ("Cardiology", "Heart and cardiovascular care"),
        ("Dermatology", "Skin, hair, and nail care"),
        ("Gastroenterology", "Digestive system and stomach care"),
        ("Neurology", "Brain and nervous system care"),
        ("Orthopedics", "Bone, joint, and muscle care"),
        ("Ophthalmology", "Eye and vision care"),
    ]
    depts = {}
    for name, desc in dept_names:
        d = models.Department(name=name, description=desc)
        db.add(d)
        await db.flush()
        depts[name] = d

    # 2. Hospitals
    h1 = models.Hospital(
        name="Apollo City Care Hospital",
        location="Jubilee Hills, Hyderabad",
        distance_km=2.4,
        facilities="24/7 Pharmacy, Diagnostic Lab, ECG, X-Ray, Ultrasound",
        operating_hours="08:00 AM - 10:00 PM",
        has_emergency=True,
        rating=4.8,
    )
    h2 = models.Hospital(
        name="Sunrise Multi-Specialty Clinic",
        location="Madhapur, Hyderabad",
        distance_km=1.2,
        facilities="General Consultation, Pharmacy, Blood Lab",
        operating_hours="09:00 AM - 08:00 PM",
        has_emergency=False,
        rating=4.5,
    )
    db.add_all([h1, h2])
    await db.flush()

    # 3. Demo Users (Patient, Doctor, Admin)
    patient_user = models.User(
        email="patient@demo.com",
        hashed_password=auth.get_password_hash("demo123"),
        full_name="Ramesh Kumar",
        role=models.RoleEnum.PATIENT,
    )
    doc_user1 = models.User(
        email="doctor@demo.com",
        hashed_password=auth.get_password_hash("demo123"),
        full_name="Dr. Ananya Sharma",
        role=models.RoleEnum.DOCTOR,
    )
    doc_user2 = models.User(
        email="doctor2@demo.com",
        hashed_password=auth.get_password_hash("demo123"),
        full_name="Dr. Vikram Rao",
        role=models.RoleEnum.DOCTOR,
    )
    admin_user = models.User(
        email="admin@demo.com",
        hashed_password=auth.get_password_hash("demo123"),
        full_name="Hospital Admin",
        role=models.RoleEnum.ADMIN,
    )
    db.add_all([patient_user, doc_user1, doc_user2, admin_user])
    await db.flush()

    # 4. Patient Profile
    patient_profile = models.Patient(
        user_id=patient_user.id,
        age=34,
        gender="Male",
        contact_number="+91-9876543210",
        blood_group="O+",
        allergies="Penicillin",
        chronic_conditions="Mild Seasonal Asthma",
        emergency_contact="+91-9876543211",
    )
    db.add(patient_profile)

    # 5. Doctors
    doc1 = models.Doctor(
        user_id=doc_user1.id,
        department_id=depts["General Medicine"].id,
        specialization="Internal & General Medicine",
        experience_years=11,
        rating=4.9,
    )
    doc2 = models.Doctor(
        user_id=doc_user2.id,
        department_id=depts["Dermatology"].id,
        specialization="Clinical Dermatology",
        experience_years=8,
        rating=4.7,
    )
    db.add_all([doc1, doc2])
    await db.flush()

    db.add_all([
        models.HospitalDoctor(hospital_id=h1.id, doctor_id=doc1.id),
        models.HospitalDoctor(hospital_id=h2.id, doctor_id=doc1.id),
        models.HospitalDoctor(hospital_id=h1.id, doctor_id=doc2.id),
    ])

    # 6. Appointment Slots (Today & Tomorrow)
    now = datetime.utcnow().replace(minute=0, second=0, microsecond=0)
    for offset in [2, 4, 24, 26]:
        start = now + timedelta(hours=offset)
        db.add(models.AppointmentSlot(
            doctor_id=doc1.id, hospital_id=h1.id, start_time=start, end_time=start + timedelta(minutes=30)
        ))
        db.add(models.AppointmentSlot(
            doctor_id=doc2.id, hospital_id=h1.id, start_time=start, end_time=start + timedelta(minutes=30)
        ))

    # 7. Previous Visits, Symptoms, Prescriptions, Tests, Equipment, Notes for Demo Patient
    v1 = models.Visit(
        patient_id=patient_user.id,
        doctor_id=doc1.id,
        hospital_id=h1.id,
        department_name="General Medicine",
        chief_complaint="Fever and persistent cough",
        visit_date=datetime(2026, 3, 15, 10, 30),
    )
    v2 = models.Visit(
        patient_id=patient_user.id,
        doctor_id=doc1.id,
        hospital_id=h2.id,
        department_name="General Medicine",
        chief_complaint="Persistent cough and mild chest discomfort",
        visit_date=datetime(2026, 8, 12, 14, 0),
    )
    db.add_all([v1, v2])
    await db.flush()

    db.add_all([
        models.SymptomRecord(
            visit_id=v1.id,
            patient_id=patient_user.id,
            symptoms_json=json.dumps(["Fever", "Cough"]),
            duration="3 days",
            language="English",
            original_text="I have fever and cough for 3 days.",
        ),
        models.SymptomRecord(
            visit_id=v2.id,
            patient_id=patient_user.id,
            symptoms_json=json.dumps(["Cough", "Fatigue"]),
            duration="5 days",
            language="English",
            original_text="Persistent cough for 5 days.",
        ),
        models.Prescription(
            visit_id=v1.id,
            patient_id=patient_user.id,
            doctor_id=doc1.id,
            medicine_name="Paracetamol 500mg",
            dosage_info="Historical record — 1 tablet as needed",
            prescribed_date=datetime(2026, 3, 15),
            status="Historical record",
        ),
        models.Prescription(
            visit_id=v2.id,
            patient_id=patient_user.id,
            doctor_id=doc1.id,
            medicine_name="Cough Syrup (Dextromethorphan)",
            dosage_info="Historical record — 5ml twice daily",
            prescribed_date=datetime(2026, 8, 12),
            status="Historical record",
        ),
    ])

    t1 = models.MedicalTest(
        visit_id=v2.id,
        patient_id=patient_user.id,
        test_name="Complete Blood Count (CBC)",
        test_date=datetime(2026, 8, 12),
        report_status="Available",
        report_summary="Within normal range.",
    )
    p1 = models.MedicalProcedure(
        visit_id=v2.id,
        patient_id=patient_user.id,
        procedure_name="ECG",
        procedure_date=datetime(2026, 8, 12),
        notes="Routine baseline ECG recorded.",
    )
    db.add_all([t1, p1])
    await db.flush()

    db.add_all([
        models.EquipmentUsage(test_id=t1.id, equipment_name="Automated Hematology Analyzer", usage_date=datetime(2026, 8, 12)),
        models.EquipmentUsage(procedure_id=p1.id, equipment_name="ECG Machine", usage_date=datetime(2026, 8, 12)),
        models.DoctorNote(
            visit_id=v2.id,
            doctor_id=doc1.id,
            patient_id=patient_user.id,
            note_text="Patient advised rest and hydration. Follow up if cough persists.",
        ),
    ])

    await db.commit()
