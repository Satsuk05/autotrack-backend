from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from database import get_db
from models import User
from auth import get_current_user
from schemas import UserResponse

router = APIRouter()


class ProfileUpdate(BaseModel):
    name: str = None
    phone: str = None
    email: str = None


@router.get("/", response_model=UserResponse)
def get_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Получить профиль текущего пользователя."""
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        name=current_user.name,
        role=current_user.role
    )


@router.put("/")
def update_profile(
        profile_data: ProfileUpdate,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    """Обновить профиль пользователя."""
    # Обновляем только переданные поля
    if profile_data.name is not None:
        current_user.name = profile_data.name
    if profile_data.phone is not None:
        current_user.phone = profile_data.phone
    if profile_data.email is not None:
        # Проверяем, не занят ли email другим пользователем
        existing = db.query(User).filter(
            User.email == profile_data.email,
            User.id != current_user.id
        ).first()
        if existing:
            raise HTTPException(status_code=400, detail="Email уже занят")
        current_user.email = profile_data.email

    db.commit()
    return {"message": "Профиль обновлен"}


@router.delete("/")
def delete_profile(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    """Удалить профиль пользователя."""
    db.delete(current_user)
    db.commit()
    return {"message": "Профиль удален"}