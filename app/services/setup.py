from typing import Callable, Awaitable
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import Redis

from app.repositories.ticket_repository import TicketRepository
from app.repositories.operator_repository import OperatorRepository
from app.repositories.client_repository import ClientRepository
from app.repositories.message_repository import MessageRepository

from app.services.ticket_service import TicketService
from app.services.operator_service import OperatorService
from app.services.client_service import ClientService
from app.services.message_service import MessageService

async def setup_services(app):
    redis_client = app['redis']
    
    def operator_service_factory(session: AsyncSession) -> OperatorService:
        """Фабрика для создания сервиса операторов."""
        return OperatorService(
            operator_repo=OperatorRepository(session)
        )
    
    def client_service_factory(session: AsyncSession) -> ClientService:
        """Фабрика для создания сервиса клиентов."""
        return ClientService(
            client_repo=ClientRepository(session)
        ) 
            
    def ticket_service_factory(session: AsyncSession) -> TicketService:
        """Фабрика для создания сервиса тикетов с конкретной сессией."""
        return TicketService(
            ticket_repo=TicketRepository(session),
            operator_service=operator_service_factory(session),
            client_service=client_service_factory(session),
            redis_client=redis_client
        )
    def message_service_factory(session: AsyncSession) -> MessageService:
        """Фабрика для создания сервиса сообщений."""
        return MessageService (
            message_repo=MessageRepository(session),
            ticket_service=ticket_service_factory(session),
            operator_service=operator_service_factory(session)
        )    

    # В aiohttp удобно создавать сервисы через middleware или хелпер
    # Но для начала просто положим их в app
    
    # Сохраняем фабрики в приложение
    
    # Основные сервисы
    app['ticket_service'] = ticket_service_factory
    app['operator_service'] = operator_service_factory
    app['client_service'] = client_service_factory
    app['message_service'] = message_service_factory
    
    # Для случаев, когда не нужна сессия (например, статистика из Redis)
    app['redis_client'] = redis_client