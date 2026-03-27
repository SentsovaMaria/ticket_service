from http import HTTPStatus

from app.constants.messages import OBJECT_ALREADY_EXISTS, OBJECT_NOT_FOUND, UPDATE_FIELD_REQUIRED, VALIDATION_ERROR
# TODO можно разнести по файлам. 
class AppError(Exception):
    """Базовое исключение нашего приложения"""
    def __init__(self, message: str, status_code: int = 400, details: dict = None):
        self.message = message
        self.status_code = status_code
        self.details = details
        super().__init__(message)

class AppValidationError(AppError):
    """Ошибка валидации данных."""
    def __init__(self, message: str = VALIDATION_ERROR, details: dict = None):
        super().__init__(message, status_code=HTTPStatus.BAD_REQUEST, details=details)

class AppNotFoundError(AppError):
    """Объект не найден."""
    def __init__(self, message: str = OBJECT_NOT_FOUND):
        super().__init__(message, status_code=HTTPStatus.NOT_FOUND)

class AppBusinessLogicError(AppError):
    """Нарушение правил бизнес-логики."""
    def __init__(self, message: str):
        super().__init__(message, status_code=HTTPStatus.UNPROCESSABLE_ENTITY) 
        
class AppDuplicateEntityError(AppError):
    """Дублирование объекта."""
#TODO можно еще и сущность передавать, чтоб в сообщении она высвечивалась вместо объекта 
    def __init__(self, value: str):
        super().__init__(OBJECT_ALREADY_EXISTS.format(value=value))
        self.status_code = HTTPStatus.CONFLICT  
        
class AppEmptyBodyError(AppError):
    """Пустое тело в запросе""" 
    def __init__(self):
        super().__init__(UPDATE_FIELD_REQUIRED)
        self.status_code = HTTPStatus.UNPROCESSABLE_CONTENT          