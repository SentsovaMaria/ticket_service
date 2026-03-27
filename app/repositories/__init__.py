"""Репозитории для доступа к данным."""
from app.repositories.base_repository import BaseRepository
from app.repositories.client_repository import ClientRepository
from app.repositories.operator_repository import OperatorRepository
from app.repositories.ticket_repository import TicketRepository
from app.repositories.message_repository import MessageRepository

__all__ = [
    "BaseRepository",
    "ClientRepository",
    "OperatorRepository",
    "TicketRepository",
    "MessageRepository",
]