from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


# Модель пользователя
class User(Base):
    __tablename__ = "users"  # Имя таблицы в БД

    id = Column(Integer, primary_key=True, index=True)  # ID - первичный ключ, индексируется
    email = Column(String, unique=True, index=True, nullable=False)  # Email уникальный, обязательный
    password_hash = Column(String, nullable=False)  # Хеш пароля (никогда не храни пароли в открытом виде!)
    name = Column(String, nullable=False)  # Имя пользователя
    phone = Column(String)  # Телефон
    role = Column(String, default="client")  # Роль: "guest", "client", "mechanic", "admin"
    created_at = Column(DateTime(timezone=True), server_default=func.now())  # Дата создания

    # Связи с другими таблицами (relationship)
    # Это позволяет легко получать связанные данные: user.orders, user.notifications
    orders_as_client = relationship("Order", foreign_keys="Order.client_id", back_populates="client")
    orders_as_mechanic = relationship("Order", foreign_keys="Order.mechanic_id", back_populates="mechanic")
    comments = relationship("Comment", back_populates="mechanic")
    notifications = relationship("Notification", back_populates="user")


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("users.id"), nullable=False)  # ID клиента
    mechanic_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # ID механика (может быть None)
    car_model = Column(String, nullable=False)  # Модель автомобиля
    car_number = Column(String, nullable=False)  # Номер автомобиля
    description = Column(Text)  # Описание проблемы
    status = Column(String, default="pending")  # Статус: "pending", "in_progress", "completed"
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Связи
    client = relationship("User", foreign_keys=[client_id], back_populates="orders_as_client")
    mechanic = relationship("User", foreign_keys=[mechanic_id], back_populates="orders_as_mechanic")
    repair_stages = relationship("RepairStage", back_populates="order", cascade="all, delete-orphan")


class Service(Base):
    __tablename__ = "services"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)  # Название услуги
    description = Column(Text)  # Описание (Text для длинного текста)
    price = Column(Float, nullable=False)  # Цена


class StageTemplate(Base):
    __tablename__ = "stage_templates"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)  # Название этапа (например, "Диагностика двигателя")
    description = Column(Text)  # Описание этапа
    order = Column(Integer, nullable=False)  # Порядок выполнения (1, 2, 3...)

    # Связи
    components = relationship("Component", back_populates="stage_template", cascade="all, delete-orphan")
    repair_stages = relationship("RepairStage", back_populates="stage_template")


# Конкретный этап ремонта в заказе
class RepairStage(Base):
    __tablename__ = "repair_stages"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)  # К какому заказу относится
    stage_template_id = Column(Integer, ForeignKey("stage_templates.id"), nullable=False)  # Какой шаблон использован
    completed = Column(Boolean, default=False)  # Выполнен ли этап
    completed_at = Column(DateTime(timezone=True), nullable=True)  # Когда выполнен

    # Связи
    order = relationship("Order", back_populates="repair_stages")
    stage_template = relationship("StageTemplate", back_populates="repair_stages")
    comments = relationship("Comment", back_populates="repair_stage", cascade="all, delete-orphan")
    files = relationship("File", back_populates="repair_stage", cascade="all, delete-orphan")
    selected_components = relationship("SelectedComponent", back_populates="repair_stage", cascade="all, delete-orphan")


# Комплектующее или расходный материал
class Component(Base):
    __tablename__ = "components"

    id = Column(Integer, primary_key=True, index=True)
    stage_template_id = Column(Integer, ForeignKey("stage_templates.id"), nullable=False)  # К какому этапу относится
    name = Column(String, nullable=False)  # Название (например, "Масло моторное 5W-30")
    description = Column(Text)  # Описание
    price = Column(Float, nullable=False)  # Цена

    # Связи
    stage_template = relationship("StageTemplate", back_populates="components")
    selected_components = relationship("SelectedComponent", back_populates="component")


# Выбранное клиентом комплектующее для этапа
class SelectedComponent(Base):
    __tablename__ = "selected_components"

    id = Column(Integer, primary_key=True, index=True)
    repair_stage_id = Column(Integer, ForeignKey("repair_stages.id"), nullable=False)
    component_id = Column(Integer, ForeignKey("components.id"), nullable=False)
    selected = Column(Boolean, default=False)  # Выбрано ли клиентом

    # Связи
    repair_stage = relationship("RepairStage", back_populates="selected_components")
    component = relationship("Component", back_populates="selected_components")


# Комментарий механика к этапу
class Comment(Base):
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True, index=True)
    repair_stage_id = Column(Integer, ForeignKey("repair_stages.id"), nullable=False)
    mechanic_id = Column(Integer, ForeignKey("users.id"), nullable=False)  # Кто оставил комментарий
    comment = Column(Text, nullable=False)  # Текст комментария
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Связи
    repair_stage = relationship("RepairStage", back_populates="comments")
    mechanic = relationship("User", back_populates="comments")


# Файл (фото/отчет), прикрепленный к этапу
class File(Base):
    __tablename__ = "files"

    id = Column(Integer, primary_key=True, index=True)
    repair_stage_id = Column(Integer, ForeignKey("repair_stages.id"), nullable=False)
    filename = Column(String, nullable=False)  # Оригинальное имя файла
    file_path = Column(String, nullable=False)  # Путь к файлу на сервере
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Связи
    repair_stage = relationship("RepairStage", back_populates="files")


# Уведомление для пользователя
class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)  # Кому уведомление
    message = Column(Text, nullable=False)  # Текст уведомления
    read = Column(Boolean, default=False)  # Прочитано ли
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Связи
    user = relationship("User", back_populates="notifications")