from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from database import get_db
from models import User

# Секретный ключ для подписи JWT токенов
# ВАЖНО: В продакшене используй сложный случайный ключ!
# Можно сгенерировать: python -c "import secrets; print(secrets.token_urlsafe(32))"
SECRET_KEY = "9631"
ALGORITHM = "HS256"  # Алгоритм шифрования токена
ACCESS_TOKEN_EXPIRE_MINUTES =  30  # Время жизни токена в минутах

# Контекст для работы с паролями
# bcrypt - алгоритм хеширования паролей (безопасный)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2 схема для получения токена из заголовка Authorization
# tokenUrl - путь, где клиент получает токен (используется в Swagger UI)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth.py/login")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Проверяет, соответствует ли введенный пароль хешу.

    Args:
        plain_password: Пар
        оль в открытом виде (от пользователя)
        hashed_password: Хеш пароля из БД

    Returns:
        True если пароль верный, False если нет
    """
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """
    Хеширует пароль перед сохранением в БД.
    Никогда не храни пароли в открытом виде!

    Args:
        password: Пароль в открытом виде

    Returns:
        Хеш пароля (строка)
    """
    return pwd_context.hash(password)


def create_access_token(data: dict) -> str:
    """
    Создает JWT токен для пользователя.

    Args:
        data: Словарь с данными для токена (обычно {"sub": user_id, "role": user_role})

    Returns:
        JWT токен (строка)
    """
    to_encode = data.copy()  # Копируем данные, чтобы не изменить оригинал
    # Добавляем время истечения токена
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})  # exp - стандартное поле для времени истечения
    # Кодируем токен с использованием секретного ключа
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def get_current_user(
        token: str = Depends(oauth2_scheme),  # Получаем токен из заголовка Authorization
        db: Session = Depends(get_db)  # Получаем сессию БД
) -> User:
    """
    Получает текущего пользователя по JWT токену.
    Используется как зависимость в защищенных эндпоинтах.

    Args:
        token: JWT токен из заголовка Authorization
        db: Сессия базы данных

    Returns:
        Объект User (текущий пользователь)

    Raises:
        HTTPException: Если токен невалидный или пользователь не найден
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Не удалось подтвердить учетные данные",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        # Декодируем токен и проверяем подпись
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: int = payload.get("sub")  # sub (subject) - стандартное поле для ID пользователя
        if user_id is None:
            raise credentials_exception
    except JWTError:
        # Если токен невалидный (истек, подделан и т.д.)
        raise credentials_exception

    # Ищем пользователя в БД
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise credentials_exception

    return user


def require_role(allowed_roles: list):
    """
    Создает зависимость для проверки роли пользователя.
    Использование: current_user: User = Depends(require_role(["admin", "mechanic"]))

    Args:
        allowed_roles: Список разрешенных ролей

    Returns:
        Функция-проверяльщик роли
    """

    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Недостаточно прав для выполнения этого действия"
            )
        return current_user

    return role_checker
