"""Read the saved monthly executive summaries for the local dashboard."""
import csv
import re

from dashboard.forecast import ForecastArtifactError, ForecastQueryError
from investigation.models import ROOT

ROUTE = "/api/forecast/v3/executive"
REPORT = ROOT / "research/forecasting/reports/institution-validation"
MONTHS = {"2026-08": "agosto", "2026-09": "septiembre", "2026-10": "octubre"}


def historical_performance(filters):
    allowed = {
        "moneda": {"Nacional", "Extranjera", "Combinado"},
        "escenario": {"reporting_cutoff", "lag_aware"},
        "periodo": {"HISTORICO_PRE_AGOSTO", "AGOSTO_SEPTIEMBRE_2026"},
    }
    if (set(filters) != {"code", *allowed} or any(len(v) != 1 for v in filters.values())
            or not re.fullmatch(r"[0-9]{4}", filters["code"][0])
            or any(filters[key][0] not in values for key, values in allowed.items())):
        raise ForecastQueryError("Filtros de desempeño inválidos")
    with (REPORT / "metricas_historicas.csv").open(encoding="utf-8", newline="") as source:
        rows = [row for row in csv.DictReader(source) if row["codigo"] == filters["code"][0]
                and all(row[key] == filters[key][0] for key in allowed)]
    if not rows:
        raise ForecastQueryError("Código institucional ausente del padrón")
    if [row["horizonte"] for row in rows] != [str(h) for h in range(1, 8)]:
        raise ForecastArtifactError("Desempeño histórico incompleto")
    return {"schema_version": 1, "rows": rows}


def executive_summary(filters):
    if "code" in filters:
        return historical_performance(filters)
    month = filters.get("month", [])
    if set(filters) != {"month"} or len(month) != 1 or month[0] not in MONTHS:
        raise ForecastQueryError("Selecciona agosto, septiembre u octubre de 2026")
    path = REPORT / f"resumen_ejecutivo_{MONTHS[month[0]]}_2026.csv"
    with path.open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    if (len(rows) != 13 or rows[0]["codigo"] != "MERCADO" or len({row["codigo"] for row in rows}) != 13
            or any(row["mes_objetivo"][:7] != month[0] for row in rows)):
        raise ForecastArtifactError("Resumen mensual incompleto")
    return {"schema_version": 1, "rows": rows}
