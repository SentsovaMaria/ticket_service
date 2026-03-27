from itertools import count
import json
import logging
from multiprocessing.connection import Client
from pydoc import cli
from typing import Dict, Optional

from app.models.enums import TicketStatus
from app.config import settings 
from app.constants.ticket_rules import TICKET_TRANSITIONS
from app.exceptions import AppBusinessLogicError, AppNotFoundError
from app.models.ticket import Ticket
from app.schemas.ticket import TicketCreateSchema, TicketUpdateSchema
from app.services.base_service import BaseService
from app.services.operator_service import OperatorService
from app.repositories.ticket_repository import TicketRepository
from app.services.client_service import ClientService
from redis.asyncio import Redis

logger = logging.getLogger(__name__)

class TicketService(BaseService[Ticket]):
    """
    Сервис для управления тикетами.
    
    Обеспечивает создание, обновление, получение статистики и очистку тикетов.
    Поддерживает автоматическое назначение операторов и кэширование статистики.
    """
    def __init__(self, ticket_repo: TicketRepository,
                operator_service: OperatorService,
                client_service: ClientService,     
                redis_client: Redis):
        """
        Инициализация         
        Args:
            ticket_repo: Репозиторий для работы с тикетами
            operator_service: Сервис для управления операторами
            client_service: Сервис для управления клиентами  
            redis_client: Клиент Redis для кэширования
        """
        super().__init__(ticket_repo)        
        self._operator_service = operator_service
        self._client_service = client_service
        self._redis = redis_client
        self._CACHE_KEY = "dashboard_stats"
    #---------------------------------------------------------------
    # TODO просто креате не подходит, потому что здесь еще и назначение оператора
    async def create(self, payload: TicketCreateSchema) -> Ticket:
        """
        Создает новый тикет с автоматическим назначением оператора.
        
        Алгоритм:
        1. Ищет свободного оператора
        2. Если оператор найден - назначает его и устанавливает статус IN_PROGRESS
        3. Если свободных операторов нет - тикет идет в очередь (статус NEW)
        4. Обновляет кэш статистики
        
        Args:
            payload: Данные для создания тикета
            
        Returns:
            Ticket: Созданный тикет
            
        Raises:
            BusinessLogicError: При ошибках бизнес-логики
        """
        logger.info(f"Создание нового тикета от клиента ID: {payload.client_id}")
        
        ticket_data = payload.model_dump()
        
        # Проверка, что клиент существует
        client_exists = await self._client_service.get_by_id(payload.client_id)
        if not client_exists:
            logger.error(f"Клиент с ID {payload.client_id} не найден")
            raise AppNotFoundError(f"Клиент с ID {payload.client_id} не зарегистрирован в системе") 
        # Поиск свободного оператора
        free_operator = await self._operator_service.find_free_operator()
        
        if free_operator:
            logger.info(f"Тикет автоматически назначен на оператора ID: {free_operator.id}")
            ticket_data["operator_id"] = free_operator.id
            ticket_data["status"] = TicketStatus.IN_PROGRESS 
        else:
            logger.warning("Нет свободных операторов. Тикет добавлен в очередь (статус NEW)")
            ticket_data["operator_id"] = None
            ticket_data["status"] = TicketStatus.NEW
        
        ticket = await self.repository.create(**ticket_data)
        # обновляем кеш
        await self._increment_status_count(ticket.status)
        return ticket    
    # ----------------------------------------------------------------
    async def update(self, ticket_id:int,payload:TicketUpdateSchema) -> Ticket:
        '''Обновление тикета. Можем менять статус, описание, приоритет.
        Тут же логика проверки переходов статусов и автоназначения при закрытии тикета.
        '''        
        logger.info(f"Обновление тикета ID: { ticket_id}")
        # Получаем текущий тикет
        ticket = await self.get_by_id_unsafe(ticket_id)

        # Проверяем, что оператор существует, если он указан в обновлении
        if payload.operator_id is not None:
            await self._operator_service.get_by_id_unsafe(payload.operator_id)

        if payload.status != None:        
            current_status = TicketStatus(ticket.status)
            self._validate_status_transition(current_status, payload.status)
            # TODO проверяем, что статус меняется при заданном операторе
            if payload.operator_id is None and ticket.operator_id is None:
                raise AppBusinessLogicError("Нельзя менять статус без оператора. Назначьте оператора для тикета.")

        updated = await self.repository.update(ticket_id,** payload.model_dump(exclude_unset=True))
        # обновление кеша, если статус изменился
        if payload.status != None: 
            await self._change_status_counts( old_status = current_status, new_status = payload.status)
            # автоназначение новой задачи при закрытии тикета
            if payload.status == TicketStatus.CLOSED and ticket.operator_id:
                # Если тикет закрывается, освобождаем оператора
                await self._assign_next_ticket_to_operator(ticket.operator_id)
        return updated
    
    def _validate_status_transition(self, old_status: TicketStatus, new_status: TicketStatus):
        """Внутренний метод для проверки логики переходов."""
        if old_status == new_status:
            raise AppBusinessLogicError(f"Тикет уже находится в статусе {old_status.value}")
        
        allowed = TICKET_TRANSITIONS.get(old_status, [])
        if new_status not in allowed:
            logger.error(f"Недопустимая смена статуса: {old_status} -> {new_status}")
            raise AppBusinessLogicError(f"Переход из {old_status} в {new_status} невозможен")
    
    async def _assign_next_ticket_to_operator(self, operator_id: int):
        """Ищет самый старый и приоритетный тикет в очереди и назначает его оператору."""
        next_ticket = await self.repository.get_next_in_queue()
        
        if next_ticket:
            logger.info(f"Оператор {operator_id} освободился. Назначаем ему тикет {next_ticket.id}")
            # TODO обновлять ли статус оператора?
            
            update_payload = TicketUpdateSchema(status=TicketStatus.IN_PROGRESS, operator_id = operator_id)
            # обновляем тикет из очереди: ставим оператора и статус IN_PROGRESS
            await self.update(
                next_ticket.id, 
                payload=update_payload
            )            
    #------------------------------------------------------------ 
    # redis
    #------------------------------------------------------------ 
    async def init_dashboard_cache(self):
        """
        Вызывается при старте или если Redis пуст. 
        Синхронизирует данные Redis с актуальным состоянием БД.
        """
        stats = await self.repository.get_count_by_statuses()
        # stats прилетает как {'NEW': 5, 'IN_PROGRESS': 10...}
        if stats:
            # Удаляем старый хэш и записываем новый
            await self._redis.delete(self._CACHE_KEY)
            # маппинг - зальет все одним махом
            await self._redis.hset(self._CACHE_KEY, mapping=stats)
        logger.info("Кэш дашборда успешно синхронизирован с БД")
    # ------------------------------------------------------------
    async def _increment_status_count(self, status: str, amount: int = 1):
        """Увеличивает счетчик конкретного статуса в Redis."""
        try:
            await self._redis.hincrby(self._CACHE_KEY, status, amount)
        except Exception as e:
            # просто пишем в лог, но не останавливаем работу
            logger.warning(f"Не удалось обновить инкремент в Redis: {e}")

    async def _change_status_counts(self, old_status: str, new_status: str):
        """
        Атомарно переносит единицу из одного статуса в другой.
        Используется при обновлении тикета.
        """
        try:
            # pipeline позволяет выполнить несколько команд Redis как одну атомарную операцию
            async with self._redis.pipeline(transaction=True) as pipe:
                pipe.hincrby(self._CACHE_KEY, old_status, -1)
                pipe.hincrby(self._CACHE_KEY, new_status, 1)
                await pipe.execute()
        except Exception as e:
            logger.warning(f"Не удалось пересчитать статусы в Redis: {e}")
        
    
    async def _update_dashboard_cache(self):
        """Считает тикеты в БД и сохраняет результат в Redis."""
        # Получаем данные из репозитория 
        stats = await self.repository.get_count_by_statuses()
        
        # stats выглядит как {'new': 5, 'in_progress': 2, ...}
        # Сохраняем в Redis как JSON-строку
        await self._redis.set(self._CACHE_KEY, json.dumps(stats))
