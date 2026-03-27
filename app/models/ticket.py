from typing import List, Optional

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

from app.models.enums import TicketPriority, TicketStatus
from app.models.mixins import TimestampMixin


# Модель Тикета (Обращения)
class Ticket(TimestampMixin, Base):
    __tablename__ = "tickets"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    subject: Mapped[str] = mapped_column(String(255)) 
    description: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    priority: Mapped[TicketPriority] = mapped_column(default=TicketPriority.MEDIUM)
    status: Mapped[TicketStatus] = mapped_column(default=TicketStatus.NEW)    
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"))
    # поле может быть пустым (например, когда оператор еще не назначен)
    operator_id: Mapped[Optional[int]] = mapped_column(ForeignKey("operators.id"), nullable=True)
    
    client: Mapped["Client"] = relationship(back_populates="tickets")
    operator: Mapped["Operator"] = relationship(back_populates="tickets")
    messages: Mapped[List["Message"]] = relationship(back_populates="ticket", cascade="all, delete-orphan")