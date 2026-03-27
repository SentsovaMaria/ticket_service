from typing import List

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import OperatorStatus
from app.models.mixins import TimestampMixin

# Модель Оператора
class Operator(TimestampMixin, Base):
    __tablename__ = "operators"
    # TODO индексы похоже добавляются в модель. и потом миграция их накатывает. 
    # ну или сразу создает. Добавить индексы по username
    
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    status: Mapped[OperatorStatus] = mapped_column(default=OperatorStatus.OFFLINE)
    
    # передаем строкой, потому что могут быть циклические ссылки
    tickets: Mapped[List["Ticket"]] = relationship(back_populates="operator")