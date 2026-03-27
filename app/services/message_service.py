import logging

from app.models.message import Message

from app.models.enums import MessageSenderType, TicketStatus
from app.exceptions import AppBusinessLogicError
from app.repositories.message_repository import MessageRepository
from app.schemas.message import MessageCreateSchema, MessageDeleteSchema, MessageFilterSchema
from app.services.base_service import BaseService
from app.services.ticket_service import TicketService
from app.services.operator_service import OperatorService
from app.models.ticket import Ticket
from app.schemas.ticket import TicketUpdateSchema

logger = logging.getLogger(__name__)

class MessageService(BaseService[Message]):
    def __init__(self, message_repo : MessageRepository, ticket_service:TicketService, operator_service: OperatorService):
        super().__init__(message_repo)
        # нижнее подчеркивание - это типа протектед
        self._ticket_service = ticket_service        
        self._operator_service = operator_service
        
    async def create(self, ticket_id: int, payload: MessageCreateSchema):
        """
        Создает сообщение на основе схемы и обновляет статус тикета.
        """
        logger.info(f"Создание нового сообщения для тикета ID: {ticket_id}")
        
        ticket = await self._ticket_service.get_by_id_unsafe(ticket_id)
        if ticket.status == TicketStatus.CLOSED:
            logger.error(f"Попытка добавить сообщение в закрытый тикет ID: {ticket_id}")
            raise AppBusinessLogicError("Нельзя писать в закрытый тикет")
        
        # Проверка есть ли такой сендер
        await self._validate_sender(payload.sender_id, payload.sender_type, ticket)
                
        # Мы берем данные из схемы и добавляем ticket_id из урла
        message_data = payload.model_dump(mode='json')
        message_data["ticket_id"] = ticket_id
        
        new_message = await self.repository.create(**message_data)
        
        #  автоматическое управление статусом тикета 
        await self._update_ticket_status_after_message(ticket_id, payload.sender_type)
        
        return new_message
    
    async def _validate_sender(self, id: int, type: MessageSenderType, ticket: Ticket):
        # TODO интересно, а стоит ли проверять, что клиент тикета совпадает с клиентом сообщения для этого тикета.
        # тоже самое и про оператора. 
        # Вообще обсудить.Допустим любой оператор может писать, но клиент только тот,что указан в тикете 
        """
            Внутренний метод для валидации отправителя сообщения.
            Проверяет, что отправитель существует.
        """
        if type == MessageSenderType.OPERATOR:
            await self._operator_service.get_by_id_unsafe(id)
        elif type == MessageSenderType.CLIENT:
            #   Проверяем, что тикет принадлежит этому клиенту
                if ticket.client_id != id:
                    logger.warning(f"Клиент {id} пытается писать в чужой тикет {ticket.id}")
                    raise AppBusinessLogicError("У вас нет доступа к этому тикету.")
    
    async def _update_ticket_status_after_message(self, ticket_id: int, sender_type: MessageSenderType):
        # TODO тут тонкий момент. если оператор не задан, то получается статус new.
        # от того, что клиент напишет сообщение, статус статус должен перейти в вайтинг,
        # но этот переход запрещен. мы не разрешаем толкать статусы без оператора.
        logger.info(f"Обновление статуса тикета ID: {ticket_id} после нового сообщения от {sender_type.value}") 
        status = None
        if sender_type == MessageSenderType.OPERATOR:
            # Оператор ответил -> тикет переходит в ожидание ответа клиента
            status = TicketStatus.WAITING
        elif sender_type == MessageSenderType.CLIENT:
            # Клиент ответил -> тикет снова в работе у оператора
            status = TicketStatus.IN_PROGRESS
        await self._ticket_service.update(ticket_id, TicketUpdateSchema(status=status))
#       ---------------------------------------------------------------
    async def delete_by_id(self,id:int, payload:MessageDeleteSchema)->bool:
        logger.info(f"Удаление сообщения ID: {id} от отправителя {payload.sender_type.value} с ID: {payload.sender_id}")    
        message = await self.get_by_id_unsafe(id)
        # Проверяем, что отправитель сообщения совпадает с тем, кто пытается удалить его
        if message.sender_id != payload.sender_id or message.sender_type != payload.sender_type.value:
            logger.error(f"Пользователь {payload.sender_type.value} с ID: {payload.sender_id} пытается удалить сообщение ID: {id}, которое он не отправлял")  
            raise AppBusinessLogicError("Вы не можете удалить это сообщение")

        result = await self.repository.delete_by_id(id)
        if result:
            await self.repository.session.commit()
            logger.info(f"Сообщение {id} успешно удалено из БД")
        return result
#       ---------------------------------------------------------------
    async def get_messages_history(self, ticket_id: int, filters: MessageFilterSchema):
        #тут конечно проверку надо на полномочия. пока без нее
        logger.info(f"Получение сообщений для тикета ID: {ticket_id} с фильтрами: limit={filters.limit}, last_id={filters.last_id}")
        return await self.repository.get_history(ticket_id, last_id = filters.last_id, limit =filters.limit)    