from aiohttp import web
from app.handlers.dashboard_handler import get_dashboard_stats_handler
from app.handlers.operators_handler import routes as operator_routes
from app.handlers.clients_handler import routes as client_routes
from app.handlers.tickets_handler import routes as ticket_routes
from app.handlers.messages_handler import routes as message_routes
from app.handlers.dashboard_handler import routes as dashboard_routes
# TODO там есть еще как в джаве FastAPI (Controller)

def setup_routes(app):   
    app.add_routes(operator_routes)    
    app.add_routes(client_routes)    
    app.add_routes(ticket_routes)    
    app.add_routes(message_routes)     
    app.add_routes(dashboard_routes) 