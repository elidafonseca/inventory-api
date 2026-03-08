import azure.functions as func
from api.http import read_json, json_response
from api.security import get_claims
from shared.utils import utc_now_iso, new_id, normalize_name
from infra.repos_products import list_products, create_product, try_get_product
from infra.repos_formats import try_get_format
from infra.repos_product_formats import upsert_product_format_link, get_primary_format_id
from shared.utils import to_float

def register_products_routes(app: func.FunctionApp):
    @app.route(route="products", methods=["GET"])
    def products_get(req: func.HttpRequest) -> func.HttpResponse:
        claims = get_claims(req)
        if not claims:
            return json_response(401, {"error": "unauthorized"})

        search = (req.params.get("search") or "").strip()
        filter_q = "PartitionKey eq 'P'"

        needle_parts = [p for p in normalize_name(search).split() if p]

        rows = []
        for e in list_products(filter_q):
            if needle_parts:
                name_norm = (e.get("NameNormalized") or "")
                if not all(p in name_norm for p in needle_parts):
                    continue

            pid = e["RowKey"]
            fmt_id = get_primary_format_id(pid)
            rows.append({
                "id": pid,
                "nameDisplay": e.get("NameDisplay"),
                "photoUrl": e.get("PhotoUrl"),
                "formatId": fmt_id,
                "stockBoxes": int(e.get("StockBoxes") or 0),
                "stockPallets": int(e.get("StockPallets") or 0),
                "updatedAt": e.get("UpdatedAt")
            })

        rows.sort(key=lambda x: (x["nameDisplay"] or "").lower())
        return json_response(200, {"items": rows[:50]})


    @app.route(route="products", methods=["POST"])
    def products_post(req: func.HttpRequest) -> func.HttpResponse:
        claims = get_claims(req)
        if not claims:
            return json_response(401, {"error": "unauthorized"})

        body = read_json(req)
        name_display = (body.get("nameDisplay") or body.get("name") or "").strip()
        format_id = (body.get("formatId") or "").strip()

        if not name_display:
            return json_response(400, {"error": "nameDisplay_required"})
        if not format_id:
            return json_response(400, {"error": "formatId_required"})

        fmt = try_get_format(format_id)
        if not fmt:
            return json_response(400, {"error": "format_not_found"})
        if not bool(fmt.get("IsActive", True)):
            return json_response(400, {"error": "format_inactive"})

        product_id = new_id()
        create_product({
            "PartitionKey": "P",
            "RowKey": product_id,
            "NameDisplay": name_display,
            "NameNormalized": normalize_name(name_display),
            "PhotoUrl": body.get("photoUrl"),
            "IsActive": True,
            "StockBoxes": 0,
            "StockPallets": 0,
            "UpdatedAt": utc_now_iso(),
            "CreatedAt": utc_now_iso()
        })

        upsert_product_format_link(product_id, format_id)
        return json_response(201, {"id": product_id, "formatId": format_id})

    @app.route(route="products/{id}", methods=["GET"])
    def products_get_by_id(req: func.HttpRequest) -> func.HttpResponse:
        claims = get_claims(req)
        if not claims:
            return json_response(401, {"error": "unauthorized"})

        product_id = req.route_params.get("id")
        p = try_get_product(product_id)
        if not p:
            return json_response(404, {"error": "not_found"})

        fmt_id = get_primary_format_id(product_id)

        return json_response(200, {
            "id": p["RowKey"],
            "nameDisplay": p.get("NameDisplay"),
            "photoUrl": p.get("PhotoUrl"),
            "formatId": fmt_id,
            "stockBoxes": int(p.get("StockBoxes") or 0),
            "stockPallets": int(p.get("StockPallets") or 0),
            "updatedAt": p.get("UpdatedAt")
        })

    @app.route(route="products/{id}/formats", methods=["POST"])
    def products_link_format(req: func.HttpRequest) -> func.HttpResponse:
        claims = get_claims(req)
        if not claims:
            return json_response(401, {"error": "unauthorized"})

        product_id = req.route_params.get("id")
        p = try_get_product(product_id)
        if not p:
            return json_response(404, {"error": "product_nao_encontrado"})

        body = read_json(req)
        format_id = (body.get("formatId") or "").strip()
        if not format_id:
            return json_response(400, {"error": "formatId_required"})

        fmt = try_get_format(format_id)
        if not fmt:
            return json_response(400, {"error": "formato_não_encontrado"})
        if not bool(fmt.get("IsActive", True)):
            return json_response(400, {"error": "format_inativo"})

        if to_float(p.get("StockM2")) > 0:
            return json_response(409, {"error": "produto_tem_estoque"})
        upsert_product_format_link(product_id, format_id)
        return json_response(200, {"ok": True, "productId": product_id, "formatId": format_id})
