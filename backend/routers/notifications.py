from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List

from database import get_db
import models, schemas
from pydantic import BaseModel

router = APIRouter(
    prefix="/notifications",
    tags=["notifications"]
)

class NotificationResponse(BaseModel):
    id: int
    user_id: int
    message: str
    is_read: bool
    
    class Config:
        from_attributes = True

@router.get("/{user_id}", response_model=List[NotificationResponse])
async def get_notifications(user_id: int, db: AsyncSession = Depends(get_db)):
    query = select(models.Notification).where(models.Notification.user_id == user_id).order_by(models.Notification.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()

@router.post("/{notification_id}/read")
async def mark_read(notification_id: int, db: AsyncSession = Depends(get_db)):
    query = await db.execute(select(models.Notification).where(models.Notification.id == notification_id))
    notif = query.scalars().first()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
        
    notif.is_read = True
    await db.commit()
    return {"message": "Notification marked as read"}

async def create_notification(user_id: int, message: str, db: AsyncSession):
    new_notif = models.Notification(user_id=user_id, message=message)
    db.add(new_notif)
    await db.commit()
