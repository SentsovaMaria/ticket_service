from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional
from app.models.enums import TicketPriority, TicketStatus
from app.models.mixins import EnumUpperMixin, ForbiddenEmptyMixin

#вобщем это обычные дтошки. тут можно определенную простенькую валидацию
# TODO интересно, какой эксепшен выпадет, если я передам что-то не то. ожидаю статус 4**
class TicketBase(BaseModel):
    # три точки - значит, обязательное поле для ввода
    subject: str = Field(..., min_length=3, max_length=120)
    description: str = Field(..., min_length=10)

# -----------------------------------------------------------------
# Схема для создания тикета.
# TODO посмотреть, как отработает, если полей задать больше
class TicketCreateSchema(TicketBase):
    client_id: int
    # приоритет не обязательный
    priority: Optional[TicketPriority] = None    
# -----------------------------------------------------------------
# Схема для ответа 
class TicketReadSchema(TicketBase):
    id: int
    status: TicketStatus
    priority: TicketPriority
    created_at: datetime # несмотря на то, что это технические поля. и их обычно не выводят.
    updated_at: datetime# я хочу на них посмотреть
    operator_id: Optional[int] = None
    # Эта настройка позволяет Pydantic читать данные прямо из объектов SQLAlchemy
    model_config = ConfigDict(from_attributes=True) 
        
# -----------------------------------------------------------------
# Без BaseModel пидантик не поймет, что это его подопечный
class TicketUpdateSchema(ForbiddenEmptyMixin, EnumUpperMixin, BaseModel):
    # id:int будем передавать в урле
    status: Optional[TicketStatus] = None    
    description: Optional[str] = None
    priority: Optional[TicketPriority] = None 
    operator_id: Optional[int] = None 
# --------------------------------------------------------
class TicketFiltersSchema(EnumUpperMixin, BaseModel):
    """Схема фильтрации тикетов."""    
    status: Optional[TicketStatus] = None
    priority: Optional[TicketPriority] = None
    client_id: Optional[int] = None
    operator_id: Optional[int] = None    
    
#----------------------------------------------------------
class TicketListSchema(BaseModel):
    """
    Схема для списка тикетов (оптимизированная).
    
    Не наследуется от TicketReadSchema, чтобы явно контролировать поля.
    """
    id: int
    client_id: int
    subject: str
    status: TicketStatus
    priority: TicketPriority
    created_at: datetime
    operator_id: Optional[int] = None
    
    model_config = ConfigDict(from_attributes=True)
    
    def model_dump(self, *args, **kwargs):
        """Кастомная сериализация для JSON."""
        data = super().model_dump(*args, **kwargs)
        # Конвертируем Enum в строки
        data['status'] = data['status'].value
        data['priority'] = data['priority'].value
        # Конвертируем datetime в ISO строки
        data['created_at'] = data['created_at'].isoformat()
        return data 