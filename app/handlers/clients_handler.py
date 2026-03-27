from http import HTTPStatus
import logging
from aiohttp import web

from app.schemas.client import ClientCreateSchema, ClientFilterSchema, ClientReadSchema, ClientUpdateSchema
from app.utils.decorators import handle_validation_errors, parse_id, parse_url_param
from app.schemas.common import PaginatedResponse, PaginationSchema

routes = web.RouteTableDef()

logger = logging.getLogger(__name__)
# ---------------------------------------------------------------
@routes.post('/api/v1/clients')
@handle_validation_errors
async def create_client_handler(request: web.Request) -> web.Response:
    """
    Регистрация нового клиента в системе.
    """
    #Получаем данные из тела запроса
    payload = ClientCreateSchema.model_validate(await request.json())
    async with request.app['db_session_factory']() as session:
        
        # тут будет не объект, а функция(фабрика)для создания сервиса операторов
        factory = request.app['client_service'](session)
        
        client_service = factory
        
        new_client = await client_service.create(payload)

    return web.json_response(ClientReadSchema.model_validate(new_client).model_dump(mode='json'),status=HTTPStatus.CREATED)

# ---------------------------------------------------------------
@routes.get('/api/v1/clients/{id}')
@parse_url_param('id')
async def get_client_handler(request: web.Request) -> web.Response:
    """
    Получение данных клиента по идентификатору.
    """
    client_id = request['id'] 
    async with request.app['db_session_factory']() as session:
        
        client_service = request.app['client_service'](session)
        
        # Если клиент не будет найден, сервис выбросит NotFoundError, 
        # и наш Middleware сам отдаст 404
        
        client = await client_service.get_by_id_unsafe(client_id)
        # отдаем JSON, сериализованный через Pydantic
        
        return web.json_response(ClientReadSchema.model_validate(client).model_dump(mode='json')) 

# ---------------------------------------------------------------
@routes.patch('/api/v1/clients/{id}')
@handle_validation_errors
@parse_url_param('id')
async def update_client_handler(request: web.Request) -> web.Response:
    """
    Обновление данных клиента (имя и/или email).При этом хоть одно поле для обновления 
    должно присутствовать в теле запроса. Иначе будет ошибка валидации.
    """
    
    client_id = request['id']     
    payload = ClientUpdateSchema.model_validate(await request.json())   

    async with request.app['db_session_factory']() as session:
        client_service = request.app['client_service'](session)

        # метод update в сервисе обновит только переданные поля
        updated_client = await client_service.update(client_id, payload)
        
        await session.commit()

        return web.json_response(
            ClientReadSchema.model_validate(updated_client).model_dump(mode='json')
        )
# ---------------------------------------------------------------
@routes.post('/api/v1/clients/filter')
async def filter_clients_handler(request: web.Request) -> web.Response:
    pagination = PaginationSchema.model_validate(dict(request.query))
    
    filter_data = ClientFilterSchema.model_validate(await request.json())

    async with request.app['db_session_factory']() as session:
        
        client_service = request.app['client_service'](session)  
    
        # В сервис передаем уже проверенные числа
        clients = await client_service.get_all_by_filter(
            offset=pagination.offset,
            limit=pagination.limit,
            **filter_data.model_dump(exclude_none=True)        
    )
        response = PaginatedResponse[ClientReadSchema].model_validate(clients)

        return web.json_response(response.model_dump(mode='json'))        