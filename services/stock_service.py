import time
from azure.core import MatchConditions
from azure.core.exceptions import HttpResponseError
from azure.data.tables import UpdateMode

from shared.utils import to_float, utc_now_iso

from infra.tables_client import table_products
from infra.repos_products import try_get_product
from infra.repos_formats import try_get_format
from infra.repos_product_formats import get_primary_format_id
from infra.repos_movements import create_movement
from shared.utils import to_float, utc_now_iso, new_id


class ProductNotFoundError(Exception):
    pass

class ProductHasNoFormatError(Exception):
    pass

class FormatNotFoundError(Exception):
    def __init__(self, format_id: str): self.format_id = format_id

class FormatInactiveError(Exception):
    def __init__(self, format_id: str): self.format_id = format_id

class UnsupportedUnitError(Exception):
    def __init__(self, unit: str): self.unit = unit

class InsufficientStockError(Exception):
    pass


_ALLOWED_UNITS = {"CAIXA", "PALETT"}


def _parse_item(item: dict) -> tuple[str, int]:
    unit = (item.get("unit") or item.get("Unit") or "").strip().upper()
    if unit not in _ALLOWED_UNITS:
        raise UnsupportedUnitError(unit)

    qty_raw = item.get("quantity")
    if qty_raw is None:
        qty_raw = item.get("Quantity")
    if qty_raw is None:
        qty_raw = item.get("quantityUnit")

    qty = int(to_float(qty_raw))
    if qty <= 0:
        raise ValueError("invalid_item_quantity")

    return unit, qty


def _update_product_stock_with_etag(
    product_id: str,
    delta_boxes: int,
    delta_pallets: int,
    max_retries: int = 6
) -> dict:
    t = table_products()
    attempt = 0

    while True:
        attempt += 1

        p = try_get_product(product_id)
        if not p:
            raise ProductNotFoundError()

        cur_boxes = int(to_float(p.get("StockBoxes")))
        cur_pallets = int(to_float(p.get("StockPallets")))

        new_boxes = cur_boxes + delta_boxes
        new_pallets = cur_pallets + delta_pallets

        if new_boxes < 0 or new_pallets < 0:
            raise InsufficientStockError()

        p["StockBoxes"] = new_boxes
        p["StockPallets"] = new_pallets
        p["UpdatedAt"] = utc_now_iso()

        etag = p.metadata.get("etag")

        try:
            t.update_entity(
                mode=UpdateMode.REPLACE,
                entity=p,
                etag=etag,
                match_condition=MatchConditions.IfNotModified
            )
            return p
        except HttpResponseError:
            if attempt >= max_retries:
                raise
            time.sleep(0.05 * (2 ** (attempt - 1)))


def apply_movement(
    product_id: str,
    movement_type: str,
    items: list[dict],
    open_pallets: int,
    user_id: str,
    user_name: str
) -> dict:

    product = try_get_product(product_id)
    if not product:
        raise ProductNotFoundError()

    format_id = get_primary_format_id(product_id)
    if not format_id:
        raise ProductHasNoFormatError()

    fmt = try_get_format(format_id)
    if not fmt:
        raise FormatNotFoundError(format_id)

    if not bool(fmt.get("IsActive", True)):
        raise FormatInactiveError(format_id)

    caixas_por_palett = int(to_float(fmt.get("CaixasPorPalett")))
    if caixas_por_palett <= 0:
        raise ValueError("format_missing_caixasPorPalett")

    delta_boxes = 0
    delta_pallets = 0

    if movement_type == "IN":
        if open_pallets > 0:
            raise ValueError("openPallets_only_allowed_on_out")

        for item in items:
            unit, qty = _parse_item(item)
            if unit == "CAIXA":
                delta_boxes += qty
            elif unit == "PALETT":
                delta_pallets += qty

        updated = _update_product_stock_with_etag(product_id, delta_boxes, delta_pallets)

        for item in items:
            unit, qty = _parse_item(item)
            create_movement({
                "PartitionKey": product_id,
                "RowKey": new_id(),
                "Type": "IN",
                "Operation": "IN",
                "Unit": unit,
                "UnitNameSnapshot": unit,
                "QuantityUnit": qty,
                "QuantityBoxes": qty if unit == "CAIXA" else 0,
                "QuantityPallets": qty if unit == "PALETT" else 0,
                "FormatId": format_id,
                "FormatNameSnapshot": fmt.get("NomeFormato"),
                "UserId": user_id,
                "UserNameSnapshot": user_name,
                "CreatedAt": utc_now_iso()
            })

    elif movement_type == "OUT":
        if open_pallets < 0:
            raise ValueError("openPallets_must_be_gte_0")

        if open_pallets > 0:
            delta_pallets -= open_pallets
            delta_boxes += open_pallets * caixas_por_palett

        for item in items:
            unit, qty = _parse_item(item)
            if unit == "CAIXA":
                delta_boxes -= qty
            elif unit == "PALETT":
                delta_pallets -= qty

        updated = _update_product_stock_with_etag(product_id, delta_boxes, delta_pallets)

        if open_pallets > 0:
            create_movement({
                "PartitionKey": product_id,
                "Type": "OUT",
                "Operation": "OPEN_PALLET",
                "Unit": "PALETT",
                "UnitNameSnapshot": "PALETT",
                "QuantityUnit": open_pallets,
                "QuantityBoxes": open_pallets * caixas_por_palett,
                "QuantityPallets": open_pallets,
                "FormatId": format_id,
                "FormatNameSnapshot": fmt.get("NomeFormato"),
                "UserId": user_id,
                "UserNameSnapshot": user_name,
                "CreatedAt": utc_now_iso()
            })

        for item in items:
            unit, qty = _parse_item(item)
            create_movement({
                "PartitionKey": product_id,
                "Type": "OUT",
                "Operation": "OUT",
                "Unit": unit,
                "UnitNameSnapshot": unit,
                "QuantityUnit": qty,
                "QuantityBoxes": qty if unit == "CAIXA" else 0,
                "QuantityPallets": qty if unit == "PALETT" else 0,
                "FormatId": format_id,
                "FormatNameSnapshot": fmt.get("NomeFormato"),
                "UserId": user_id,
                "UserNameSnapshot": user_name,
                "CreatedAt": utc_now_iso()
            })
    else:
        raise ValueError("invalid_movement_type")

    stock_boxes = int(to_float(updated.get("StockBoxes")))
    stock_pallets = int(to_float(updated.get("StockPallets")))

    return {
        "productId": product_id,
        "formatId": format_id,
        "stockBoxes": stock_boxes,
        "stockPallets": stock_pallets
    }
