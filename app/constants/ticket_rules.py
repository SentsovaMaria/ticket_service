from typing import Dict, List
from app.models.enums import TicketStatus

# Карта переходов: Ключ — текущий статус, Значение — список разрешенных следующих
TICKET_TRANSITIONS: Dict[TicketStatus, List[TicketStatus]] = {
    TicketStatus.NEW: [
        TicketStatus.IN_PROGRESS
    ],
    TicketStatus.IN_PROGRESS: [
        TicketStatus.IN_PROGRESS, 
        TicketStatus.WAITING, 
        TicketStatus.RESOLVED
    ],
    TicketStatus.WAITING: [
        TicketStatus.IN_PROGRESS, 
        TicketStatus.CLOSED
    ],
    TicketStatus.RESOLVED: [
        TicketStatus.CLOSED, 
        TicketStatus.IN_PROGRESS
    ],
    TicketStatus.CLOSED: []  # Из закрытого перехода нет
}