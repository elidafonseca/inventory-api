import azure.functions as func
from api.http import read_json, json_response
from api.security import get_claims
from services.stock_service import (
    apply_movement,
    ProductNotFoundError,
    ProductHasNoFormatError,
    FormatNotFoundError,
    FormatInactiveError,
    UnsupportedUnitError,
    InsufficientStockError
)

def register_movements_routes(app: func.FunctionApp):
    @app.route(route="movements/in", methods=["POST"])
    def movements_in(req: func.HttpRequest) -> func.HttpResponse:
        return _handle(req, "IN")

    @app.route(route="movements/out", methods=["POST"])
    def movements_out(req: func.HttpRequest) -> func.HttpResponse:
        return _handle(req, "OUT")
def _handle(req: func.HttpRequest, movement_type: str) -> func.HttpResponse:
    claims = get_claims(req)
    if not claims:
        return json_response(401, {"error": "unauthorized"})

    body = read_json(req)
    product_id = (body.get("productId") or "").strip()
    items = body.get("items") or []
    open_pallets = int(body.get("openPallets") or 0)

    if not product_id or not isinstance(items, list) or not items:
        return json_response(400, {"error": "productId_and_items_required"})

    if open_pallets < 0:
        return json_response(400, {"error": "openPallets_must_be_gte_0"})

    try:
        result = apply_movement(
            product_id=product_id,
            movement_type=movement_type,
            items=items,
            open_pallets=open_pallets,
            user_id=claims.get("sub"),
            user_name=claims.get("name")
        )
        return json_response(200, {"ok": True, **result})
    except ProductNotFoundError:
        return json_response(404, {"error": "product_not_found"})
    except ProductHasNoFormatError:
        return json_response(400, {"error": "product_has_no_format"})
    except FormatNotFoundError as ex:
        return json_response(400, {"error": f"format_not_found:{ex.format_id}"})
    except FormatInactiveError as ex:
        return json_response(400, {"error": f"format_inactive:{ex.format_id}"})
    except UnsupportedUnitError as ex:
        return json_response(400, {"error": f"unsupported_unit:{ex.unit}"})
    except InsufficientStockError:
        return json_response(409, {"error": "insufficient_stock"})
    except ValueError as ex:
        return json_response(400, {"error": str(ex)})
