from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List
from datetime import datetime

from database import get_db
import models, schemas

router = APIRouter(
    prefix="/appointment-slots",
    tags=["appointment_slots"]
)

@router.post("/", response_model=schemas.AppointmentSlotResponse)
async def create_slot(slot: schemas.AppointmentSlotBase, doctor_id: int, hospital_id: int, db: AsyncSession = Depends(get_db)):
    new_slot = models.AppointmentSlot(
        **slot.model_dump(),
        doctor_id=doctor_id,
        hospital_id=hospital_id
    )
    db.add(new_slot)
    await db.commit()
    await db.refresh(new_slot)
    return new_slot

@router.get("/", response_model=List[schemas.AppointmentSlotResponse])
async def get_slots(doctor_id: int = None, hospital_id: int = None, is_booked: bool = False, db: AsyncSession = Depends(get_db)):
    query = select(models.AppointmentSlot).where(models.AppointmentSlot.is_booked == is_booked)
    if doctor_id:
        query = query.where(models.AppointmentSlot.doctor_id == doctor_id)
    if hospital_id:
        query = query.where(models.AppointmentSlot.hospital_id == hospital_id)
    
    result = await db.execute(query)
    return result.scalars().all()
