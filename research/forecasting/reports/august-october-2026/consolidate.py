"""Build the executive tables from the audited report CSVs and frozen V3 points."""
import argparse
import csv
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

REPORT = Path(__file__).resolve().parent
ROOT = REPORT.parents[3]
MONTHS = {
    "2026-08-31": "agosto",
    "2026-09-30": "septiembre",
    "2026-10-31": "octubre",
}
SCENARIO = "reporting_cutoff"
SERIES = {"Nacional": "HNL", "Extranjera": "CNBS_PUBLISHED_UNIT_UNVERIFIED",
          "Combinado": "PROVISIONAL_HNL_EQUIVALENT"}
FIELDS = {"Nacional": "nacional", "Extranjera": "extranjera", "Combinado": "combinado"}
MARKET = "MERCADO"
RETRO = "RETROSPECTIVE_BACKTEST"
ORIGINAL = "V3_ORIGINAL_POSCIERRE"
CONTROLS = {"2026-08-31": "165464449.96", "2026-09-30": "168727984.59"}
MODELS = {"trend_seasonality": "Tendencia + estacionalidad", "seasonal_naive": "Mismo mes del año anterior",
          "holt_winters": "Holt-Winters amortiguado", "sarima": "SARIMA"}


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def index_report(rows):
    result = {}
    for row in rows:
        if row["version"] != "V3" or row["escenario"] != SCENARIO:
            continue
        key = (row["mes_objetivo"], row["codigo"], row["moneda"])
        if key in result:
            raise ValueError(f"Fila duplicada en el reporte auditado: {key}")
        result[key] = row
    return result


def number(value):
    return Decimal(value) if value else None


def round_amount(value):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if value is not None else None


def amount_fields(name, value):
    cents = round_amount(value)
    return {name: cents, f"{name}_millones": cents / Decimal("1000000.00") if cents is not None else None}


def sum_components(national, foreign):
    return national + foreign if national is not None and foreign is not None else None


