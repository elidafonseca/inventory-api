import azure.functions as func
from api.http import json_response
from api.security import get_claims
from services.report_service import generate_product_report_csv  # novo

def register_reports_routes(app: func.FunctionApp):
    @app.route(route="reports/products/{id}/in", methods=["GET"])
    def rep_in(req: func.HttpRequest) -> func.HttpResponse:
        return _handle_csv(req, "in")

    @app.route(route="reports/products/{id}/out", methods=["GET"])
    def rep_out(req: func.HttpRequest) -> func.HttpResponse:
        return _handle_csv(req, "out")

    @app.route(route="reports/products/{id}/all", methods=["GET"])
    def rep_all(req: func.HttpRequest) -> func.HttpResponse:
        return _handle_csv(req, "all")

def _handle_csv(req: func.HttpRequest, kind: str) -> func.HttpResponse:
    claims = get_claims(req)
    if not claims:
        return json_response(401, {"error": "unauthorized"})

    product_id = req.route_params.get("id")

    csv_bytes, filename = generate_product_report_csv(product_id, kind)

    return func.HttpResponse(
        body=csv_bytes,
        status_code=200,
        mimetype="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )
# import azure.functions as func
# from api.http import json_response
# from api.security import get_claims
# from services.report_service import generate_product_report

# def register_reports_routes(app: func.FunctionApp):
#     @app.route(route="reports/products/{id}/in", methods=["GET"])
#     def rep_in(req: func.HttpRequest) -> func.HttpResponse:
#         return _handle(req, "in")

#     @app.route(route="reports/products/{id}/out", methods=["GET"])
#     def rep_out(req: func.HttpRequest) -> func.HttpResponse:
#         return _handle(req, "out")

#     @app.route(route="reports/products/{id}/all", methods=["GET"])
#     def rep_all(req: func.HttpRequest) -> func.HttpResponse:
#         return _handle(req, "all")

# def _handle(req: func.HttpRequest, kind: str) -> func.HttpResponse:
#     claims = get_claims(req)
#     if not claims:
#         return json_response(401, {"error": "unauthorized"})

#     product_id = req.route_params.get("id")
#     result = generate_product_report(product_id, kind)
#     return json_response(200, result)
