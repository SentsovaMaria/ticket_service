from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime

from app.models.enums import MessageSenderType
from app.models.mixins import EnumUpperMixin

class MessageCreateSchema(EnumUpperMixin,BaseModel):
    text: str = Field(..., min_length=1, max_length=1000)
    sender_id: int    
    sender_type: MessageSenderType 

# -----------------------------------------------------------------
#TODO бывает вместо read->response. узнать, когда что используется
class MessageReadSchema(BaseModel):
    id: int
    ticket_id: int
    sender_id: int
    sender_type: MessageSenderType
    text: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# -----------------------------------------------------------------
class MessageDeleteSchema(EnumUpperMixin,BaseModel):    
    
    sender_id: int    
    sender_type: MessageSenderType 
#---------------------------------------------------------------
class MessageFilterSchema(BaseModel):
    limit: int = Field(20, ge=1, le=100)
    last_id: int | None = None