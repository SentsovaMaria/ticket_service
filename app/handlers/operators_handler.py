from http import HTTPStatus
from urllib import response
from aiohttp import web

from app.schemas.operator import OperatorCreateSchema, OperatorFilterSchema, OperatorReadSchema, OperatorUpdateSchema
from app.utils.decorators import handle_validation_errors, parse_url_param
from app.schemas.common import PaginatedResponse, PaginationSchema

routes = web.RouteTableDef()

# ---------------------------------------------------------------
# TODO итак. можно это оформлять как методы класса. тогда будет легче работать с зависимостями. 
# Но пропадет декоратор и придется писать отдельно роуты. что мне неудобно.
# выяснить, как как лучше 
@routes.post('/api/v1/operators')
@handle_validation_errors
async def create_operator_handler(request: web.Request) -> web.Response:
    """
    Регистрация нового оператора в системе.
    """
    payload = OperatorCreateSchema.model_validate(await request.json())
        
    async with request.app['db_session_factory']() as session:
        # тут будет не объект, а функция(фабрика)для создания сервиса операторов
        factory = request.app['operator_service']
        # а вот тут создаем объект сервиса
        # TODO фактори можно убрать, там ниже сделала без этой переменной. она по сути лишняя
        operator_service = factory(session) 

        new_operator = await operator_service.create(payload)
        
        await session.commit()

        return web.json_response(
            OperatorReadSchema.model_validate(new_operator).model_dump(mode='json'),
            status=HTTPStatus.CREATED
        )
# ---------------------------------------------------------------
@routes.get('/api/v1/operators/{id}')
# TODO можно апив1 вынести и добавлять к каждому еп. в основном файле роутов
@parse_url_param('id')
async def get_operator_handler(request: web.Request) -> web.Response:
    """
    Получение данных оператора по идентификатору.
    """
    operator_id = request['id'] 
    async with request.app['db_session_factory']() as session:
        operator_service = request.app['operator_service'](session)
        
        operator = await operator_service.get_by_id_unsafe(operator_id)

        return web.json_response(
            OperatorReadSchema.model_validate(operator).model_dump(mode='json')
        )
# ---------------------------------------------------------------
@routes.patch('/api/v1/operators/{id}')
@handle_validation_errors
@parse_url_param('id')
async def update_operator_handler(request: web.Request) -> web.Response:
    """
    Обновление данных оператора(имя, статус). При этом хоть одно поле для обновления 
    должно присутствовать в теле запроса. Иначе будет ошибка валидации.
    """
    operator_id = request['id'] 
    payload = OperatorUpdateSchema.model_validate(await request.json() )
    
    async with request.app['db_session_factory']() as session:
        operator_service = request.app['operator_service'](session)

        # метод update в сервисе обновит только переданные поля
        updated_operator = await operator_service.update(operator_id, payload)

        await session.commit()
        
        return web.json_response(OperatorReadSchema.model_validate(updated_operator).model_dump(mode='json')
        )

# ---------------------------------------------------------------
@routes.post('/api/v1/operators/filter')
async def filter_operators_handler(request: web.Request) -> web.Response:
    """
    Поиск операторов по фильтру с пагинацией. 
    Фильтр и параметры пагинации передаются в теле запроса.
    """
    pagination = PaginationSchema.model_validate(dict(request.query))
    # except ValidationError as e:
        # Если прислали limit="abc", Pydantic выкинет ошибку
        # raise AppParameterError(f"Ошибка в параметрах пагинации: {e.errors()}")

    filter_data = OperatorFilterSchema.model_validate(await request.json())

    async with request.app['db_session_factory']() as session:
        operator_service = request.app['operator_service'](session)  
    
        operators = await operator_service.get_all_by_filter(
            offset=pagination.offset,
            limit=pagination.limit,
            **filter_data.model_dump(exclude_none=True)        
    )

        response = PaginatedResponse[OperatorReadSchema].model_validate(operators, from_attributes=True)

        return web.json_response(response.model_dump(mode='json'))      