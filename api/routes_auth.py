import azure.functions as func
from api.http import read_json, json_response
from services.auth_service import login, AuthError, UserInactiveError


def register_auth_routes(app: func.FunctionApp):
    @app.route(route="auth/login", methods=["POST"])
    def auth_login(req: func.HttpRequest) -> func.HttpResponse:
        body = read_json(req)
        username = (body.get("username") or "").strip()
        pin = (body.get("pin") or "").strip()

        if not username or not pin:
            return json_response(400, {"error": "username_and_pin_required"})

        try:
            return json_response(200, login(username, pin))
        except UserInactiveError:
            return json_response(403, {"error": "user_inactive"})
        except AuthError:
            return json_response(401, {"error": "invalid_credentials"})
