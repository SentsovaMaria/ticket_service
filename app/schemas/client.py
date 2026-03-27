from typing import Optional

from pydantic import BaseModel, EmailStr, ConfigDict, Field
from app.models.mixins import ForbiddenEmptyMixin

class ClientBase(BaseModel):
    name: str = Field(..., min_length=3, max_length=50, description="Имя клиента")
# -----------------------------------------------------------------
class ClientCreateSchema(ClientBase):
    email: EmailStr 
# -----------------------------------------------------------------

class ClientReadSchema(ClientBase):
    id: int    
    email: str

    model_config = ConfigDict(from_attributes=True)
# -----------------------------------------------------------------
    
class ClientUpdateSchema(ForbiddenEmptyMixin,BaseModel):
    name: Optional[str] = Field(None, min_length=3, max_length=50)
    email: Optional[EmailStr] = None    
    
# -----------------------------------------------------------------
class ClientFilterSchema(BaseModel):
    """Схема для фильтрации списка операторов."""    
    model_config = ConfigDict(use_enum_values=True)
    # TODO потом сделать фильтрацию по имени или почте с LIKE