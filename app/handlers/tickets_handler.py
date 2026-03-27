# app/handlers/ticket_handlers.py
from http import HTTPStatus

from aiohttp import web
from app.schemas.ticket import TicketCreateSchema, TicketFiltersSchema, TicketReadSchema, TicketUpdateSchema
from app.utils.decorators import handle_validation_errors, parse_url_param
from app.schemas.common import PaginatedResponse, PaginationSchema

routes = web.RouteTableDef()

@routes.post('/api/v1/tickets')
@handle_validation_errors
async def create_ticket_handler(request):
    """
    Создание нового тикета.
    """    
    payload = TicketCreateSchema.model_validate(await request.json())
    
    #достаем сессию
    async with request.app['db_session_factory']() as session:
        # в сервис используем сессию
        service = request.app['ticket_service'](session)
        
        new_ticket = await service.create(payload)
        
        await session.commit()
        
        return web.json_response(TicketReadSchema.model_validate(new_ticket).model_dump(mode='json'),
            status=HTTPStatus.CREATED
        )
# --------------------------------------------------------------
@routes.get('/api/v1/tickets/{id}')
@parse_url_param('id')
async def get_ticket_handler(request):
    """
    Получение информации о тикете по идентификатору
    """    
    ticket_id = request['id'] 
    
    async with request.app['db_session_factory']() as session:
        service = request.app['ticket_service'](session)
        
        ticket = await service.get_by_id_unsafe(ticket_id)
        
        return web.json_response(TicketReadSchema.model_validate(ticket).model_dump(
            mode='json',  
            exclude_none=False  # Включаем None значения
        ))  
# ----------------------------------------------------------------
@routes.patch('/api/v1/tickets/{id}')
@handle_validation_errors
@parse_url_param('id')
async def update_ticket_handler(request: web.Request) -> web.Response:
    """
    Обновление данных тикета (статус и/или оператор).
    """
    ticket_id = request['id']           
    payload = TicketUpdateSchema.model_validate( await request.json())
    
    async with request.app['db_session_factory']() as session:
        service = request.app['ticket_service'](session)
        
        # Обновление тикета (сервис сам проверит переход статуса)
        updated_ticket = await service.update(ticket_id, payload)
        
        await session.commit()
        
        return web.json_response(TicketReadSchema.model_validate(updated_ticket).model_dump(
            mode='json',
            exclude_none=False
        ))   

#----------------------------------------------------------------------- 
@routes.post('/api/v1/tickets/filter')
@handle_validation_errors
async def filter_tickets_handler(request):
    """
    Получение списка тикетов с пагинацией и фильтрацией.    
    """
    pagination = PaginationSchema.model_validate(dict(request.query))
    filter_data = TicketFiltersSchema.model_validate(await request.json())
    
    async with request.app['db_session_factory']() as session:
        service = request.app['ticket_service'](session)
        
        tickets = await service.get_all_by_filter(
            offset=pagination.offset, 
            limit=pagination.limit,
            **filter_data.model_dump(exclude_none=True))
                
        response = PaginatedResponse[TicketReadSchema].model_validate(tickets)

        return web.json_response(response.model_dump(mode='json'))    
#-----------------------------------------------------------------------         
