import logging
from http import HTTPStatus
from aiohttp import web

from app.exceptions import AppError, AppNotFoundError

logger = logging.getLogger(__name__)

@web.middleware
async def error_handling_middleware(request, handler):
    """
    Middleware для централизованной обработки всех ошибок.
    """
    try:
        return await handler(request)
    
    # except AppNotFoundError as e:
    #     # Обработка ситуации "не найдено"
    #     logger.info(f"Resource not found: {e}")
    #     return web.json_response(
    #         {"error": e.message or "Ресурс не найден"}, 
    #         status=HTTPStatus.NOT_FOUND
    #     )
    # тут указали родителя. должен перехватывать все наши ошибки
    except AppError as e:
        # Это "наша" ошибка, 
        return web.json_response(
            {"error": e.message, "details": e.details or {}}, 
            status=e.status_code
        )
    
    except web.HTTPException as e:
        # Ошибки самого aiohttp (например, 404 если роут не найден)
        return web.json_response(
            {"error": e.reason}, 
            status=e.status_code
        )
    
    except Exception as e:
        # Непредвиденная катастрофа (база, код и т.д.)
        logger.exception("Unexpected server error: %s", str(e))
        return web.json_response(
            {"error": "Internal Server Error"}, 
            status=HTTPStatus.INTERNAL_SERVER_ERROR
        )