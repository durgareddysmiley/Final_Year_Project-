from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List

from database import get_db
import models, schemas

router = APIRouter(
    prefix="/departments",
    tags=["departments"]
)

@router.get("/", response_model=List[schemas.DepartmentResponse])
async def get_departments(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.Department).offset(skip).limit(limit))
    return result.scalars().all()

@router.post("/", response_model=schemas.DepartmentResponse)
async def create_department(dept: schemas.DepartmentBase, db: AsyncSession = Depends(get_db)):
    new_dept = models.Department(**dept.model_dump())
    db.add(new_dept)
    await db.commit()
    await db.refresh(new_dept)
    return new_dept
