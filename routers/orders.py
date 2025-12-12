from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from models import Order, RepairStage, StageTemplate, SelectedComponent, Component, Notification
from schemas import OrderCreate, OrderResponse
from auth import get_current_user, require_role
from models import User

router = APIRouter()


@router.post("/", response_model=OrderResponse)
def create_order(
        order_data: OrderCreate,
        current_user: User = Depends(require_role(["client"])),  # Только клиенты могут создавать заказы
        db: Session = Depends(get_db)
):
    """
    Создать новый заказ на ремонт.
    Автоматически создает этапы ремонта на основе шаблонов.
    """
    # Создаем заказ
    new_order = Order(
        client_id=current_user.id,  # ID текущего пользователя
        car_model=order_data.car_model,
        car_number=order_data.car_number,
        description=order_data.description,
        status="pending"
    )
    db.add(new_order)
    db.commit()
    db.refresh(new_order)

    # Получаем все шаблоны этапов, отсортированные по порядку
    stage_templates = db.query(StageTemplate).order_by(StageTemplate.order).all()

    # Создаем этапы ремонта для этого заказа
    for template in stage_templates:
        repair_stage = RepairStage(
            order_id=new_order.id,
            stage_template_id=template.id,
            completed=False
        )
        db.add(repair_stage)

    db.commit()
    db.refresh(new_order)

    return new_order


@router.get("/", response_model=List[dict])
def get_my_orders(
        current_user: User = Depends(require_role(["client"])),
        db: Session = Depends(get_db)
):
    """
    Получить все заказы текущего клиента.
    Включает этапы ремонта и комплектующие.
    """
    # Получаем заказы клиента
    orders = db.query(Order).filter(Order.client_id == current_user.id).all()

    result = []
    for order in orders:
        # Получаем этапы ремонта для заказа
        stages_data = []
        repair_stages = db.query(RepairStage).filter(RepairStage.order_id == order.id).all()

        for stage in repair_stages:
            # Получаем шаблон этапа для названия
            template = db.query(StageTemplate).filter(StageTemplate.id == stage.stage_template_id).first()

            # Получаем комплектующие для этого этапа
            components_data = []
            components = db.query(Component).filter(Component.stage_template_id == template.id).all()

            for comp in components:
                # Проверяем, выбрано ли это комплектующее клиентом
                selected = db.query(SelectedComponent).filter(
                    SelectedComponent.repair_stage_id == stage.id,
                    SelectedComponent.component_id == comp.id,
                    SelectedComponent.selected == True
                ).first()

                components_data.append({
                    "id": comp.id,
                    "name": comp.name,
                    "price": comp.price,
                    "selected": selected is not None
                })

            stages_data.append({
                "id": stage.id,
                "name": template.name,
                "completed": stage.completed,
                "components": components_data
            })

        result.append({
            "id": order.id,
            "car_model": order.car_model,
            "car_number": order.car_number,
            "status": order.status,
            "stages": stages_data
        })

    return result


@router.put("/{order_id}/stages/{stage_id}/components/{component_id}")
def select_component(
        order_id: int,
        stage_id: int,
        component_id: int,
        selected: bool,  # Из тела запроса: {"selected": true}
        current_user: User = Depends(require_role(["client"])),
        db: Session = Depends(get_db)
):
    """
    Выбрать/отменить выбор комплектующего для этапа.
    """
    # Проверяем, что заказ принадлежит текущему клиенту
    order = db.query(Order).filter(Order.id == order_id, Order.client_id == current_user.id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден")

    # Проверяем, что этап принадлежит этому заказу
    stage = db.query(RepairStage).filter(
        RepairStage.id == stage_id,
        RepairStage.order_id == order_id
    ).first()
    if not stage:
        raise HTTPException(status_code=404, detail="Этап не найден")

    # Ищем или создаем запись о выборе комплектующего
    selected_comp = db.query(SelectedComponent).filter(
        SelectedComponent.repair_stage_id == stage_id,
        SelectedComponent.component_id == component_id
    ).first()

    if selected_comp:
        # Обновляем существующую запись
        selected_comp.selected = selected
    else:
        # Создаем новую запись
        selected_comp = SelectedComponent(
            repair_stage_id=stage_id,
            component_id=component_id,
            selected=selected
        )
        db.add(selected_comp)

    db.commit()
    return {"message": "Комплектующее обновлено"}