def errors(point, actual, comparable):
    if point is None or actual is None or not comparable:
        return None, None, None
    delta = point - actual
    pct = (100 * abs(delta) / abs(actual)).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP) if actual else None
    return delta, abs(delta), pct


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as dest:
        writer = csv.DictWriter(dest, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows({key: format(value, "f") if isinstance(value, Decimal) else value
                          for key, value in row.items()} for row in rows)


def build():
    base = index_report(read_rows(REPORT / "pronosticos_por_aseguradora.csv")
                        + read_rows(REPORT / "pronosticos_mercado.csv"))
    backtest = index_report(read_rows(REPORT / "backtest_retrospectivo.csv"))
    codes = sorted({code for _, code, _ in base if code != MARKET})
    if len(codes) != 12:
        raise ValueError("El padrón histórico debe contener 12 códigos")
    last = "2026-09-30"
    active = {token.split(":")[1] for token in base[last, MARKET, "Combinado"]["cobertura_observada"].split(";")}
    frozen_files = {row["fuente_pronostico"] for (month, _, _), row in base.items()
                    if MONTHS[month] == "octubre" and row["pronostico"]}
    frozen = {path: read_rows(ROOT / path) for path in frozen_files}
    summaries, comparisons = {}, []

    for month in MONTHS:
        october = MONTHS[month] == "octubre"
        summary = []
        for code in [MARKET, *codes]:
            audit = {series: base[month, code, series] for series in SERIES}
            source = audit if october else {series: backtest.get((month, code, series), {}) for series in SERIES}
            points = {series: number(row.get("pronostico")) for series, row in source.items()}
            actuals = {series: number(row["observado"]) for series, row in audit.items()}
            for series, point in points.items():
                if point is None:
                    continue
                row = source[series]
                if october:
                    original = frozen[row["fuente_pronostico"]][int(row["fila_csv_pronostico"]) - 2]
                    if (original["target"], original["code"], original["series"], original["scenario"],
                        original["model"], number(original["point"])) != (
                        month, code, series, SCENARIO, row["modelo"], point):
                        raise ValueError(f"Pronóstico V3 incompatible con el CSV congelado: {month}/{code}/{series}")
                elif (row["categoria"] != "B_RETROSPECTIVO" or row["objetivo_excluido_del_ajuste"] != "True"
                      or round_amount(number(row["observado"])) != round_amount(actuals[series])):
                    raise ValueError(f"Backtest incompatible con el corte retenido: {month}/{code}/{series}")

            national, foreign, direct = points.values()
            parts = sum_components(national, foreign)
            recommended = direct if direct is not None else parts if code != MARKET else None
            method = "DIRECTO" if direct is not None else "SUMA_COMPONENTES" if recommended is not None else ""
            coverage = ("MERCADO_REPORTADO_CNBS" if code == MARKET and direct is not None
                        else "COMPLETA" if recommended is not None
                        else "PARCIAL" if national is not None or foreign is not None else "SIN_PRONOSTICO")
            institution_status = "MERCADO" if code == MARKET else "ACTIVA_AL_CORTE_CNBS" if code in active else "HISTORICA"
            timing = ORIGINAL if october else RETRO
            combined_model = source["Combinado"].get("modelo") if direct is not None else ""
            if method == "SUMA_COMPONENTES":
                combined_model = " + ".join(source[series]["modelo"] for series in ("Nacional", "Extranjera"))
            row = dict(mes_objetivo=month, codigo=code, aseguradora=audit["Nacional"]["aseguradora"],
                       estado_institucion=institution_status, escenario=SCENARIO)
            for series, unit in SERIES.items():
                prediction = source[series]
                observation = audit[series]
                key = FIELDS[series]
                point = recommended if series == "Combinado" else points[series]
                actual = actuals[series]
                observed_status = ("PENDIENTE" if october else
                                   "SIN_OBSERVACION" if actual is None else "OBSERVADO")
                comparable = (code != MARKET or prediction.get("cohorte_pronostico") == observation["cobertura_observada"])
                delta, absolute, pct = errors(point, actual, comparable)
                model = combined_model if series == "Combinado" else prediction.get("modelo") if point is not None else ""
                metrics = dict(
                    **amount_fields("pronostico", point), **amount_fields("observado", actual),
                    **amount_fields("diferencia", delta), **amount_fields("diferencia_absoluta", absolute),
                    error_porcentual=pct, modelo=model, estado_observado=observed_status,
                    categoria_temporal=timing if point is not None else "SIN_PRONOSTICO",
                    calidad_observada_cnbs=observation["calidad_observado"],
                )
                comparison_status = ("PENDIENTE" if october else "SIN_PRONOSTICO" if point is None else
                                     "SIN_OBSERVACION" if actual is None else
                                     "COHORTE_NO_COMPARABLE" if not comparable else "COMPARABLE")
                comparisons.append(dict(
                    mes_objetivo=month, codigo=code, aseguradora=row["aseguradora"],
                    estado_institucion=institution_status, escenario=SCENARIO, moneda=series, unidad=unit,
                    **metrics, estado_comparacion=comparison_status,
                    cobertura_total=coverage, cobertura_observada=observation["cobertura_observada"],
                    cohorte_pronostico=prediction.get("cohorte_pronostico", ""),
                    estado_nacional_cnbs=observation["estado_nacional_cnbs"],
                    estado_extranjera_cnbs=observation["estado_extranjera_cnbs"],
                    snapshot_observado=observation["snapshot_observado"], fuente_observado=observation["fuente_observado"],
                    origen_experimento=prediction.get("origen_experimento", ""), ejecucion=prediction.get("ejecucion", ""),
                    fuente_pronostico=prediction.get("fuente_pronostico", ""),
                    fila_csv_pronostico=prediction.get("fila_csv_pronostico", ""),
                ))
                row.update({f"{key}_{field}": value for field, value in metrics.items()})
            row.update(
                unidad_nacional=SERIES["Nacional"], unidad_extranjera=SERIES["Extranjera"],
                unidad_combinado=SERIES["Combinado"],
                **amount_fields("combinado_directo", direct),
                **amount_fields("suma_componentes", parts),
                metodo_total_recomendado=method, cobertura_total=coverage,
                instituciones_con_total_disponible=None, instituciones_reportadas_nacional=None,
                instituciones_reportadas_extranjera=None,
                **amount_fields("suma_instituciones_con_total", None),
                **amount_fields("mercado_directo_menos_suma_instituciones", None),
            )
            summary.append(row)

        market, *institutions = summary
        totals = [row["combinado_pronostico"] for row in institutions if row["combinado_pronostico"] is not None]
        subtotal = sum(totals, Decimal("0")) if totals else None
        market.update(instituciones_con_total_disponible=len(totals),
                      instituciones_reportadas_nacional=len(base[last, MARKET, "Nacional"]["cobertura_observada"].split(";")),
                      instituciones_reportadas_extranjera=len(base[last, MARKET, "Extranjera"]["cobertura_observada"].split(";")),
                      **amount_fields("suma_instituciones_con_total", subtotal),
                      **amount_fields("mercado_directo_menos_suma_instituciones",
                                      market["combinado_directo"] - subtotal if subtotal is not None else None))
        control_field, expected = ("combinado_directo", "173778055.27") if october else ("combinado_observado", CONTROLS[month])
        if market[control_field] != Decimal(expected):
            raise ValueError(f"La cifra de control de {month} no coincide con {expected}")
        if october and any(row[f"{key}_observado"] is not None for row in summary for key in FIELDS.values()):
            raise ValueError("El corte retenido de este reporte debe excluir octubre")
        summaries[month] = summary
    return summaries, comparisons


def display(value, missing="—"):
    return missing if value is None else f"{value:,.2f}"


def render(summaries):
    lines = [
        "# Siniestros de Vehículos Automotores en Honduras", "",
        "## Pronóstico ejecutivo de agosto a octubre de 2026", "",
        "Agosto y septiembre usan resultados **RETROSPECTIVE_BACKTEST** de V3 con origen simulado en julio. "
        "Se calcularon después de los meses evaluados. Octubre usa **V3_ORIGINAL_POSCIERRE**, estimaciones "
        "congeladas el 18 de noviembre con corte en septiembre. El snapshot oficial retenido cierra el 30 de "
        "septiembre. Los observados y errores de octubre quedan pendientes.", "",
        "Escenario **reporting_cutoff**. Nacional en HNL, Extranjera en la unidad publicada por CNBS y "
        "Combinado en **PROVISIONAL_HNL_EQUIVALENT**. Se suman los importes publicados sin conversión cambiaria. "
        "Los CSV incluyen columnas en millones de la unidad correspondiente. El total recomendado usa el combinado "
        "directo cuando existe y, para una aseguradora, admite la suma si ambos componentes están disponibles. "
        "Una fila parcial conserva el pronóstico de la clase disponible. «—» indica dato ausente.", "",
        "El observado combinado de cada aseguradora exige ambas clases. El observado de mercado suma los agregados "
        "completos por clase. El error porcentual es el error absoluto dividido por el valor absoluto observado. "
        "Los errores usan los valores de origen y se redondean al presentar. El código 0616 corresponde a un registro "
        "histórico fuera de la cobertura de septiembre. Los demás códigos figuran en ese corte CNBS.", "",
    ]
    headers = ["Código y aseguradora", "Total recomendado", "Observado combinado", "Desvío absoluto", "Error %",
               "Nacional", "Extranjera", "Combinado directo", "Suma de componentes", "Modelo del total", "Cobertura"]
    for month, rows in summaries.items():
        market = rows[0]
        label = MONTHS[month]
        october = label == "octubre"
        lines += [
            f"### {label.capitalize()} de 2026", "",
            f"**{market['combinado_categoria_temporal']}** · Mercado directo **{display(market['combinado_directo'])}** "
            f"({market['combinado_directo_millones']:.2f} millones). "
            f"Observado **{display(market['combinado_observado'], 'Pendiente')}**.", "",
            "| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |",
        ]
        for row in rows:
            model = row["combinado_modelo"] or row["nacional_modelo"] or row["extranjera_modelo"]
            model_label = MODELS.get(model, model) if model else "—"
            if model and not row["combinado_modelo"]:
                model_label += " (Nacional)" if row["nacional_modelo"] else " (Extranjera)"
            coverage = {
                "MERCADO_REPORTADO_CNBS": "Mercado reportado", "COMPLETA": "Completa",
                "PARCIAL": "Parcial", "SIN_PRONOSTICO": "Sin pronóstico",
            }[row["cobertura_total"]]
            if row["estado_institucion"] == "HISTORICA":
                coverage += " · Histórica"
            if not october and row["combinado_estado_observado"] == "SIN_OBSERVACION":
                coverage += " · Sin observado combinado"
            fields = [
                f"**{row['codigo']}** · {row['aseguradora']}", display(row["combinado_pronostico"]),
                display(row["combinado_observado"], "Pendiente" if october else "—"),
                display(row["combinado_diferencia_absoluta"], "Pendiente" if october else "—"),
                display(row["combinado_error_porcentual"], "Pendiente" if october else "—"),
                display(row["nacional_pronostico"]), display(row["extranjera_pronostico"]),
                display(row["combinado_directo"]), display(row["suma_componentes"]), model_label, coverage,
            ]
            lines.append("| " + " | ".join(fields) + " |")
        lines += [
            "",
            f"La suma de las **{market['instituciones_con_total_disponible']}** aseguradoras con total disponible es "
            f"**{display(market['suma_instituciones_con_total'])}**. El pronóstico directo supera esa suma en "
            f"**{display(market['mercado_directo_menos_suma_instituciones'])}**. El corte de referencia incluye "
            f"{market['instituciones_reportadas_nacional']} contribuyentes en Nacional y "
            f"{market['instituciones_reportadas_extranjera']} en Extranjera. La suma individual cubre solo el "
            "subconjunto con total disponible y el pronóstico directo se estima de forma independiente.", "",
            f"[CSV de {label}](resumen_ejecutivo_{label}_2026.csv)", "",
        ]
    lines += [
        "## Validación y procedencia", "",
        "- [Comparación por aseguradora, mercado y moneda](comparacion_pronostico_observado.csv) con diferencias "
        "firmadas, errores absolutos y porcentuales, modelos, banderas CNBS y filas fuente.",
        "- [Backtests V3 auditados](backtest_retrospectivo.csv) y [reporte de auditoría](reporte_agosto_septiembre_octubre_2026.md).",
        "- [Mercado V3 congelado](../../v3/models/results/september-2026/direct_market_forecasts.csv) y "
        "[aseguradoras V3 congeladas](../../v3/models/results/september-2026/forecasts_by_institution.csv).",
        "- [Manifiesto de las observaciones y artefactos auditados](manifest.json).", "",
        "Regeneración local desde este directorio con `python3 consolidate.py`.", "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=REPORT)
    output = parser.parse_args().output
    summaries, comparisons = build()
    output.mkdir(parents=True, exist_ok=True)
    for month, rows in summaries.items():
        write_csv(output / f"resumen_ejecutivo_{MONTHS[month]}_2026.csv", rows)
    write_csv(output / "comparacion_pronostico_observado.csv", comparisons)
    (output / "reporte_consolidado.md").write_text(render(summaries), encoding="utf-8")


if __name__ == "__main__":
    main()
