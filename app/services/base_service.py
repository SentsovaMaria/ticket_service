import asyncio
from typing import Generic, TypeVar, List, Optional
from urllib import response

from app.exceptions import AppNotFoundError
from app.schemas.common import PaginatedResponse

T = TypeVar("T")

class BaseService(Generic[T]):
    def __init__(self, repository):
        self.repository = repository

    async def get_all(self, offset: int = 0, limit: int = 20) -> List[T]:
        return await self.repository.get_list(offset=offset, limit=limit)

    async def get_all_by_filter(self, offset: int = 0, limit: int = 20, **filters) -> PaginatedResponse[T]:
        # Выполняем последовательно (сначала count, потом список)
        total = await self.repository.count_by_filter(**filters)
        items = await self.repository.get_filter_list(offset=offset, limit=limit, **filters)
        # todo нужна другая сессия для второго запроса, иначе будет блокировка.
        # total, items = await asyncio.gather(total_task, items_task)
                
        return PaginatedResponse(total=total, items=items, offset=offset, limit=limit)
        
    
    async def get_by_id(self, id: int) -> Optional[T]:
        return await self.repository.get_by_id(id)
    
    async def get_by_id_unsafe(self, id: int) -> T:
        """
        метод возвращает объект или бросает исключение.
        """
        entity = await self.repository.get_by_id(id)
        if not entity:
            # Мы можем даже динамически подставлять имя класса для красоты
            entity_name = self.repository.model.__name__ if hasattr(self.repository, 'model') else "Entity"
            raise AppNotFoundError(f"{entity_name} с ID {id} не найден")
        return entity   