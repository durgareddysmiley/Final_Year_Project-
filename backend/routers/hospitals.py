from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List

from database import get_db
import models, schemas

router = APIRouter(
    prefix="/hospitals",
    tags=["hospitals"]
)

@router.get("/", response_model=List[schemas.HospitalResponse])
async def get_hospitals(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.Hospital).offset(skip).limit(limit))
    return result.scalars().all()

@router.post("/", response_model=schemas.HospitalResponse)
async def create_hospital(hospital: schemas.HospitalBase, db: AsyncSession = Depends(get_db)):
    new_hospital = models.Hospital(**hospital.model_dump())
    db.add(new_hospital)
    await db.commit()
    await db.refresh(new_hospital)
    return new_hospital
