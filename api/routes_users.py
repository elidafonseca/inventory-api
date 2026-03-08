import azure.functions as func
from api.http import read_json, json_response
from api.security import get_claims, is_admin
from shared.auth import hash_pin
from shared.utils import utc_now_iso, new_id
from infra.repos_users import list_users, create_user, get_user, update_user
from azure.core.exceptions import ResourceNotFoundError

def register_users_routes(app: func.FunctionApp):
    @app.route(route="users", methods=["GET"])
    def users_get(req: func.HttpRequest) -> func.HttpResponse:
        claims = get_claims(req)
        if not claims:
            return json_response(401, {"error": "unauthorized"})
        if not is_admin(claims):
            return json_response(403, {"error": "forbidden"})

        rows = []
        for e in list_users():
            rows.append({
                "id": e["RowKey"],
                "name": e.get("Name"),
                "isActive": bool(e.get("IsActive", True)),
                "isAdmin": bool(e.get("IsAdmin", False)),
                "createdAt": e.get("CreatedAt")
            })
        return json_response(200, {"items": rows})

    @app.route(route="users", methods=["POST"])
    def users_post(req: func.HttpRequest) -> func.HttpResponse:
        claims = get_claims(req)
        if not claims:
            return json_response(401, {"error": "unauthorized"})
        if not is_admin(claims):
            return json_response(403, {"error": "forbidden"})

        body = read_json(req)
        name = (body.get("name") or "").strip()
        pin = (body.get("pin") or "").strip()
        admin_flag = bool(body.get("isAdmin", False))

        if not name or not pin:
            return json_response(400, {"error": "name_and_pin_required"})

        user_id = new_id()
        create_user({
            "PartitionKey": "U",
            "RowKey": user_id,
            "Name": name,
            "PinHash": hash_pin(pin),
            "IsActive": True,
            "IsAdmin": admin_flag,
            "CreatedAt": utc_now_iso()
        })
        return json_response(201, {"id": user_id})

    @app.route(route="users/{id}", methods=["PATCH"])
    def users_patch(req: func.HttpRequest) -> func.HttpResponse:
        claims = get_claims(req)
        if not claims:
            return json_response(401, {"error": "unauthorized"})
        if not is_admin(claims):
            return json_response(403, {"error": "forbidden"})

        user_id = req.route_params.get("id")
        body = read_json(req)

        try:
            user = get_user(user_id)
        except ResourceNotFoundError:
            return json_response(404, {"error": "not_found"})

        if "isActive" in body:
            user["IsActive"] = bool(body["isActive"])

        if body.get("resetPin") is True:
            new_pin = (body.get("newPin") or "").strip()
            if not new_pin:
                return json_response(400, {"error": "newPin_required"})
            user["PinHash"] = hash_pin(new_pin)

        update_user(user)
        return json_response(200, {"ok": True})
