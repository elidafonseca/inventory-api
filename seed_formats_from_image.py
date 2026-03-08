from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import List, Dict, Any, Tuple

from azure.data.tables import TableServiceClient, TransactionOperation

TABLE_CONN = "UseDevelopmentStorage=true"
TABLE_FORMATS = "Formats"
PARTITION = "F"

def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

def new_id() -> str:
    return str(uuid.uuid4())

def normalize_name(s: str) -> str:
    return " ".join(s.strip().lower().split())

def chunk(lst, size):
    for i in range(0, len(lst), size):
        yield lst[i:i + size]

SEED = [
    # formato, pecas/caixa, m2/caixa, caixas/palett, m2/palett, kg/caixa, kg/palett

    {"nomeFormato": "60x120cm ret.",     "pecasPorCaixa": 2,  "m2PorCaixa": 1.44, "caixasPorPalett": 36, "m2PorPalett": 51.84,  "kgPorCaixa": 32.50, "kgPorPalett": 1190.00},
    {"nomeFormato": "60x120cm ret. pol", "pecasPorCaixa": 2,  "m2PorCaixa": 1.44, "caixasPorPalett": 36, "m2PorPalett": 51.84,  "kgPorCaixa": 37.00, "kgPorPalett": 1352.00},

    {"nomeFormato": "76x76cm ret.",      "pecasPorCaixa": 3,  "m2PorCaixa": 1.73, "caixasPorPalett": 35, "m2PorPalett": 60.55,  "kgPorCaixa": 33.00, "kgPorPalett": 1175.00},
    {"nomeFormato": "76x76cm ret. pol",  "pecasPorCaixa": 3,  "m2PorCaixa": 1.73, "caixasPorPalett": 35, "m2PorPalett": 60.55,  "kgPorCaixa": 35.50, "kgPorPalett": 1262.50},

    {"nomeFormato": "60x60cm ret.",      "pecasPorCaixa": 5,  "m2PorCaixa": 1.80, "caixasPorPalett": 40, "m2PorPalett": 72.00,  "kgPorCaixa": 31.60, "kgPorPalett": 1290.00},
    {"nomeFormato": "58x58cm ret.",      "pecasPorCaixa": 5,  "m2PorCaixa": 1.68, "caixasPorPalett": 40, "m2PorPalett": 67.20,  "kgPorCaixa": 29.00, "kgPorPalett": 1180.00},

    {"nomeFormato": "46x46cm ret.",      "pecasPorCaixa": 11, "m2PorCaixa": 2.36, "caixasPorPalett": 56, "m2PorPalett": 132.16, "kgPorCaixa": 33.00, "kgPorPalett": 1868.00},

    {"nomeFormato": "22x90cm ret.",      "pecasPorCaixa": 9,  "m2PorCaixa": 1.82, "caixasPorPalett": 48, "m2PorPalett": 87.36,  "kgPorCaixa": 33.00, "kgPorPalett": 1604.00},

    {"nomeFormato": "32x60cm ret.",      "pecasPorCaixa": 10, "m2PorCaixa": 1.93, "caixasPorPalett": 40, "m2PorPalett": 77.20,  "kgPorCaixa": 35.50, "kgPorPalett": 1440.00},

    {"nomeFormato": "34x50cm EKO I",     "pecasPorCaixa": 14, "m2PorCaixa": 2.38, "caixasPorPalett": 42, "m2PorPalett": 99.96,  "kgPorCaixa": 35.98, "kgPorPalett": 1531.16},

    {"nomeFormato": "34x50cm EKO II",    "pecasPorCaixa": 7,  "m2PorCaixa": 0.97, "caixasPorPalett": 56, "m2PorPalett": 54.32,  "kgPorCaixa": 17.20, "kgPorPalett": 983.20},

{"nomeFormato": "Biokão",    "pecasPorCaixa": 8,  "m2PorCaixa": 2.89, "caixasPorPalett": 48, "m2PorPalett": 138.72,  "kgPorCaixa": 0, "kgPorPalett": 0},
]
def build_entity(item: Dict[str, Any]) -> Dict[str, Any]:
    now = utc_now_iso()
    rid = new_id()
    return {
        "PartitionKey": PARTITION,
        "RowKey": rid,
        "FormatId": rid,
        "NomeFormato": item["nomeFormato"],
        "NameNormalized": normalize_name(item["nomeFormato"]),
        "PecasPorCaixa": int(item["pecasPorCaixa"]),
        "M2PorCaixa": float(item["m2PorCaixa"]),
        "CaixasPorPalett": int(item["caixasPorPalett"]),
        "M2PorPalett": float(item["m2PorPalett"]),
        "KgPorCaixa": float(item["kgPorCaixa"]),
        "KgPorPalett": float(item["kgPorPalett"]),
        "IsActive": True,
        "CreatedAt": now,
        "UpdatedAt": now,
    }

def main():
    service = TableServiceClient.from_connection_string(TABLE_CONN)
    service.create_table_if_not_exists(TABLE_FORMATS)
    table = service.get_table_client(TABLE_FORMATS)

    # Nesta versão do SDK: submit_transaction recebe List[Tuple[TransactionOperation, entity]]
    actions: List[Tuple[TransactionOperation, Dict[str, Any]]] = []
    for item in SEED:
        actions.append((TransactionOperation.CREATE, build_entity(item)))

    for batch in chunk(actions, 100):
        table.submit_transaction(batch)

    print(f"Inseridos {len(actions)} formatos em {TABLE_FORMATS}.")

if __name__ == "__main__":
    main()
