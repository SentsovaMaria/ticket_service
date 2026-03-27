"""Pydantic схемы."""
from app.schemas.client import ClientCreateSchema, ClientReadSchema, ClientUpdateSchema
from app.schemas.operator import OperatorCreateSchema, OperatorReadSchema, OperatorUpdateSchema
from app.schemas.ticket import TicketCreateSchema, TicketReadSchema, TicketUpdateSchema, TicketListSchema
from app.schemas.message import MessageCreateSchema, MessageReadSchema


__all__ = [
    "ClientCreateSchema",
    "ClientReadSchema", 
    "ClientUpdateSchema",
    "OperatorCreateSchema",
    "OperatorReadSchema",
    "OperatorUpdateSchema",
    "TicketCreateSchema",
    "TicketReadSchema", 
    "TicketUpdateSchema",
    "TicketListSchema",
    "MessageCreateSchema",
    "MessageReadSchema",
    "PaginationParams",
    "TicketFiltersSchema",
]