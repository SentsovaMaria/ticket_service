from typing import Any, TypeVar, Generic, Type, List, Optional
from sqlalchemy import func, select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession

T = TypeVar("T")

class BaseRepository(Generic[T]):
    #def  - синхронное выполнение
    #init - это конструктор
    #Ты всегда пишешь его первым аргументом в методах класса, 
    # но никогда не передаешь его вручную при вызове.
    def __init__(self, model: Type[T], session: AsyncSession):
        self.model = model
        self.session = session
# ----------------------------------------------------------------
# async def определяет корутину (coroutine). 
# Это функция, которая умеет «становиться на паузу».
# это сокращение от keyword arguments (именованные аргументы)
# две звездочки (**) — это оператор распаковки.
    async def create(self, **kwargs) -> T:
# Когда ты вызываешь метод вот так:
# await repo.create(name="Alice", age=25, email="test@test.com")
# Внутри функции переменная kwargs превращается в обычный словарь Python:
# {'name': 'Alice', 'age': 25, 'email': 'test@test.com'}
#         она берет этот словарь и «рассыпает» его по конструктору модели. Это эквивалентно прямой записи:
# instance = User(name="Alice", age=25, email="test@test.com")
        instance = self.model(**kwargs)
        # «Присмотри за этим парнем». Сессия добавляет объект в свой внутренний список. 
        # Это еще не поход в базу, это просто пометка, что при следующем «созвоне» с 
        # БД этот объект нужно сохранить. 
        # Состояние объекта меняется на Pending (ожидающий).
        self.session.add(instance)
        # Вот в этом месте я буду ждать ответа (от базы данных, от Redis, от интернета). 
        # Пока я жду, дорогой процессор, займись другими задачами».
        # SQLAlchemy генерирует SQL-запрос INSERT INTO ... Отправляет его в базу данных.

#     Ждет (await), пока база данных запишет данные и подтвердит успех.
#     Если все ок, транзакция закрывается.
        await self.session.commit()
    #  После commit сессия часто «инвалидирует» (сбрасывает) локальные данные объекта,
    # потому что база могла применить свои правила (например, сгенерировать ID, поставить дату создания по умолчанию или запустить триггеры).
#     Этот вызов делает быстрый SELECT, чтобы подтянуть из базы те данные, которые создала сама БД (тот самый ID).
#     Без этого шага, если ты попробуешь сразу обратиться к instance.id, SQLAlchemy может выкинуть ошибку или пойти в базу заново в неподходящий момент.
        await self.session.refresh(instance)
        # в другой ии другой совет
    #     await self.session.flush()  # отправляет INSERT, получает ID
    # await self.session.commit()  # фиксирует транзакцию
    # return instance  # refresh не нужен, flush уже обновил объект
        return instance
# ----------------------------------------------------------------
    async def get_by_id(self, id: int) -> Optional[T]:
        # Если объект с таким ID уже загружен в память текущей сессии (identity map), SQLAlchemy может вернуть его сразу, не делая лишний запрос в БД.
        return await self.session.get(self.model, id)
# ----------------------------------------------------------------
    async def get_list(self, offset: int = 0, limit: int = 20) -> List[T]:
        # Пагинация: offset (пропустить), limit (взять)
        # При пагинации без order_by одни и те же данные могут попадать на разные страницы, или наоборот — дублироваться.
        #TODO может быть ключ другой. и тогда ошибка. можно динамически ключ определять
        query = select(self.model).offset(offset).limit(limit).order_by(self.model.id)
        result = await self.session.execute(query)
        # .scalars(): SQLAlchemy по умолчанию возвращает строки (Rows), которые ведут себя как кортежи. Метод .scalars() «распаковывает» эти кортежи, чтобы вы получили чистые объекты моделей (например, экземпляры User), а не (User, ).
# .all(): Выполняет извлечение всех найденных строк в список Python.
        return result.scalars().all()
    
#----------------------------------------------------------------
    async def get_filter_list(self, offset: int = 0, limit: int = 20, **filters) -> List[T]:
        """Метод для получения списка записей согласно фильтрации  и пагинации. """
        query = self._build_filter_query(**filters)
        
        # Применяем пагинацию и сортировку
        query = query.order_by(self.model.id).offset(offset).limit(limit)
        
        result = await self.session.execute(query)
        return list(result.scalars().all()) 
    
    def _build_filter_query(self, **filters) -> Any:
        """
        Внутренний метод для сборки query с фильтрами.        
        """
        query = select(self.model)
        
        for key, value in filters.items():
            if value is not None and hasattr(self.model, key):
                query = query.where(getattr(self.model, key) == value)
        
        return query
    
    async def count_by_filter(self, **filters) -> int:
        """Метод для получения общего количества записей,
        удовлетворяющих фильтрам."""
        base_query = self._build_filter_query(**filters)
        # Оборачиваем в subquery для точности подсчета
        count_query = select(func.count()).select_from(base_query.subquery())
        
        result = await self.session.execute(count_query)
        return result.scalar() or 0 
# ----------------------------------------------------------------
    async def update(self, id: int, **kwargs) -> Optional[T]:
        # Способ "Сначала получи — потом обнови" (рекомендуемый для асинхронности)
        instance = await self.get_by_id(id)
        if instance:
            for key, value in kwargs.items():
                setattr(instance, key, value) # Массово обновляем поля
            await self.session.commit()
            await self.session.refresh(instance)
        return instance

