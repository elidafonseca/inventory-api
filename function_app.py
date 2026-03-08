import azure.functions as func

from api.routes_auth import register_auth_routes
from api.routes_users import register_users_routes
from api.routes_products import register_products_routes
from api.routes_formats import register_formats_routes
from api.routes_stock import register_stock_routes
from api.routes_movements import register_movements_routes
from api.routes_history import register_history_routes
from api.routes_photos import register_photos_routes
from api.routes_reports import register_reports_routes
from api.routes_admin_seed import register_admin_seed_routes

from infra.tables_client import ensure_tables_exist
from infra.blob_repo import ensure_containers_exist
from api.routes_simulation import register_simulation_routes

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)

ensure_tables_exist()
ensure_containers_exist()

@app.route(route="health", methods=["GET"])
def health(req: func.HttpRequest) -> func.HttpResponse:
    return func.HttpResponse('{"ok":true}', status_code=200, mimetype="application/json")

register_auth_routes(app)
register_users_routes(app)

# PRODUTOS + FORMATOS + ESTOQUE POR FORMATO
register_products_routes(app)
register_formats_routes(app)
register_stock_routes(app)

register_movements_routes(app)
register_history_routes(app)
register_photos_routes(app)
register_reports_routes(app)
register_admin_seed_routes(app)
register_simulation_routes(app) 