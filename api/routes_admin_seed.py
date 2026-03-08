import azure.functions as func

from api.http import read_json, json_response
from shared.config import SEED_SECRET
from shared.auth import hash_pin
from shared.utils import utc_now_iso, normalize_name
from infra.repos_users import any_admin_exists, create_user, user_exists_by_username
from infra.tables_client import table_users


def register_admin_seed_routes(app: func.FunctionApp):
    @app.route(route="__seed/admin", methods=["POST"])
    def admin_seed(req: func.HttpRequest) -> func.HttpResponse:
        provided = (req.headers.get("x-seed-secret") or "").strip()
        if not provided or provided != SEED_SECRET:
            return json_response(401, {"error": "invalid_seed_secret"})

        if any_admin_exists():
            return json_response(409, {"error": "admin_already_seeded"})

        body = read_json(req)
        username = normalize_name(body.get("username") or body.get("user") or body.get("name") or "")
        display_name = (body.get("name") or "Admin").strip()
        pin = (body.get("pin") or "").strip()

        if not username or not pin:
            return json_response(400, {"error": "username_and_pin_required"})

        if user_exists_by_username(username):
            return json_response(409, {"error": "username_already_exists"})

        create_user(
            {
                "PartitionKey": "U",
                "RowKey": username,              # <-- login key
                "Username": username,
                "Name": display_name,
                "PinHash": hash_pin(pin),
                "IsActive": True,
                "IsAdmin": True,
                "CreatedAt": utc_now_iso(),
            }
        )

        return json_response(201, {"username": username, "name": display_name})

# def register_admin_seed_routes(app: func.FunctionApp):
#     @app.route(route="__seed/reset-admin", methods=["POST"])
#     def reset_admin(req: func.HttpRequest) -> func.HttpResponse:
#         provided = (req.headers.get("x-seed-secret") or "").strip()
#         if not provided or provided != SEED_SECRET:
#             return json_response(401, {"error": "invalid_seed_secret"})

#         t = table_users()
#         admins = list(t.query_entities("PartitionKey eq 'U' and IsAdmin eq true"))
#         for a in admins:
#             t.delete_entity(a["PartitionKey"], a["RowKey"])

#         return json_response(200, {"ok": True, "deleted": len(admins)})