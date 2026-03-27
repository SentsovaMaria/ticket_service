from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.enums import OperatorStatus
from app.models.mixins import EnumUpperMixin, ForbiddenEmptyMixin

# --- Базовая схема (общие поля) ---
class OperatorBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, description="Уникальное имя оператора")
# -----------------------------------------------------------------
# схема для создания оператора
class OperatorCreateSchema(EnumUpperMixin,OperatorBase):
    # можно сразу задать статус, будет OFFLINE по умолчанию
    status: Optional[OperatorStatus] = OperatorStatus.OFFLINE
# -----------------------------------------------------------------
# Схема для чтения оператора    
class OperatorReadSchema(BaseModel):
    id: int
    username: str
    status: OperatorStatus
    created_at: datetime
    updated_at: datetime

    # Эта настройка критически важна! 
    # Она позволяет Pydantic работать с моделями SQLAlchemy: 
    # Схема(id=obj.id, username=obj.username ...)
    model_config = ConfigDict(from_attributes=True)
# -----------------------------------------------------------------
# схема для обновления оператора
class OperatorUpdateSchema(ForbiddenEmptyMixin, EnumUpperMixin, BaseModel):
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    status: Optional[OperatorStatus] = None
#-------------------------------------------------------------------- 
class OperatorFilterSchema(EnumUpperMixin, BaseModel):
    """Схема для фильтрации списка операторов."""    
    model_config = ConfigDict(use_enum_values=True)
    
    username: Optional[str] = Field(None, description="Поиск по точному совпадению имени")
    status: Optional[OperatorStatus] = Field(None, description="Фильтр по текущему статусу")
    
    