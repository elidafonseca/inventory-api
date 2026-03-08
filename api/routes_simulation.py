import math
import azure.functions as func
from api.http import read_json, json_response
from api.security import get_claims

from infra.repos_products import try_get_product
from infra.repos_formats import try_get_format
from infra.repos_product_formats import get_primary_format_id
from shared.utils import to_float


_ALLOWED_UNITS = {"M2", "KG", "CAIXA", "PALETT"}


def _to_requested_m2(unit: str, qty: float, fmt: dict) -> float:
    u = (unit or "").strip().upper()
    if u not in _ALLOWED_UNITS:
        raise ValueError(f"unsupported_unit:{u}")
    if qty <= 0:
        raise ValueError("invalid_quantity")

    if u == "M2":
        return qty

    m2_caixa = to_float(fmt.get("M2PorCaixa"))
    m2_palett = to_float(fmt.get("M2PorPalett"))
    kg_caixa = to_float(fmt.get("KgPorCaixa"))

    if u == "CAIXA":
        if m2_caixa <= 0:
            raise ValueError("format_missing_m2PorCaixa")
        return qty * m2_caixa

    if u == "PALETT":
        if m2_palett <= 0:
            raise ValueError("format_missing_m2PorPalett")
        return qty * m2_palett

    if u == "KG":
        if kg_caixa <= 0 or m2_caixa <= 0:
            raise ValueError("format_missing_kgPorCaixa_or_m2PorCaixa")
        # proporcional via caixa
        return qty * (m2_caixa / kg_caixa)

    raise ValueError(f"unsupported_unit:{u}")


def register_simulation_routes(app: func.FunctionApp):

    @app.route(route="simulation", methods=["POST"])
    def simulate(req: func.HttpRequest) -> func.HttpResponse:

        claims = get_claims(req)
        if not claims:
            return json_response(401, {"error": "unauthorized"})

        body = read_json(req)

        product_id = (body.get("productId") or "").strip()
        unit = (body.get("unit") or "").strip().upper()
        quantity = to_float(body.get("quantity"))

        if not product_id or not unit or quantity <= 0:
            return json_response(400, {"error": "invalid_request"})

        product = try_get_product(product_id)
        if not product:
            return json_response(404, {"error": "product_not_found"})

        format_id = get_primary_format_id(product_id)
        if not format_id:
            return json_response(400, {"error": "product_has_no_format"})

        fmt = try_get_format(format_id)
        if not fmt:
            return json_response(400, {"error": "format_not_found"})
        if not bool(fmt.get("IsActive", True)):
            return json_response(400, {"error": "format_inactive"})

        m2_caixa = to_float(fmt.get("M2PorCaixa"))
        caixas_por_palett = int(to_float(fmt.get("CaixasPorPalett")))
        m2_palett = to_float(fmt.get("M2PorPalett"))
        kg_caixa = to_float(fmt.get("KgPorCaixa"))

        if m2_caixa <= 0:
            return json_response(400, {"error": "format_missing_m2PorCaixa"})
        if caixas_por_palett <= 0:
            return json_response(400, {"error": "format_missing_caixasPorPalett"})

        # 1) converte o pedido para m² (só pra referência/relatório da simulação)
        try:
            requested_m2 = _to_requested_m2(unit, quantity, fmt)
        except ValueError as ex:
            return json_response(400, {"error": str(ex)})

        # 2) calcula caixas necessárias (não abre caixa => sempre arredonda pra cima quando vier de m²/kg)
        if unit in {"CAIXA", "PALETT"}:
            # já é discreto
            if unit == "CAIXA":
                boxes_needed = int(quantity)
            else:
                boxes_needed = int(quantity) * caixas_por_palett
        else:
            # M2 ou KG => caixas necessárias por arredondamento
            boxes_needed = int(math.ceil(requested_m2 / m2_caixa))

        # 3) sugere um "mix" (opcional): pallets inteiros + caixas restantes
        pallets_needed = boxes_needed // caixas_por_palett
        remaining_boxes = boxes_needed - (pallets_needed * caixas_por_palett)

        # 4) estoque disponível real
        stock_boxes = int(to_float(product.get("StockBoxes")))
        stock_pallets = int(to_float(product.get("StockPallets")))

        # 5) checagens
        # 5.1 sem abrir pallet: precisa ter pallets e caixas exatamente conforme o mix sugerido
        has_stock_without_open = stock_boxes >= boxes_needed

        # 5.2 permitindo abrir pallet: transforma todos os pallets em caixas "potenciais"
        total_boxes_if_open_all = stock_boxes + (stock_pallets * caixas_por_palett)
        has_stock_with_open = total_boxes_if_open_all >= boxes_needed

        # 6) m² equivalente do consumo (sempre múltiplo de caixa)
        m2_consumed = boxes_needed * m2_caixa

        return json_response(200, {
            "productId": product_id,
            "formatId": format_id,

            "requested": {
                "unit": unit,
                "quantity": quantity,
                "m2": requested_m2
            },

            "needed": {
                "boxes": boxes_needed,
                "palletsSuggested": pallets_needed,
                "boxesRemainingSuggested": remaining_boxes,
                "m2Consumed": m2_consumed
            },

            "available": {
                "boxes": stock_boxes,
                "pallets": stock_pallets,
                "m2Equivalent": (stock_boxes * m2_caixa) + (stock_pallets * m2_palett)
            },

            "hasStock": {
                "withoutOpeningPallet": has_stock_without_open,
                "withOpeningPallet": has_stock_with_open
            }
        })
