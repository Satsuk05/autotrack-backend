from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase


engine = create_engine("sqlite:///database.db")

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = DeclarativeBase()

def get_db():
    db = SessionLocal()  # Создаем новую сессию
    try:
        yield db  # Отдаем сессию вызывающему коду
    finally:
        db.close()

