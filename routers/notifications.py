from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from models import Notification
from auth import get_current_user, require_role
from models import User

router = APIRouter()


@router.get("/")
def get_notifications(
        current_user: User = Depends(require_role(["client"])),
        db: Session = Depends(get_db)
):
    """
    Получить непрочитанные уведомления клиента.
    """
    notifications = db.query(Notification).filter(
        Notification.user_id == current_user.id,
        Notification.read == False
    ).order_by(Notification.created_at.desc()).all()

    return [
        {
            "id": n.id,
            "message": n.message,
            "read": n.read,
            "created_at": n.created_at
        }
        for n in notifications
    ]


@router.put("/{notification_id}/read")
def mark_as_read(
        notification_id: int,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    """
    Отметить уведомление как прочитанное.
    """
    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == current_user.id
    ).first()

    if not notification:
        raise HTTPException(status_code=404, detail="Уведомление не найдено")

    notification.read = True
    db.commit()
    return {"message": "Уведомление отмечено как прочитанное"}