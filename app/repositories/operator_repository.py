from typing import Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Operator, Ticket
from app.models.enums import OperatorStatus, TicketStatus
from app.repositories.base_repository import BaseRepository  

class OperatorRepository(BaseRepository[Operator]):
    def __init__(self, session: AsyncSession):
        # Сообщаем базе: "Этот репозиторий работает с моделью Operator"
        super().__init__(model=Operator, session=session)
    
    async def get_available_operator(self) -> Optional[Operator]:
        """
        Находит оператора со статусом 'online', 
        у которого меньше всего активных тикетов.
        """
        # Сложный запрос: JOIN тикетов к операторам, группировка и сортировка по кол-ву
        query = (
            select(Operator)
            .where(Operator.status == OperatorStatus.ONLINE)
            .outerjoin(Ticket, (Ticket.operator_id == Operator.id) & (Ticket.status == TicketStatus.IN_PROGRESS))
            .group_by(Operator.id)
            .order_by(func.count(Ticket.id).asc())
            .limit(1)
        )
        result = await self.session.execute(query)
        return result.scalars().first()
    # ----------------------------------------------------------
    async def get_by_username(self, username: str) -> Optional[Operator]:
        """
        Поиск оператора по точному совпадению имени.
        Используется для проверки уникальности при регистрации.
        """
        # строим запрос SELECT * FROM operators WHERE username = :username
        query = select(self.model).where(self.model.username == username)
        
        # Выполняем через текущую сессию
        result = await self.session.execute(query)
        
        # Возвращаем объект или None, если ничего не найдено
        # scalar_one_or_none() гарантирует, что если в базе вдруг 
        # окажется два одинаковых имени, упадет ошибка (защита данных).
        return result.scalar_one_or_none()