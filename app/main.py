import asyncio #Библиотека для асинхронности (нужна для фоновых задач)
from aiohttp import web # фреймворк aiohttp
import logging
import redis.asyncio as redis #Асинхронный драйвер для Redis

from app.handlers import setup_routes # Функция, где лежат все наши URL
from app.db.db import async_session as session_factory # Фабрика для создания сессий PostgreSQL
from app.services.setup import setup_services # Функция, которая создает и связывает сервисы
from app.workers.ticket_closer import run # Наш фоновый воркер
from app.config import settings # Наш конфиг, который читает .env
from app.middleware import all_middlewares  

# Настройка логирования 
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
#name - это имя текущего модуля
logger = logging.getLogger(__name__)
# -------------------------------------------------------------------
# Эти функции управляют «жизнью» воркера, который закрывает старые тикеты.
async def start_background_tasks(app: web.Application):
    # Создаем задачу и кладем ее в dict приложения, чтобы Python не удалил ее как мусор
    
    # Мы сохраняем ссылку в app['...'], чтобы Python не удалил задачу из памяти.
    logger.info("Запуск фоновой задачи: закрытие старых тикетов...")
    app['close_tickets_task'] = asyncio.create_task(run(app))

async def cleanup_background_tasks(app: web.Application):
    #  просим задачу остановиться при выключении сервера
    logger.info("Остановка фоновых задач...")
    app['close_tickets_task'].cancel()
    await app['close_tickets_task']
    logger.info("Фоновые задачи успешно остановлены.")

# -----------------------------------------------------------------

# Эти функции для Redis
async def setup_redis(app: web.Application):
    logger.info(f"Подключение к Redis по адресу: {settings.REDIS_URL}")
    # Используем URL из конфига (.env)
    # Создаем пул соединений с Redis, используя URL из настроек
    pool = redis.ConnectionPool.from_url(settings.REDIS_URL, decode_responses=True, max_connections=10)
    client = redis.Redis(connection_pool=pool)
    # Сохраняем объект клиента в app, чтобы хендлеры могли его достать
    app['redis'] = client
    
    yield # В этой точке приложение ПАУЗИТСЯ и начинает работать (принимать запросы)
    # Всё, что после yield, сработает только ПРИ ВЫКЛЮЧЕНИИ сервера
    logger.info("Закрытие соединения с Redis...")
    await client.close()
    await pool.disconnect()
    logger.info("Соединение с Redis закрыто.")
    
#--------------------------------------------------------------------


# Главная функция сборки
async def make_app()-> web.Application:
    # Создаем объект приложения aiohttp
    app = web.Application(middlewares=all_middlewares)
    
    # Кладем фабрику сессий БД в словарь приложения. 
    # Теперь любой хендлер сможет сделать: request.app['db_session_factory']
    app['db_session_factory'] = session_factory
    
    import redis.asyncio as aioredis # убедись, что используешь асинхронный драйвер!
    
    app['redis'] = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    # Redis (автоматически открывается и закрывается)
    # app.cleanup_ctx.append(setup_redis) # cleanup_ctx удобнее для ресурсов
    
    # Регистрация сигналов (Startup / Cleanup)
    app.on_startup.append(start_background_tasks)
    app.on_cleanup.append(cleanup_background_tasks)
    
    # Настройка сервисов
    logger.info("Настройка сервисов")
    await setup_services(app)
    # Подключаем роуты (URL -> Handler)
    
    logger.info("Настройка роутов...")
    setup_routes(app)
    
    logger.info("Приложение полностью настроено и готово к работе.")
    # Возвращаем полностью готовое и настроенное приложение
    return app

if __name__ == '__main__':
    # aiohttp сам вызовет make_app() и запустит цикл событий
    web.run_app(make_app(), port=8080)