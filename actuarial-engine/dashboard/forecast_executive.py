"""Serve the saved executive summaries with current V3 monitoring results."""
import csv
import re
from decimal import Decimal, ROUND_HALF_UP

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


def apply_observed_results(rows, date, evaluation):
    if evaluation is None or date not in evaluation["official_dates"]:
        return False
    scenario = rows[0]["escenario"]
    outcomes = {(outcome["code"], outcome["series"].lower()): outcome for outcome in evaluation["rows"]
                if outcome["date"] == date and outcome["scenario"] == scenario}
    for row in rows:
        for series in ("nacional", "extranjera", "combinado"):
            outcome = outcomes[row["codigo"], series]
            for field, key in (("observado", "observed"), ("diferencia", "signed_error"),
                               ("diferencia_absoluta", "absolute_error")):
                value = outcome[key]
                cents = Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if value is not None else None
                row[f"{series}_{field}"] = format(cents, "f") if cents is not None else ""
                row[f"{series}_{field}_millones"] = format(cents / 1_000_000, "f") if cents is not None else ""
            percentage = outcome["error_pct"]
            row[f"{series}_error_porcentual"] = f"{percentage:.6f}" if percentage is not None else ""
            row[f"{series}_estado_observado"] = "OBSERVADO" if outcome["observed"] is not None else "SIN_OBSERVACION"
            row[f"{series}_calidad_observada_cnbs"] = ";".join(outcome["quality_flags"])
    return True


def executive_summary(filters, monitoring):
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
    # August and September use the archived retrospective backtest. October uses frozen V3.
    published = month[0] != "2026-10" or apply_observed_results(
        rows, rows[0]["mes_objetivo"], monitoring.latest_evaluation()
    )
    return {"schema_version": 1, "rows": rows, "published": published}
