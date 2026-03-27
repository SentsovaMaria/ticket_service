import asyncio
import logging
from app.config import Settings, settings

logger = logging.getLogger(__name__)

async def run(app):
    # TODO вообще есть также стандартные библиотеки для шедулеров
    # со сложными расписаниями.
    """
    Фоновый воркер для автоматического закрытия старых тикетов.
    """
    logger.info("Воркер очистки тикетов запущен")
    try:
        while True:
            service_factory = app.get('ticket_service')
            session_factory = app.get('db_session_factory')

            if service_factory and session_factory:
                try:
                
                    async with session_factory() as session:
                    
                        ticket_service = service_factory(session)
                                
                        await ticket_service.cleanup(hours=settings.TICKET_CLOSE_AFTER_HOURS)
                        
                except Exception as e:
                    logger.error(f"Ошибка во время итерации воркера: {e}", exc_info=True)
            else:
                logger.warning("Зависимости (DB/Service) не найдены в app.")

            await asyncio.sleep(Settings.TICKET_CLEANUP_INTERVAL_SECONDS) 
    except asyncio.CancelledError:
        logger.info("Воркер очистки тикетов остановлен")