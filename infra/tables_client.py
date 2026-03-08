from azure.data.tables import TableServiceClient
from shared.config import (
    TABLE_CONN,
    TABLE_USERS, TABLE_PRODUCTS, TABLE_PRODUCT_UNITS, TABLE_MOVEMENTS,
    TABLE_FORMATS, TABLE_PRODUCT_FORMATS
)

_service = TableServiceClient.from_connection_string(TABLE_CONN)

def table_users():
    return _service.get_table_client(TABLE_USERS)

def table_products():
    return _service.get_table_client(TABLE_PRODUCTS)

def table_product_units():
    return _service.get_table_client(TABLE_PRODUCT_UNITS)

def table_movements():
    return _service.get_table_client(TABLE_MOVEMENTS)

def table_formats():
    return _service.get_table_client(TABLE_FORMATS)

def table_product_formats():
    return _service.get_table_client(TABLE_PRODUCT_FORMATS)

def ensure_tables_exist():
    for name in [
        TABLE_USERS,
        TABLE_PRODUCTS,
        TABLE_PRODUCT_UNITS,
        TABLE_MOVEMENTS,
        TABLE_FORMATS,
        TABLE_PRODUCT_FORMATS
    ]:
        try:
            _service.create_table_if_not_exists(name)
        except Exception:
            pass
