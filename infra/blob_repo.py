from datetime import datetime, timedelta, timezone
from azure.storage.blob import BlobServiceClient, generate_blob_sas, BlobSasPermissions
from shared.config import BLOB_CONN, PHOTO_CONTAINER, REPORT_CONTAINER

_blob = BlobServiceClient.from_connection_string(BLOB_CONN)

def ensure_containers_exist():
    for c in [PHOTO_CONTAINER, REPORT_CONTAINER]:
        try:
            _blob.get_container_client(c).create_container()
        except Exception:
            pass

def blob_client(container: str, blob_name: str):
    return _blob.get_blob_client(container=container, blob=blob_name)

def blob_url(container: str, blob_name: str) -> str:
    return blob_client(container, blob_name).url

def upload_bytes(container: str, blob_name: str, content: bytes, overwrite: bool = True):
    bc = blob_client(container, blob_name)
    bc.upload_blob(content, overwrite=overwrite)

def sas_blob_url(container: str, blob_name: str, perms: BlobSasPermissions, minutes: int) -> str:
    bc = blob_client(container, blob_name)
    start = datetime.now(timezone.utc) - timedelta(minutes=1)
    expiry = datetime.now(timezone.utc) + timedelta(minutes=minutes)

    sas = generate_blob_sas(
        account_name=bc.account_name,
        container_name=container,
        blob_name=blob_name,
        account_key=_blob.credential.account_key,  # from conn string
        permission=perms,
        start=start,
        expiry=expiry
    )
    return f"{bc.url}?{sas}"
