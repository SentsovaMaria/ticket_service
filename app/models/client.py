from typing import List

from sqlalchemy import  String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.mixins import TimestampMixin

# TODO порядок важен в наследовании, разобраться 
class Client(TimestampMixin, Base):
    __tablename__ = "clients" # имя таблицы в PostgreSQL
    
    # наименование поля колонки: тип данных в питоне = тип данных в бд и доп ограничения.
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True)    
    
    # связь с тикетами. 
    tickets: Mapped[List["Ticket"]] = relationship(back_populates="client")