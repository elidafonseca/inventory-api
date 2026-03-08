import azure.functions as func
from api.http import read_json, json_response
from api.security import get_claims
from services.photo_service import init_upload, confirm_upload, ProductNotFoundError

def register_photos_routes(app: func.FunctionApp):
    @app.route(route="products/{id}/photo/init-upload", methods=["POST"])
    def photo_init(req: func.HttpRequest) -> func.HttpResponse:
        claims = get_claims(req)
        if not claims:
            return json_response(401, {"error": "unauthorized"})

        product_id = req.route_params.get("id")
        try:
            return json_response(200, init_upload(product_id))
        except ProductNotFoundError:
            return json_response(404, {"error": "product_not_found"})

    @app.route(route="products/{id}/photo/confirm", methods=["POST"])
    def photo_confirm(req: func.HttpRequest) -> func.HttpResponse:
        claims = get_claims(req)
        if not claims:
            return json_response(401, {"error": "unauthorized"})

        product_id = req.route_params.get("id")
        body = read_json(req)
        blob_name = (body.get("blobName") or "").strip() or None

        try:
            return json_response(200, confirm_upload(product_id, blob_name))
        except ProductNotFoundError:
            return json_response(404, {"error": "product_not_found"})
