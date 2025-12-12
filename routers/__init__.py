from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from models import User
from schemas import UserRegister, UserLogin, TokenResponse, UserResponse
from auth import (
    get_password_hash,
    verify_password,
    create_access_token,
    get_current_user
)

router = APIRouter()  # Создаем роутер для группировки эндпоинтов


@router.post("/register", response_model=TokenResponse)
def register(
        user_data: UserRegister,  # Данные из тела запроса (автоматически валидируются)
        db: Session = Depends(get_db)  # Получаем сессию БД
):
    """
    Регистрация нового пользователя.

    Проверяет, что email не занят, хеширует пароль,
    создает пользователя с ролью "client" и возвращает токен.
    """
    # Проверяем, не существует ли уже пользователь с таким email
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пользователь с таким email уже существует"
        )

    # Создаем нового пользователя
    new_user = User(
        email=user_data.email,
        password_hash=get_password_hash(user_data.password),  # Хешируем пароль!
        name=user_data.name,
        phone=user_data.phone,
        role="client"  # По умолчанию роль "client"
    )

    # Добавляем в БД
    db.add(new_user)
    db.commit()  # Сохраняем изменения
    db.refresh(new_user)  # Обновляем объект из БД (получаем ID)

    # Создаем токен
    access_token = create_access_token(data={"sub": new_user.id, "role": new_user.role})

    # Возвращаем токен и данные пользователя
    return TokenResponse(
        token=access_token,
        user=UserResponse(
            id=new_user.id,
            email=new_user.email,
            name=new_user.name,
            role=new_user.role
        )
    )


@router.post("/login", response_model=TokenResponse)
def login(
        credentials: UserLogin,  # Email и пароль
        db: Session = Depends(get_db)
):
    """
    Вход пользователя.

    Проверяет email и пароль, если все верно - возвращает токен.
    """
    # Ищем пользователя по email
    user = db.query(User).filter(User.email == credentials.email).first()

    # Проверяем, существует ли пользователь и правильный ли пароль
    if not user or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль"
        )

    # Создаем токен
    access_token = create_access_token(data={"sub": user.id, "role": user.role})

    # Возвращаем токен и данные пользователя
    return TokenResponse(
        token=access_token,
        user=UserResponse(
            id=user.id,
            email=user.email,
            name=user.name,
            role=user.role
        )
    )


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """
    Получить информацию о текущем пользователе.
    Требует авторизацию (токен в заголовке).
    """
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        name=current_user.name,
        role=current_user.role
    )