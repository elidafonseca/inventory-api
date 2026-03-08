import azure.functions as func
from api.http import json_response
from api.security import get_claims

from infra.repos_formats import list_formats, try_get_format
from infra.repos_product_formats import list_products_by_format
from infra.repos_products import try_get_product

from shared.utils import to_float


def register_stock_routes(app: func.FunctionApp):

    @app.route(route="stock", methods=["GET"])
    def stock_get(req: func.HttpRequest) -> func.HttpResponse:
        claims = get_claims(req)
        if not claims:
            return json_response(401, {"error": "unauthorized"})

        active = (req.params.get("active") or "").strip().lower()
        filter_q = "PartitionKey eq 'F'"

        if active in ["true", "1", "yes"]:
            filter_q += " and IsActive eq true"
        elif active in ["false", "0", "no"]:
            filter_q += " and IsActive eq false"

        formats = list_formats(filter_q)

        items = []
        for f in formats:
            items.append({
                "formatId": f.get("RowKey"),
                "nomeFormato": f.get("NomeFormato"),
                "m2PorCaixa": to_float(f.get("M2PorCaixa")),
                "caixasPorPalett": int(to_float(f.get("CaixasPorPalett"))),
                "m2PorPalett": to_float(f.get("M2PorPalett")),
            })

        items.sort(key=lambda x: (x.get("nomeFormato") or "").lower())
        return json_response(200, {"items": items})

    @app.route(route="formats/{id}/products", methods=["GET"])
    def format_products_get(req: func.HttpRequest) -> func.HttpResponse:
        claims = get_claims(req)
        if not claims:
            return json_response(401, {"error": "unauthorized"})

        format_id = req.route_params.get("id")
        f = try_get_format(format_id)
        if not f:
            return json_response(404, {"error": "format_not_found"})

        m2_caixa = to_float(f.get("M2PorCaixa"))
        m2_palett = to_float(f.get("M2PorPalett"))

        links = list_products_by_format(format_id)
        products = []

        for l in links:
            pid = l.get("ProductId") or l.get("RowKey")
            p = try_get_product(pid)
            if p:
                stock_boxes = int(to_float(p.get("StockBoxes")))
                stock_pallets = int(to_float(p.get("StockPallets")))

                m2_total = (stock_boxes * m2_caixa) + (stock_pallets * m2_palett)

                products.append({
                    "id": p.get("RowKey"),
                    "nameDisplay": p.get("NameDisplay"),
                    "photoUrl": p.get("PhotoUrl"),
                    "stockBoxes": stock_boxes,
                    "stockPallets": stock_pallets,
                    "m2Total": m2_total
                })

        products.sort(key=lambda x: (x.get("nameDisplay") or "").lower())

        return json_response(200, {
            "format": {
                "formatId": f.get("RowKey"),
                "nomeFormato": f.get("NomeFormato"),
                "m2PorCaixa": m2_caixa,
                "m2PorPalett": m2_palett,
                "caixasPorPalett": int(to_float(f.get("CaixasPorPalett"))),
            },
            "products": products
        })
