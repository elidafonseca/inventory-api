from shared.auth import verify_pin, create_token
from shared.utils import normalize_name
from infra.repos_users import try_get_user_by_username

class AuthError(Exception):
    pass

class UserInactiveError(Exception):
    pass

def login(username: str, pin: str) -> dict:
    u = try_get_user_by_username(normalize_name(username))
    if not u:
        raise AuthError()

    if not u.get("IsActive", False):
        raise UserInactiveError()

    if not verify_pin(pin, u.get("PinHash", "")):
        raise AuthError()

    token = create_token(
        user_id=u["RowKey"],
        user_name=u.get("Name", ""),
        is_admin=bool(u.get("IsAdmin", False)),
    )

    return {"token": token, "userName": u.get("Name", "")}
