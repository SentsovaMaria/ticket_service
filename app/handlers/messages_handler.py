from email import message
from http import HTTPStatus
from aiohttp import web

from app.schemas.message import MessageCreateSchema, MessageDeleteSchema, MessageFilterSchema, MessageReadSchema
from app.utils.decorators import handle_validation_errors, parse_url_param

routes = web.RouteTableDef()

# ---------------------------------------------------------------
@routes.post('/api/v1/tickets/{id}/messages')
@handle_validation_errors
@parse_url_param('id')
async def create_message_handler(request: web.Request) -> web.Response:
    """
    Добавление нового сообщения в тикет.
    """
    ticket_id = request['id']
    
    payload = MessageCreateSchema.model_validate(await request.json())    

    async with request.app['db_session_factory']() as session:
        service = request.app['message_service'](session)

        # Сервис сам проверит: существует ли тикет и может ли этот автор писать в него
        new_message = await service.create(ticket_id, payload)
        
        await session.commit()
        
        return web.json_response(
            MessageReadSchema.model_validate(new_message).model_dump(mode='json'),
            status=HTTPStatus.CREATED
        )

# ---------------------------------------------------------------
@routes.delete('/api/v1/messages/{id}')
@handle_validation_errors
@parse_url_param('id')
async def delete_message_handler(request: web.Request) -> web.Response:
    """
    Удаление сообщения.
    """
    message_id = request['id']
    payload = MessageDeleteSchema.model_validate(await request.json())

    async with request.app['db_session_factory']() as session:
        service = request.app['message_service'](session)

        # Сервис сам проверит: существует ли сообщение
        await service.delete_by_id(message_id, payload)

        await session.commit()

        return web.json_response(status=HTTPStatus.NO_CONTENT)
    
# ---------------------------------------------------------------
@routes.get('/api/v1/ticket/{id}/messages')
@handle_validation_errors
@parse_url_param('id')
async def get_messages_handler(request: web.Request) -> web.Response:
    """
    Получение списка сообщений тикета с пагинацией. 
    Количество сообщений и идентификатор последнего сообщения для пагинации 
    передаются через query-параметры.
    """
    ticket_id = request['id']
    
    # Собираем фильтры из параметров запроса ?limit=10&last_id=5
    filters = MessageFilterSchema.model_validate(dict(request.query))

    async with request.app['db_session_factory']() as session:
        service = request.app['message_service'](session)
        
        messages = await service.get_messages_history(ticket_id, filters)
        
        return web.json_response([
                MessageReadSchema.model_validate(m).model_dump(mode='json') 
                for m in messages])
# -----------------------------------------------------------------
