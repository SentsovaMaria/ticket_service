import redis.asyncio as redis

async def setup_redis(app):
    # Создаем пул соединений
    pool = redis.ConnectionPool.from_url("redis://localhost", decode_responses=True)
    client = redis.Redis(connection_pool=pool)
    
    app['redis'] = client
    
    yield  # Здесь приложение работает
    
    # Закрываем при остановке
    await client.close()