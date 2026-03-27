from enum import Enum

# Статус операторов
# TODO жесть с конвертацией.маленькие буквы в бд не залетают.
# большие в джейсоне передать неудобно
# при фильтрации каждое поле любой схемы переводить в большие буквы странно
# пока сделала миксин, который при валидации всех полей модели будет проверять, 
# является ли поле enum и если да, то переводить его в верхний регистр. Что тоже некрасиво(((
class OperatorStatus(str, Enum):
    ONLINE = "ONLINE"
    OFFLINE = "OFFLINE"
    BUSY = "BUSY"

# Статус тикетов
# Использование (str, Enum) позволяет сравнивать статус напрямую со строкой и легко сериализовать его в JSON.
class TicketStatus(str, Enum):
    NEW = "NEW"
    IN_PROGRESS = "IN_PROGRESS"
    WAITING = "WAITING"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"
    
class TicketPriority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class MessageSenderType(str, Enum):
    CLIENT = "CLIENT"
    OPERATOR = "OPERATOR"