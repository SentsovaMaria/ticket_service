import logging

from app.exceptions import AppDuplicateEntityError
from app.models.client import Client
from app.schemas.client import ClientCreateSchema, ClientCreateSchema, ClientUpdateSchema
from app.services.base_service import BaseService
from app.repositories.client_repository import ClientRepository

logger = logging.getLogger(__name__)

class ClientService(BaseService[Client]):
    
    def __init__(self, client_repo: ClientRepository):
        super().__init__(client_repo)
    # --------------------------------------------------------------------

    async def create(self, payload: ClientCreateSchema) -> Client:
        """Создание нового клиента. 
        Args:
            payload (ClientCreateSchema): данные клиента

        Raises:
            AppBusinessLogicError: выбрасывается, если клиент с такой почтой существует

        Returns:
            Client: данные клиента
        """
        logger.info(f"Регистрация нового клиента: {payload.email}")
        # проверяем уникальность нового клиента по почте
        existing_client = await self.repository.get_by_email(payload.email)
        
        if existing_client:
            logger.warning(f"Регистрация отклонена: email '{payload.email}' уже занят")
            # выбрасываем конфликт
            raise AppDuplicateEntityError(payload.email)
        # model_dump берет ваш объект схемы (Pydantic-модель) и превращает его в обычный Python-словарь (dict).
        # Зачем: База данных и репозитории обычно не знают, что такое Pydantic-схема. 
        # Им нужны стандартные структуры данных Python, чтобы работать дальше.
        # там есть дополнения типа exclude. и туда можно перечислить поля, которые в словарь не надо пихать
        client_data = payload.model_dump()
        # ** - распаковал словарь в аргументы метода репозитория.
        return await self.repository.create(**client_data)
    # --------------------------------------------------------------------
    async def update(self, client_id: int, payload: ClientUpdateSchema) -> Client:
        """Обновление данных клиента

        Args:
            client_id (int): идентификатор клиента
            payload (ClientUpdateSchema): входные данные для изменения

        Raises:
            AppDuplicateEntityError: выбрасывается, если при замене почты обнаружится, что такой клиент
            уже в системе зарегистрирован
        Returns:
            Client: обновленные данные клиента
        """
        logger.info(f"Обновление клиента ID: {client_id}")

        # Проверяем существование клиента. 
        # Метод get_by_id из BaseService сам выбросит NotFoundError(404), если его нет.
        client = await self.get_by_id_unsafe(client_id)

        # Подготавливаем данные для обновления.
        # exclude_unset=True важно: обновляем только те поля, которые клиент прислал в JSON.
        update_data = payload.model_dump(exclude_unset=True)

        new_email = update_data.get("email")
        # проверка уникальности Email
        if new_email and new_email != client.email:
            # проверяем, не занят ли новый email кем-то другим
            existing = await self.repository.get_by_email(new_email)
            if existing:
                logger.warning(f"Почта {new_email} уже занята другим клиентом")
                raise AppDuplicateEntityError(value=new_email)

        #  Выполняем обновление через репозиторий

        updated_client = await self.repository.update(client_id, **update_data)
        logger.info(f"Клиент {id} успешно обновлен")
        return updated_client
        