import csv
import io
from datetime import datetime

from infra.repos_movements import list_movements_for_report
from infra.repos_products import try_get_product

def generate_product_report_csv(product_id: str, kind: str):
    p = try_get_product(product_id)
    name = (p.get("NameDisplay") if p else product_id) or product_id

    movement_type = None
    if kind == "in":
        movement_type = "IN"
    elif kind == "out":
        movement_type = "OUT"
    elif kind == "all":
        movement_type = None

    rows = list_movements_for_report(product_id, movement_type)

    # CSV em memória (UTF-8)
    buff = io.StringIO()
    w = csv.writer(buff, delimiter=";")

    # Header
    w.writerow([
        "Data",
        "Tipo",
        "Operacao",
        "Unidade",
        "QtdUnit",
        "QtdCaixas",
        "QtdPallets",
        "Usuario",
    ])

    for r in rows:
        w.writerow([
            r.get("CreatedAt"),
            r.get("Type"),
            r.get("Operation") or "",
            r.get("Unit") or "",
            r.get("QuantityUnit") or "",
            r.get("QuantityBoxes") or "",
            r.get("QuantityPallets") or "",
            r.get("UserNameSnapshot") or "",
        ])

    csv_text = buff.getvalue()
    csv_bytes = csv_text.encode("utf-8")

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = "".join(c if c.isalnum() or c in (" ", "-", "_") else "_" for c in name).strip().replace(" ", "_")
    filename = f"relatorio_{safe_name}_{kind}_{ts}.csv"

    return csv_bytes, filename

# import time
# from io import BytesIO
# from openpyxl import Workbook
# from azure.storage.blob import BlobSasPermissions

# from shared.config import REPORT_CONTAINER
# from infra.repos_movements import list_movements_for_report
# from infra.blob_repo import upload_bytes, sas_blob_url

# def _build_movements_excel(rows: list[dict]) -> bytes:
#     wb = Workbook()
#     ws = wb.active
#     ws.title = "Data"

#     ws.append([
#         "DataHora",
#         "Usuario",
#         "Tipo",
#         "Formato",
#         "Unidade",
#         "QuantidadeUnidade",
#         "QuantidadeM2"
#     ])

#     for r in rows:
#         ws.append([
#             r.get("CreatedAt"),
#             r.get("UserNameSnapshot"),
#             r.get("Type"),
#             r.get("FormatNameSnapshot") or r.get("FormatId"),
#             r.get("UnitNameSnapshot") or r.get("Unit"),
#             float(r.get("QuantityUnit") or 0),
#             float(r.get("QuantityM2") or r.get("QuantityBase") or 0),
#         ])

#     out = BytesIO()
#     wb.save(out)
#     return out.getvalue()

# def generate_product_report(product_id: str, kind: str) -> dict:
#     movement_type = None
#     if kind == "in":
#         movement_type = "IN"
#     elif kind == "out":
#         movement_type = "OUT"
#     elif kind == "all":
#         movement_type = None
#     else:
#         raise ValueError("invalid_report_kind")

#     rows = list_movements_for_report(product_id, movement_type)
#     content = _build_movements_excel(rows)

#     blob_name = f"{product_id}/{kind}_{int(time.time())}.xlsx"
#     upload_bytes(REPORT_CONTAINER, blob_name, content, overwrite=True)

#     download_url = sas_blob_url(
#         REPORT_CONTAINER,
#         blob_name,
#         perms=BlobSasPermissions(read=True),
#         minutes=30
#     )
#     return {"downloadUrl": download_url}
