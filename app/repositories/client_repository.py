from typing import Optional
from sqlalchemy import select
from app.repositories.base_repository import BaseRepository
from app.models import Client

class ClientRepository(BaseRepository[Client]):
    """Репозиторий для работы с клиентами"""
    def __init__(self, session):
        # Сами передаем модель, чтобы базовый класс знал, с кем работать
        super().__init__(model=Client, session=session)
#------------------------------------------------------------------------         
    async def get_by_email(self, email: str) -> Optional[Client]:
        """
        Поиск клиента по точному совпадению email.
        """
        query = select(self.model).where(self.model.email == email)
        
        # выполняем запрос через сессию (которая есть в BaseRepository)
        result = await self.session.execute(query)
        
        # Возвращаем один объект или None
        # .scalar_one_or_none() — самый безопасный метод для поиска уникальных записей
        return result.scalar_one_or_none()    