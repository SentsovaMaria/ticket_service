from typing import List, Optional

from sqlalchemy import delete, select

from app.repositories.base_repository import BaseRepository
from app.models import Message

class MessageRepository(BaseRepository[Message]):
    """Репозиторий для сообщений"""
    def __init__(self, session):
        # Передаем модель Message в конструктор базового класса
        super().__init__(model=Message, session=session)
    # ------------------------------------------------------------------------
    async def get_history(self, ticket_id: int, limit: int, last_id: Optional[int] = None ) -> List[Message]:
        """
        Получить историю переписки для конкретного тикета.
        Сортируем по дате создания, чтобы сообщения шли по порядку.
        """
        query = (
        select(Message)
        .where(Message.ticket_id == ticket_id)
        .order_by(Message.id.asc()) # Сортируем от старых к новым
        .limit(limit)
                )
    
        if last_id: query = query.where(Message.id > last_id)
        
        result = await self.session.execute(query)      
        
        return list(result.scalars().all())
    # ------------------------------------------------------------------------
    async def delete_by_id(self, id: int) -> bool:
        query = delete(self.model).where(self.model.id == id)
        result = await self.session.execute(query)
        
        return result.rowcount > 0