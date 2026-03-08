from azure.core.exceptions import ResourceNotFoundError
from azure.data.tables import UpdateMode
from infra.tables_client import table_products

def get_product(product_id: str) -> dict:
    return table_products().get_entity("P", product_id)

def try_get_product(product_id: str) -> dict | None:
    try:
        return get_product(product_id)
    except ResourceNotFoundError:
        return None

def create_product(entity: dict):
    table_products().create_entity(entity)

def update_product(entity: dict):
    table_products().update_entity(entity=entity, mode=UpdateMode.REPLACE)

def list_products(filter_q: str) -> list[dict]:
    return list(table_products().query_entities(filter_q))
