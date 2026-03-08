import azure.functions as func
from api.http import json_response
from api.security import get_claims
from infra.repos_movements import list_movements
from shared.utils import to_float


def register_history_routes(app: func.FunctionApp):
    @app.route(route="products/{id}/movements", methods=["GET"])
    def product_movements_get(req: func.HttpRequest) -> func.HttpResponse:
        claims = get_claims(req)
        if not claims:
            return json_response(401, {"error": "unauthorized"})

        product_id = req.route_params.get("id")
        take = int(req.params.get("take") or "50")
        after = (req.params.get("after") or "").strip() or None

        entities = list_movements(product_id, take, after)

        rows = []
        for e in entities:
            unit = e.get("Unit") or e.get("UnitId")  # compat
            qty_unit = to_float(e.get("QuantityUnit"))

            rows.append({
                "id": e["RowKey"],
                "type": e.get("Type"),  # IN / OUT
                "operation": e.get("Operation") or e.get("Type"),  # IN / OUT / OPEN_PALLET
                "unit": unit,
                "unitNameSnapshot": e.get("UnitNameSnapshot") or unit,

                # quantidades "do mundo real"
                "quantityUnit": qty_unit,
                "quantityBoxes": int(to_float(e.get("QuantityBoxes"))),
                "quantityPallets": int(to_float(e.get("QuantityPallets"))),

                # compat opcional (vai vir 0/None no modelo novo)
                "quantityM2": to_float(e.get("QuantityM2") or e.get("QuantityBase") or 0),

                "formatId": e.get("FormatId"),
                "formatNameSnapshot": e.get("FormatNameSnapshot"),
                "userId": e.get("UserId"),
                "userNameSnapshot": e.get("UserNameSnapshot"),
                "createdAt": e.get("CreatedAt")
            })

        rows.sort(key=lambda x: x["id"], reverse=True)
        next_after = rows[-1]["id"] if len(rows) == take else None

        return json_response(200, {"items": rows, "after": next_after})
