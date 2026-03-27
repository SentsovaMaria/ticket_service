from aiohttp import web

routes = web.RouteTableDef()

@routes.get('/api/v1/dashboard')
async def get_dashboard_stats_handler(request):
    async with request.app['db_session_factory']() as session:
        # Передаем и сессию БД, и клиент Redis
        service = request.app['ticket_service'](session)
        
        stats = await service.get_dashboard_stats()
    
        return web.json_response(stats)