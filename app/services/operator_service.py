import logging
from typing import Optional

from app.exceptions import AppDuplicateEntityError, AppError, AppValidationError, AppBusinessLogicError
from app.models.operator import Operator
from app.repositories.operator_repository import OperatorRepository
from app.schemas.operator import OperatorCreateSchema, OperatorUpdateSchema
from app.services.base_service import BaseService

# Настраиваем логгер для этого модуля
logger = logging.getLogger(__name__)

class OperatorService(BaseService[Operator]):
    def __init__(self, operator_repo: OperatorRepository):
        super().__init__(operator_repo)
        
    # --------------------------------------------------------------------
    async def create(self, payload: OperatorCreateSchema) -> Operator:
        """Создание нового оператора. 
        Если статус не задан, то по умолчанию offline

        Args:
            payload (OperatorCreateSchema): данные оператора

        Raises:
            AppBusinessLogicError: выбрасывается, если оператор с таким имененм существует

        Returns:
            Operator: данные оператора
        """
        logger.info(f"Регистрация нового оператора: {payload.username}")
        # проверяем уникальность нового оператора по имени
        existing_operator = await self.repository.get_by_username(payload.username)
        
        if existing_operator:
            logger.warning(f"Регистрация отклонена: имя '{payload.username}' уже занято")
            # выбрасываем конфликт
            raise AppDuplicateEntityError(payload.username)
        
        operator_data = payload.model_dump()
        
        return await self.repository.create(**operator_data)
    # --------------------------------------------------------------------   
    async def update(self, id: int, payload: OperatorUpdateSchema) -> Operator:
        """Обновление данных оператора. Можно менять статус и/или имя

        Args:
            id (int): идентификатор оператора
            payload (OperatorUpdateSchema): входные данные для изменения

        Raises:
            AppDuplicateEntityError: выбрасывается, если при замене имени обнаружится, что такой оператор
            уже в системе зарегистрирован

        Returns:
            Operator: обновленные данные оператора
        """
        logger.info(f"Обновление оператора ID: {id}")

        # проверяем существование оператора (get_by_id кинет NotFoundError, если надо)
        operator = await self.get_by_id_unsafe(id)

        # Извлекаем только переданные поля
        update_data = payload.model_dump(exclude_unset=True)

        # Если меняется имя — проверяем его уникальность
        new_username = update_data.get("username")
        if new_username and new_username != operator.username:
            existing = await self.repository.get_by_username(new_username)
            if existing:
                logger.warning(f"Имя '{new_username}' уже занято другим оператором")
                raise AppDuplicateEntityError(value=new_username)

        # Сохраняем изменения через репозиторий. если будет ошибка, то наш обработчик
        # перехватит
        updated_operator = await self.repository.update(id, **update_data)
        logger.info(f"Оператор {id} успешно обновлен")
        return updated_operator
    #---------------------------------------------------------------------- 
    
    async def find_free_operator(self) -> Optional[Operator]:
        """Поиск свободного оператора """
        # Логируем только факт поиска
        logger.debug("Запуск поиска свободного оператора...")
        return await self.repository.get_available_operator()    