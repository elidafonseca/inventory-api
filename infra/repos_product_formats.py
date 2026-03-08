from azure.core.exceptions import ResourceNotFoundError
from infra.tables_client import table_product_formats

def upsert_product_format_link(product_id: str, format_id: str):
    t = table_product_formats()

    # verifica formato atual
    old = None
    try:
        old = t.get_entity(f"PF_{product_id}", "PRIMARY")
    except ResourceNotFoundError:
        pass

    old_format_id = old.get("FormatId") if old else None

    # Produto -> Formato (primary)
    t.upsert_entity(entity={
        "PartitionKey": f"PF_{product_id}",
        "RowKey": "PRIMARY",
        "ProductId": product_id,
        "FormatId": format_id,
    })

    # Formato -> Produto (lookup novo)
    t.upsert_entity(entity={
        "PartitionKey": f"FP_{format_id}",
        "RowKey": product_id,
        "ProductId": product_id,
        "FormatId": format_id,
    })

    # remove lookup antigo
    if old_format_id and old_format_id != format_id:
        try:
            t.delete_entity(
                partition_key=f"FP_{old_format_id}",
                row_key=product_id
            )
        except ResourceNotFoundError:
            pass

def try_get_primary_product_format(product_id: str) -> dict | None:
    try:
        return table_product_formats().get_entity(f"PF_{product_id}", "PRIMARY")
    except ResourceNotFoundError:
        return None

def get_primary_format_id(product_id: str) -> str | None:
    e = try_get_primary_product_format(product_id)
    return e.get("FormatId") if e else None

def list_products_by_format(format_id: str) -> list[dict]:
    t = table_product_formats()
    filter_q = f"PartitionKey eq 'FP_{format_id}'"
    return list(t.query_entities(filter_q))
