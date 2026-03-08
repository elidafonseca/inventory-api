from azure.core.exceptions import ResourceNotFoundError
from azure.data.tables import UpdateMode

from infra.tables_client import table_users


def get_user_by_username(username: str) -> dict:
    """
    Busca usuário por username (RowKey).
    Regra do projeto: Users.PartitionKey = 'U' e RowKey = username normalizado.
    """
    return table_users().get_entity("U", username)


def try_get_user_by_username(username: str) -> dict | None:
    try:
        return get_user_by_username(username)
    except ResourceNotFoundError:
        return None


def user_exists_by_username(username: str) -> bool:
    return try_get_user_by_username(username) is not None


# Compat: se algum trecho ainda chamar get_user/try_get_user por "id",
# você pode manter estes wrappers apontando para username.
# (Opcional, mas ajuda a não quebrar tudo de uma vez.)
def get_user(user_id: str) -> dict:
    return get_user_by_username(user_id)


def try_get_user(user_id: str) -> dict | None:
    return try_get_user_by_username(user_id)


def list_users() -> list[dict]:
    t = table_users()
    return list(t.query_entities("PartitionKey eq 'U'"))


def create_user(entity: dict):
    table_users().create_entity(entity)


def update_user(entity: dict):
    table_users().update_entity(entity=entity, mode=UpdateMode.REPLACE)


def any_admin_exists() -> bool:
    t = table_users()
    it = t.query_entities(
        "PartitionKey eq 'U' and IsAdmin eq true",
        results_per_page=1
    ).by_page()

    first_page = next(iter(it), [])
    for _ in first_page:
        return True
    return False
