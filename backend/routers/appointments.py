from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List
from datetime import datetime

from database import get_db
import models, schemas
from routers.notifications import create_notification

router = APIRouter(
    prefix="/appointments",
    tags=["appointments"]
)

@router.post("/", response_model=schemas.AppointmentResponse)
async def book_appointment(appointment: schemas.AppointmentCreate, patient_id: int, db: AsyncSession = Depends(get_db)):
    # Very basic locking for double-book protection using Row lock (dummy approach here without postgres specific flags yet)
    
    # 1. Fetch slot
    slot_query = await db.execute(select(models.AppointmentSlot).where(
        models.AppointmentSlot.id == appointment.slot_id, 
        models.AppointmentSlot.is_booked == False
    ).with_for_update())
    
    slot = slot_query.scalars().first()
    if not slot:
        raise HTTPException(status_code=400, detail="This appointment slot is no longer available. Please select another slot.")
    
    # 2. Mark slot booked
    slot.is_booked = True
    
    # 3. Create appointment
    new_apt = models.Appointment(
        patient_id=patient_id,
        doctor_id=appointment.doctor_id,
        hospital_id=appointment.hospital_id,
        slot_id=appointment.slot_id,
        symptoms=appointment.symptoms,
        scheduled_time=slot.start_time,
        status=models.AppointmentStatusEnum.CONFIRMED
    )
    
    db.add(new_apt)
    await db.commit()
    await db.refresh(new_apt)
    
    return new_apt

@router.get("/", response_model=List[schemas.AppointmentResponse])
async def get_appointments(patient_id: int = None, doctor_id: int = None, db: AsyncSession = Depends(get_db)):
    query = select(models.Appointment)
    if patient_id:
        query = query.where(models.Appointment.patient_id == patient_id)
    if doctor_id:
        query = query.where(models.Appointment.doctor_id == doctor_id)
    
    result = await db.execute(query)
    return result.scalars().all()

@router.post("/{appointment_id}/cancel")
async def cancel_appointment(appointment_id: int, db: AsyncSession = Depends(get_db)):
    query = await db.execute(select(models.Appointment).where(models.Appointment.id == appointment_id))
    apt = query.scalars().first()
    if not apt:
        raise HTTPException(status_code=404, detail="Appointment not found")
        
    if apt.status in [models.AppointmentStatusEnum.COMPLETED, models.AppointmentStatusEnum.CANCELLED]:
        raise HTTPException(status_code=400, detail="Cannot cancel in current state")
        
    apt.status = models.AppointmentStatusEnum.CANCELLED
    
    # Free up slot
    if apt.slot_id:
        slot_query = await db.execute(select(models.AppointmentSlot).where(models.AppointmentSlot.id == apt.slot_id))
        slot = slot_query.scalars().first()
        if slot:
            slot.is_booked = False
            
    await db.commit()
    return {"message": "Appointment cancelled successfully"}

@router.post("/{appointment_id}/reschedule")
async def reschedule_appointment(appointment_id: int, new_slot_id: int, db: AsyncSession = Depends(get_db)):
    # 1. Fetch appointment
    query = await db.execute(select(models.Appointment).where(models.Appointment.id == appointment_id))
    apt = query.scalars().first()
    if not apt:
        raise HTTPException(status_code=404, detail="Appointment not found")
        
    # Free old slot
    if apt.slot_id:
        old_slot_q = await db.execute(select(models.AppointmentSlot).where(models.AppointmentSlot.id == apt.slot_id))
        old_slot = old_slot_q.scalars().first()
        if old_slot:
            old_slot.is_booked = False
            
    # Assign new slot
    new_slot_q = await db.execute(select(models.AppointmentSlot).where(
        models.AppointmentSlot.id == new_slot_id, 
        models.AppointmentSlot.is_booked == False
    ).with_for_update())
    new_slot = new_slot_q.scalars().first()
    
    if not new_slot:
        raise HTTPException(status_code=400, detail="New slot is unavailable")
        
    new_slot.is_booked = True
    apt.slot_id = new_slot_id
    apt.scheduled_time = new_slot.start_time
    apt.status = models.AppointmentStatusEnum.RESCHEDULED
    
    await db.commit()
    return {"message": "Appointment rescheduled successfully"}
