import json
import azure.functions as func

def read_json(req: func.HttpRequest) -> dict:
    raw = req.get_body() or b"{}"
    return json.loads(raw.decode("utf-8"))

def json_response(status: int, body: dict) -> func.HttpResponse:
    return func.HttpResponse(
        body=json.dumps(body, ensure_ascii=False),
        status_code=status,
        mimetype="application/json"
    )
