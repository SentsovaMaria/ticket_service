from enum import Enum
from typing import Self, Union, get_origin
from typing_extensions import get_args

from pydantic import ValidationInfo, field_validator, model_validator
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import func
from datetime import datetime

from app.exceptions import AppEmptyBodyError

# Миксин для автоматического добавления времени создания и обновления
# подмешается во все классы, которые от него унаследуются
class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), 
        onupdate=func.now()
    )
#----------------------------------------------------------------------    
#автоматически преобразует строки enum в верхний регистр при валидации, 
# чтобы не было проблем с несовпадением регистра при работе с базой данных и JSON 
class EnumUpperMixin:
    @field_validator("*", mode="before")
    @classmethod
    def cast_enums_to_upper(cls, v, info: ValidationInfo):
        if not isinstance(v, str):
            return v

        field_type = cls.model_fields[info.field_name].annotation
        origin = get_origin(field_type)

        subtypes = get_args(field_type) if origin is Union else (field_type, )
        is_enum = any(
            isinstance(t, type) and issubclass(t, Enum) 
            for t in subtypes if isinstance(t, type)
        )

        return v.upper() if is_enum else v    
#---------------------------------------------------------------------- 
# Тело запроса не должно быть пустым. удобно при апдейте
class ForbiddenEmptyMixin:
    @model_validator(mode='after')
    def check_not_empty(self) -> Self:
        if not self.model_dump(exclude_unset=True):
            raise AppEmptyBodyError()
        return self