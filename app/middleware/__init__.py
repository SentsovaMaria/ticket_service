from .error_handling import error_handling_middleware

all_middlewares = [
    error_handling_middleware,
]