from azure.storage.blob import BlobSasPermissions
from shared.config import PHOTO_CONTAINER
from infra.blob_repo import sas_blob_url, blob_url
from infra.repos_products import get_product, update_product
from shared.utils import utc_now_iso

class ProductNotFoundError(Exception):
    pass

def init_upload(product_id: str) -> dict:
    try:
        get_product(product_id)
    except Exception:
        raise ProductNotFoundError()

    blob_name = f"{product_id}.jpg"
    upload_url = sas_blob_url(
        PHOTO_CONTAINER,
        blob_name,
        perms=BlobSasPermissions(read=True, write=True, create=True, add=True),
        minutes=10
    )
    return {"uploadUrl": upload_url, "blobName": blob_name}

def confirm_upload(product_id: str, blob_name: str | None) -> dict:
    try:
        product = get_product(product_id)
    except Exception:
        raise ProductNotFoundError()

    final_blob = (blob_name or "").strip() or f"{product_id}.jpg"
    url = blob_url(PHOTO_CONTAINER, final_blob)

    product["PhotoUrl"] = url
    product["UpdatedAt"] = utc_now_iso()
    update_product(product)

    return {"photoUrl": url}