# ------------------------------------------------------------------------
    async def get_dashboard_stats(self) -> Dict[str, int]:
        """
        Возвращает статистику по статусам тикетов.
        Сначала пытается взять данные из Redis, при их отсутствии — из БД.
        """
        logger.info("Запрос статистики дашборда")

        try:
            # 1. Пытаемся получить все поля из Hash в Redis
            # Вернет словарь вида {'NEW': '5', 'IN_PROGRESS': '2'} или пустой {}
            stats = await self._redis.hgetall(self._CACHE_KEY)

            # 2. Если данных в Redis нет (первый запуск или кэш сброшен)
            if not stats:
                logger.info("Кэш пуст, запускаю первичную инициализацию из БД")
                await self.init_dashboard_cache()
                stats = await self._redis.hgetall(self._CACHE_KEY)

            # 3. Приведение типов
            # Redis хранит всё как строки. Преобразуем значения в int для фронтенда.
            return {status: int(count) for status, count in stats.items()}

        except Exception as e:
            logger.error(f"Ошибка при получении статистики из Redis: {e}")
            # 4. Fail-safe: если Redis упал совсем, отдаем данные напрямую из БД
            # чтобы пользователь не видел пустой экран
            return await self.repository.get_count_by_statuses()
                
    
    # --------------------------------------------------------------
    async def cleanup(self, hours: Optional[int] = None):
        """
        Фоновая задача: закрывает тикеты, которые зависли в WAITING.
        Вызывается планировщиком (например, раз в час).
        """
        logger.info("Запуск очистки старевших тикетов...")
        threshold_hours = hours or settings.TICKET_WAITING_THRESHOLD_HOURS
        # Получаем количество  из репозитория
        count = await self.repository.close_old_tickets(hours=threshold_hours)
    
        if count > 0:
            await self.repository.session.commit()
            await self._update_dashboard_cache()
            logger.info(f"Очистка завершена. Закрыто тикетов: {count}")
        else:
            logger.info("Устаревших тикетов не обнаружено.")
        
        
    
    