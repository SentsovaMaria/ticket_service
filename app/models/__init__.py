from app.models.base import Base
from app.models.client import Client
from app.models.operator import Operator
from app.models.ticket import Ticket
from app.models.message import Message
from app.models.enums import TicketStatus, TicketPriority, OperatorStatus
# миксин не указываем. это не отдельная сущность.
__all__ = [
    "Base",
    "Client",
    "Operator",
    "Ticket",
    "Message",
    "TicketStatus",
    "TicketPriority",
    "OperatorStatus",
]