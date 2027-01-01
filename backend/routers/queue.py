from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
from typing import List

from database import get_db
import models, schemas

router = APIRouter(
    prefix="/queue",
    tags=["queue"]
)

async def reorder_doctor_queue(doctor_id: int, db: AsyncSession):
    # Fetch all queue items for the doctor alongside appointment data
    query = select(models.Queue, models.Appointment).join(
        models.Appointment, models.Queue.appointment_id == models.Appointment.id
    ).where(
        models.Queue.doctor_id == doctor_id
    )
    
    result = await db.execute(query)
    queue_entries = result.all() # list of (Queue, Appointment)
    
    # Sort by scheduled time
    queue_entries.sort(key=lambda x: x[1].scheduled_time)
    
    # Update positions
    for index, (q_item, apt) in enumerate(queue_entries):
        q_item.position = index + 1
        # Simple wait time estimation (15 mins per patient ahead)
        q_item.estimated_waiting_minutes = index * 15
        
    await db.commit()
    return True

@router.post("/add/{appointment_id}")
async def add_to_queue(appointment_id: int, db: AsyncSession = Depends(get_db)):
    # 1. Fetch appointment
    query = await db.execute(select(models.Appointment).where(models.Appointment.id == appointment_id))
    apt = query.scalars().first()
    if not apt:
        raise HTTPException(status_code=404, detail="Appointment not found")
        
    if apt.status not in [models.AppointmentStatusEnum.CONFIRMED]:
        raise HTTPException(status_code=400, detail="Cannot add to queue in current status")
        
    # Check if already in queue
    q_exists = await db.execute(select(models.Queue).where(models.Queue.appointment_id == appointment_id))
    if q_exists.scalars().first():
        return {"message": "Already in queue"}
        
    # Add to queue
    new_q = models.Queue(
        appointment_id=appointment_id,
        doctor_id=apt.doctor_id,
        position=999, # Will be reordered
        estimated_waiting_minutes=0
    )
    
    db.add(new_q)
    await db.commit()
    
    apt.status = models.AppointmentStatusEnum.WAITING
    await db.commit()
    
    # Reorder queue dynamically
    await reorder_doctor_queue(apt.doctor_id, db)
    
    return {"message": "Added to queue and restructured successfully"}

@router.get("/{doctor_id}")
async def get_doctor_queue(doctor_id: int, db: AsyncSession = Depends(get_db)):
    query = select(models.Queue, models.Appointment, models.User).join(
        models.Appointment, models.Queue.appointment_id == models.Appointment.id
    ).join(
        models.User, models.Appointment.patient_id == models.User.id
    ).where(
        models.Queue.doctor_id == doctor_id
    ).order_by(models.Queue.position)
    
    result = await db.execute(query)
    rows = result.all()
    
    response = []
    for q_item, apt, pt_user in rows:
        response.append({
            "queue_id": q_item.id,
            "appointment_id": apt.id,
            "patient_name": pt_user.full_name,
            "priority": apt.final_priority or apt.ai_priority,
            "position": q_item.position,
            "estimated_wait_time": q_item.estimated_waiting_minutes
        })
        
    return response

@router.post("/remove/{appointment_id}")
async def remove_from_queue(appointment_id: int, db: AsyncSession = Depends(get_db)):
    query = await db.execute(select(models.Queue).where(models.Queue.appointment_id == appointment_id))
    q_item = query.scalars().first()
    
    if not q_item:
        raise HTTPException(status_code=404, detail="Not in queue")
        
    doc_id = q_item.doctor_id
    await db.delete(q_item)
    await db.commit()
    
    # Reorder queue dynamically
    await reorder_doctor_queue(doc_id, db)
    
    # Update appointment state
    apt_q = await db.execute(select(models.Appointment).where(models.Appointment.id == appointment_id))
    apt = apt_q.scalars().first()
    if apt:
        apt.status = models.AppointmentStatusEnum.IN_PROGRESS
        await db.commit()
        
    return {"message": "Removed from queue and restructured successfully"}

@router.get("/{doctor_id}/alternative-doctors")
async def alternative_doctors(doctor_id: int, db: AsyncSession = Depends(get_db)):
    # Get current doctor details
    doc_q = await db.execute(select(models.Doctor).where(models.Doctor.id == doctor_id))
    current_doc = doc_q.scalars().first()
    if not current_doc:
        raise HTTPException(status_code=404, detail="Doctor not found")
        
    # Get hospital associated with this doctor (assume one for simplicity in this model)
    hospdoc_q = await db.execute(select(models.HospitalDoctor).where(models.HospitalDoctor.doctor_id == doctor_id))
    hd = hospdoc_q.scalars().first()
    if not hd:
        return [] # No hospital found
        
    # Find active doctors in the same hospital and department
    query = select(models.Doctor, models.User, func.count(models.Queue.id).label("queue_len")).join(
        models.User, models.Doctor.user_id == models.User.id
    ).join(
        models.HospitalDoctor, models.Doctor.id == models.HospitalDoctor.doctor_id
    ).outerjoin(
        models.Queue, models.Doctor.id == models.Queue.doctor_id
    ).where(
        models.HospitalDoctor.hospital_id == hd.hospital_id,
        models.Doctor.department_id == current_doc.department_id,
        models.Doctor.id != doctor_id
    ).group_by(
        models.Doctor.id, models.User.id
    ).order_by("queue_len")
    
    result = await db.execute(query)
    rows = result.all()
    
    response = []
    for doc, usr, q_len in rows:
        response.append({
            "doctor_id": doc.id,
            "doctor_name": usr.full_name,
            "queue_length": q_len,
            "specialization": doc.specialization,
            "estimated_wait_minutes": q_len * 15
        })
        
    return response
