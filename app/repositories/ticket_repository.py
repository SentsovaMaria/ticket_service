from datetime import datetime, timedelta
from typing import Optional
from unittest import result

from sqlalchemy import case, func, select, update

from app.models import Operator, Ticket
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.enums import TicketPriority, TicketStatus
from app.repositories.base_repository import BaseRepository  

class TicketRepository(BaseRepository[Ticket]):
    # Создаем константу весов один раз. нам это нужно для сортировки по приоритету
    PRIORITY_WEIGHTS = case(
    {
        TicketPriority.CRITICAL: 4,
        TicketPriority.HIGH: 3,
        TicketPriority.MEDIUM: 2,
        TicketPriority.LOW: 1
    },
    value=Ticket.priority
)
    def __init__(self, session: AsyncSession):
        super().__init__(model=Ticket, session=session)
        
    #-------------------------------------------------------- 
    async def get_next_in_queue(self) -> Optional[Ticket]:
        """Получает самый приоритетный и самый старый тикет без оператора (статус new)."""
        query = (
            select(Ticket)
            .where(Ticket.operator_id is None, Ticket.status == TicketStatus.NEW)
            .order_by(self.PRIORITY_WEIGHTS.desc(), Ticket.created_at.asc())
            .limit(1)
        )
        result = await self.session.execute(query)
        return result.scalars().first()
    #-------------------------------------------------------- 
    async def get_count_by_statuses(self):
        """Количество тикетов по статусам"""
        query = select(Ticket.status, func.count(Ticket.id)).group_by(Ticket.status)
        result = await self.session.execute(query)
        return dict(result.all())
    #--------------------------------------------------------
    async def close_old_tickets(self, hours: int ) -> int:
        """Закрывает тикеты, которые в статусе WAITING дольше N часов."""
        threshold = datetime.now() - timedelta(hours=hours)
        
        query = (
        update(self.model)
        .where(
            self.model.status == TicketStatus.WAITING,
            self.model.updated_at <= threshold
        )
        .values(
            status=TicketStatus.CLOSED,
            updated_at=datetime.now() 
        )
    )    
        result = await self.session.execute(query)
        return result.rowcount
    