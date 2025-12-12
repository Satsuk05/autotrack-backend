from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from models import Service
from schemas import ServiceResponse

router = APIRouter()


@router.get("/", response_model=List[ServiceResponse])
def get_services(db: Session = Depends(get_db)):
    """
    Получить список всех услуг автосервиса.
    Публичный эндпоинт - не требует авторизации.
    """
    # Получаем все услуги из БД
    services = db.query(Service).all()
    return services