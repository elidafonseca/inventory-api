import os

def env(name: str, default: str | None = None) -> str:
    v = os.getenv(name, default)
    if v is None or v == "":
        raise ValueError(f"Missing env var: {name}")
    return v

TABLE_CONN = env("TABLE_CONN")
BLOB_CONN = env("BLOB_CONN")

TABLE_USERS = env("TABLE_USERS", "Users")
TABLE_PRODUCTS = env("TABLE_PRODUCTS", "Products")
TABLE_PRODUCT_UNITS = env("TABLE_PRODUCT_UNITS", "ProductUnits")
TABLE_MOVEMENTS = env("TABLE_MOVEMENTS", "Movements")

TABLE_FORMATS = env("TABLE_FORMATS", "Formats")
TABLE_PRODUCT_FORMATS = env("TABLE_PRODUCT_FORMATS", "ProductFormats")

PHOTO_CONTAINER = env("PHOTO_CONTAINER", "product-photos")
REPORT_CONTAINER = env("REPORT_CONTAINER", "reports")

AUTH_SECRET = env("AUTH_SECRET")
JWT_ISSUER = env("JWT_ISSUER", "inventory-api")
JWT_AUDIENCE = env("JWT_AUDIENCE", "inventory-app")
JWT_EXP_MINUTES = int(env("JWT_EXP_MINUTES", "720"))
SEED_SECRET = env("SEED_SECRET")
