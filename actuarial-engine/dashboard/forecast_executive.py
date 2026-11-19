"""Read the saved monthly executive summaries for the local dashboard."""
import csv

from dashboard.forecast import ForecastArtifactError, ForecastQueryError
from investigation.models import ROOT

ROUTE = "/api/forecast/v3/executive"
REPORT = ROOT / "research/forecasting/reports/august-october-2026"
MONTHS = {"2026-08": "agosto", "2026-09": "septiembre", "2026-10": "octubre"}


def executive_summary(filters):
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
