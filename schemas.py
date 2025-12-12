from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional, List


# Схемы для аутентификации
class UserRegister(BaseModel):
    """Схема для регистрации пользователя"""
    email: EmailStr  # EmailStr автоматически проверяет формат email
    password: str
    name: str
    phone: str


class UserLogin(BaseModel):
    """Схема для входа"""
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    """Схема ответа с данными пользователя"""
    id: int
    email: str
    name: str
    role: str

    class Config:
        from_attributes = True  # Позволяет создавать из SQLAlchemy моделей


class TokenResponse(BaseModel):
    """Схема ответа с токеном"""
    token: str
    user: UserResponse


# Схемы для заказов
class OrderCreate(BaseModel):
    """Схема для создания заказа"""
    car_model: str
    car_number: str
    description: str


class OrderResponse(BaseModel):
    """Схема ответа с заказом"""
    id: int
    car_model: str
    car_number: str
    description: str
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


# Схемы для услуг
class ServiceResponse(BaseModel):
    """Схема ответа с услугой"""
    id: int
    name: str
    description: Optional[str]
    price: float

    class Config:
        from_attributes = True


# Схемы для этапов (админ)
class StageTemplateCreate(BaseModel):
    """Схема для создания шаблона этапа"""
    name: str
    description: str
    order: int


class ComponentCreate(BaseModel):
    """Схема для создания комплектующего"""
    name: str
    description: Optional[str]
    price: float