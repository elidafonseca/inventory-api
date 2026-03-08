from infra.tables_client import table_movements
from shared.utils import new_id

def create_movement(entity: dict):
    # garante PK/RK
    if not entity.get("PartitionKey"):
        raise ValueError("PartitionKey_required")

    if not entity.get("RowKey"):
        entity["RowKey"] = new_id()

    table_movements().create_entity(entity)

def list_movements(product_id: str, take: int, after: str | None) -> list[dict]:
    t = table_movements()
    filter_q = f"PartitionKey eq '{product_id}'"
    if after:
        after_esc = after.replace("'", "''")
        filter_q += f" and RowKey lt '{after_esc}'"

    pages = list(t.query_entities(filter_q, results_per_page=take).by_page())
    return list(pages[0]) if pages else []

def list_movements_for_report(product_id: str, movement_type: str | None) -> list[dict]:
    t = table_movements()
    filter_q = f"PartitionKey eq '{product_id}'"
    if movement_type:
        filter_q += f" and Type eq '{movement_type}'"
    rows = list(t.query_entities(filter_q))
    rows.sort(key=lambda x: x["RowKey"])
    return rows
