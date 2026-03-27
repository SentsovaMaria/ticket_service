from pydantic import BaseModel, Field
from typing import Generic, TypeVar, List

class PaginationSchema(BaseModel):
    limit: int = Field(10, ge=1, le=100) # По умолчанию 10, минимум 1, максимум 100
    offset: int = Field(0, ge=0)         # По умолчанию 0, не может быть отрицательным
    
T = TypeVar("T")
class PaginatedResponse(BaseModel, Generic[T]):
    """Универсальная схема для ответов с пагинацией."""
    items: List[T]
    total: int
    offset: int
    limit: int