from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List

from database import get_db
import models, schemas

router = APIRouter(
    prefix="/doctors",
    tags=["doctors"]
)

@router.get("/", response_model=List[schemas.DoctorResponse])
async def get_doctors(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.Doctor).offset(skip).limit(limit))
    return result.scalars().all()

@router.post("/", response_model=schemas.DoctorResponse)
async def create_doctor(doctor: schemas.DoctorBase, user_id: int, dept_id: int, db: AsyncSession = Depends(get_db)):
    # Validate user exists and is a Doctor role
    user_query = await db.execute(select(models.User).where(models.User.id == user_id))
    user = user_query.scalars().first()
    if not user or user.role != models.RoleEnum.DOCTOR:
        raise HTTPException(status_code=400, detail="Invalid user or role is not DOCTOR")

    # Validate department exists
    dept_query = await db.execute(select(models.Department).where(models.Department.id == dept_id))
    if not dept_query.scalars().first():
        raise HTTPException(status_code=400, detail="Invalid department")

    new_doctor = models.Doctor(**doctor.model_dump(), user_id=user_id, department_id=dept_id)
    db.add(new_doctor)
    await db.commit()
    await db.refresh(new_doctor)
    return new_doctor
