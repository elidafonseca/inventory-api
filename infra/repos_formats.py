from azure.core.exceptions import ResourceNotFoundError
from azure.data.tables import UpdateMode
from infra.tables_client import table_formats

PARTITION = "F"

def get_format(format_id: str) -> dict:
    return table_formats().get_entity(PARTITION, format_id)

def try_get_format(format_id: str) -> dict | None:
    try:
        return get_format(format_id)
    except ResourceNotFoundError:
        return None

def create_format(entity: dict):
    table_formats().create_entity(entity)

def update_format(entity: dict):
    table_formats().update_entity(entity=entity, mode=UpdateMode.REPLACE)

def list_formats(filter_q: str) -> list[dict]:
    return list(table_formats().query_entities(filter_q))
