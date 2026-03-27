from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
import os
from app.config import settings

DATABASE_URL = settings.DATABASE_URL

engine = create_async_engine(DATABASE_URL, echo=True)

# expire_on_commit=False: Если поставить True, то после сохранения данных 
# SQLAlchemy «забудет» их содержимое, 
# и если ты захочешь их прочитать снова, она опять полезет в базу. 
# Мы ставим False, чтобы данные оставались доступны в памяти Python.
async_session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

# async with: Конструкция «контейнер». Она гарантирует, что как только ты закончишь работу,
# сессия автоматически закроется, даже если в коде произошла ошибка. 
# Что-то типа автоклоузинг в джаве
# yield: Это не return. Функция выдает сессию «попользоваться», 
# а когда ты закончишь, она вернется в эту же точку и закроет async with.
async def get_db_session():
    async with async_session() as session:
        yield session