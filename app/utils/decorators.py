import json
from functools import wraps
from aiohttp import request, web
from pydantic import ValidationError

def handle_validation_errors(func):
    from app.exceptions import AppError, AppValidationError
    """Декоратор для обработки ошибок валидации в handlers."""
    
    @wraps(func)
    async def wrapper(request: web.Request):
        try:
            return await func(request)
        except ValidationError as e:
            raise AppError(
                "Ошибка валидации данных", 
                details=e.errors()
            ) from e
        except json.JSONDecodeError as e:
            raise AppValidationError(
                "Некорректный формат JSON"
            ) from e
    
    return wrapper

# на вход функция, которую мы декорируем
def parse_id(func):    # sourcery skip: avoid-builtin-shadow
    """Декоратор для извлечения и валидации id"""
    from ticket_service.app.exceptions import AppError
    @wraps(func)
#      - это декоратор из functools:
# Проблема: Без @wraps, у обернутой функции теряются метаданные (имя, docstring, аннотации)
# Решение: @wraps копирует атрибуты исходной функции в обертку
    # wrapper: Внутренняя функция, которая будет вызвана вместо оригинальной
    async def wrapper(request: web.Request):
        try:
            id = int(request.match_info['id'])
            # Добавляем id в request для использования в handler
            request['id'] = id
            return await func(request)
        except (ValueError, KeyError):
            raise AppError("ID должен быть числом")
    
    return wrapper

def parse_url_param(param_name: str, target_name: str = None):
    """
    Декоратор для извлечения и валидации параметра из URL.
    
    Args:
        param_name: Имя параметра в URL (например, 'id', 'ticket_id')
        target_name: Имя ключа в request для сохранения значения.
                    Если не указан, используется param_name
    
    Примеры:
        @parse_url_param('id')
        async def handler(request):
            operator_id = request['id']  # param_name = 'id'
        
        @parse_url_param('ticket_id', target_name='ticket_id')
        async def handler(request):
            ticket_id = request['ticket_id']
        
        @parse_url_param('user_id', target_name='uid')
        async def handler(request):
            user_id = request['uid']  # используем другое имя
    """
    from app.exceptions import AppError
    def decorator(func):
        @wraps(func)
        async def wrapper(request: web.Request):
            try:
                # Извлекаем значение из URL
                value = int(request.match_info[param_name])
                
                # Определяем ключ для сохранения в request
                key = target_name or param_name
                
                # Сохраняем в request
                request[key] = value
            except (ValueError, KeyError):
                # Формируем понятное сообщение об ошибке
                param_display = param_name.replace('_', ' ').title()
                raise AppError(
                    f"{param_display} должен быть числом",
                    status_code=400
                )
            #  и только если с параметрами всё ок, вызываем функцию ВНЕ блока try-except
            # иначе перехватывает не свои ошибки и выдает не правильное сообщение
            return await func(request)
        return wrapper
    return decorator