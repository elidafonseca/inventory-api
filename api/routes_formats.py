import azure.functions as func
from api.http import read_json, json_response
from api.security import get_claims
from shared.utils import utc_now_iso, new_id, normalize_name, to_float
from infra.repos_formats import list_formats, create_format, try_get_format

def register_formats_routes(app: func.FunctionApp):
    @app.route(route="formats", methods=["GET"])
    def formats_get(req: func.HttpRequest) -> func.HttpResponse:
        claims = get_claims(req)
        if not claims:
            return json_response(401, {"error": "unauthorized"})

        search = (req.params.get("search") or "").strip()
        active = (req.params.get("active") or "").strip().lower()

        filter_q = "PartitionKey eq 'F'"
        if active in ["true", "1", "yes"]:
            filter_q += " and IsActive eq true"
        elif active in ["false", "0", "no"]:
            filter_q += " and IsActive eq false"

        if search:
            s = normalize_name(search).replace("'", "''")
            filter_q += f" and NameNormalized ge '{s}' and NameNormalized lt '{s}~'"

        items = [_map_format(e) for e in list_formats(filter_q)]
        items.sort(key=lambda x: (x.get("nomeFormato") or "").lower())

        return json_response(200, {"items": items})

    @app.route(route="formats", methods=["POST"])
    def formats_post(req: func.HttpRequest) -> func.HttpResponse:
        claims = get_claims(req)
        if not claims:
            return json_response(401, {"error": "unauthorized"})

        body = read_json(req)

        nome = (body.get("nomeFormato") or body.get("name") or "").strip()
        pecas_por_caixa = int(to_float(body.get("pecasPorCaixa")))
        m2_por_caixa = to_float(body.get("m2PorCaixa"))
        caixas_por_palett = int(to_float(body.get("caixasPorPalett")))
        m2_por_palett = to_float(body.get("m2PorPalett"))
        kg_por_caixa = to_float(body.get("kgPorCaixa"))
        kg_por_palett = to_float(body.get("kgPorPalett"))

        if not nome:
            return json_response(400, {"error": "nomeFormato_required"})

        if pecas_por_caixa <= 0:
            return json_response(400, {"error": "pecasPorCaixa_must_be_gt_0"})
        if m2_por_caixa <= 0:
            return json_response(400, {"error": "m2PorCaixa_must_be_gt_0"})
        if caixas_por_palett <= 0:
            return json_response(400, {"error": "caixasPorPalett_must_be_gt_0"})

        if m2_por_palett <= 0:
            m2_por_palett = m2_por_caixa * caixas_por_palett

        if (kg_por_caixa > 0 and kg_por_palett <= 0) or (kg_por_palett > 0 and kg_por_caixa <= 0):
            return json_response(400, {"error": "kgPorCaixa_and_kgPorPalett_must_both_be_set_or_zero"})

        format_id = new_id()
        entity = {
            "PartitionKey": "F",
            "RowKey": format_id,
            "FormatId": format_id,
            "NomeFormato": nome,
            "NameNormalized": normalize_name(nome),
            "PecasPorCaixa": pecas_por_caixa,
            "M2PorCaixa": m2_por_caixa,
            "CaixasPorPalett": caixas_por_palett,
            "M2PorPalett": m2_por_palett,
            "KgPorCaixa": kg_por_caixa,
            "KgPorPalett": kg_por_palett,
            "IsActive": True,
            "CreatedAt": utc_now_iso(),
            "UpdatedAt": utc_now_iso(),
        }
        create_format(entity)
        return json_response(201, {"formatId": format_id})

    @app.route(route="formats/{id}", methods=["GET"])
    def formats_get_by_id(req: func.HttpRequest) -> func.HttpResponse:
        claims = get_claims(req)
        if not claims:
            return json_response(401, {"error": "unauthorized"})

        format_id = req.route_params.get("id")
        e = try_get_format(format_id)
        if not e:
            return json_response(404, {"error": "not_found"})

        return json_response(200, _map_format(e))

def _map_format(e: dict) -> dict:
    return {
        "formatId": e.get("RowKey"),
        "nomeFormato": e.get("NomeFormato"),
        "pecasPorCaixa": int(to_float(e.get("PecasPorCaixa"))),
        "m2PorCaixa": to_float(e.get("M2PorCaixa")),
        "caixasPorPalett": int(to_float(e.get("CaixasPorPalett"))),
        "m2PorPalett": to_float(e.get("M2PorPalett")),
        "kgPorCaixa": to_float(e.get("KgPorCaixa")),
        "kgPorPalett": to_float(e.get("KgPorPalett")),
        "isActive": bool(e.get("IsActive", True)),
        "updatedAt": e.get("UpdatedAt"),
    }
