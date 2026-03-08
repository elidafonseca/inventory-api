import azure.functions as func
from shared.auth import get_bearer_token, decode_token

def get_claims(req: func.HttpRequest) -> dict | None:
    token = get_bearer_token(req.headers.get("Authorization"))
    if not token:
        return None
    try:
        return decode_token(token)
    except Exception:
        return None

def is_admin(claims: dict | None) -> bool:
    return bool(claims and claims.get("admin") is True)
