"""Audit frozen forecasts and write the local Phase 6 report without fitting or network."""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import median, pstdev

from consolidate import (
    MARKET, MODELS, MONTHS, REPORT, ROOT, SERIES, amount_fields, display, errors,
    index_report, number, read_rows, round_amount, sum_components, write_csv,
)
from research.forecasting.audit import add_months
from research.forecasting.monitoring.src.snapshots import compare_raw
from research.forecasting.v3.models.inputs import PROTOCOL, eligible_end

V3 = ROOT / "research/forecasting/v3"
DATA = V3 / "data"
FROZEN = V3 / "models/results/september-2026"
OUTPUT = REPORT.parent / "institution-validation"
FIRST = "2018-01-31"
AUGUST, SEPTEMBER, OCTOBER = MONTHS
MIN_HISTORY = PROTOCOL["minimum_history"]
SCENARIOS = ("reporting_cutoff", "lag_aware")
PERIODS = ("HISTORICO_PRE_AGOSTO", "AGOSTO_SEPTIEMBRE_2026")
STATUSES = {
    "COMPLETE_BOTH_CURRENCIES": "Completa",
    "NATIONAL_ONLY_CONFIRMED": "Nacional confirmado",
    "PARTIAL_COVERAGE": "Parcial",
    "INSUFFICIENT_HISTORY": "Historia insuficiente",
    "HISTORICAL_INACTIVE": "Histórica",
    "MERCADO_REPORTADO_CNBS": "Mercado reportado",
}
FOCUS = ("0613", "0609", "0618", "0604", "0608")


def month_distance(start, end):
    return (int(end[:4]) - int(start[:4])) * 12 + int(end[5:7]) - int(start[5:7])


def coverage_policy(*, active, national, foreign, documented_national_scope=False):
    if not active:
        return "HISTORICAL_INACTIVE"
    if national is not None and foreign is not None:
        return "COMPLETE_BOTH_CURRENCIES"
    if national is not None and documented_national_scope:
        return "NATIONAL_ONLY_CONFIRMED"
    if national is not None or foreign is not None:
        return "PARTIAL_COVERAGE"
    return "INSUFFICIENT_HISTORY"


def unit_status(amount, source_rows):
    if amount is not None:
        return "OBSERVED_NEGATIVE" if amount < 0 else "OBSERVED"
    return "BLOCKED_OR_INCOMPLETE" if source_rows else "NO_ROW"


def verified_bytes(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Hash de evidencia inválido: {path}")
    return data


def verify_frozen():
    manifest = json.loads((REPORT / "manifest.json").read_bytes())
    for path, digest in manifest["input_sha256"].items():
        verified_bytes(ROOT / path, digest)
    for path, digest in manifest["output_sha256"].items():
        verified_bytes(REPORT / path, digest)
    return manifest


def build_coverage():
    panel = {(r["institution_code"], r["report_date"]): r for r in read_rows(DATA / "institution_monthly.csv")}
    records = {(r["institution_code"], r["currency"]): r for r in read_rows(DATA / "institution_coverage.csv")}
    monthly, summary = [], {}
    count = month_distance(FIRST, SEPTEMBER) + 1
    codes = sorted({code for code, _ in records})
    for code in codes:
        national, foreign = (records[code, kind] for kind in ("Nacional", "Extranjera"))
        first = min(d for r in (national, foreign) if (d := r["first_report_date"]))
        last = max(national["last_report_date"], foreign["last_report_date"])
        has_foreign_history = bool(foreign["first_report_date"])
        foreign_stopped = has_foreign_history and foreign["last_report_date"] < SEPTEMBER
        flags = []
        for currency, row in (("Nacional", national), ("Extranjera", foreign)):
            if int(row["internal_missing_months"]):
                flags.append(f"{currency}:INTERMITENTE")
            if int(row["blocked_months"]):
                flags.append(f"{currency}:BLOQUEADA_O_INCOMPLETA")
        state = ("SIN_REGISTROS_EXTRANJERA" if not has_foreign_history else
                 "EXTRANJERA_DEJO_DE_REPORTARSE" if foreign_stopped else "REPORTA_AMBAS_CLASES")
        latest = int(foreign["contiguous_usable_through_latest_month"])
        historical = last < SEPTEMBER
        if historical:
            reason = f"Último registro del código en {last}. Código histórico del panel de Vehículos Automotores."
        elif not has_foreign_history:
            reason = ("Sin filas Extranjera en el historial observable. Falta documentación que "
                      "confirme que Nacional agota el alcance publicado.")
        elif latest < MIN_HISTORY:
            reason = (f"Reporta Extranjera. Tiene {latest} meses utilizables consecutivos al 30/09/2026, "
                      f"frente a los {MIN_HISTORY} exigidos por V3, con brechas históricas.")
        else:
            reason = "Ambas clases tienen pronósticos elegibles. El total recomendado usa la serie combinada directa V3."
        summary[code] = dict(
            codigo=code, aseguradora=panel[code, last]["institution_name"], primer_registro=first, ultimo_registro=last,
            estado_panel="HISTORICAL_INACTIVE" if historical else "ACTIVA_AL_CORTE_CNBS", perfil_extranjera=state,
            banderas=";".join(flags), extranjera_justificacion=reason, evidencia_alcance_solo_nacional="",
            **{f"{prefix}_{field}": r[field] for prefix, r in (("nacional", national), ("extranjera", foreign))
               for field in ("first_report_date", "last_report_date", "reported_months", "usable_months", "blocked_months",
                             "internal_missing_months", "internal_missing_dates", "contiguous_usable_through_latest_month")},
        )
        count_states = Counter()
        for index in range(count):
            month = add_months(FIRST, index)
            row = panel.get((code, month), {})
            n, f = (number(row.get(field)) for field in ("national_monthly", "foreign_monthly"))
            n_rows, f_rows = (row.get(field, "") for field in ("national_source_rows", "foreign_source_rows"))
            ns, fs = unit_status(n, n_rows), unit_status(f, f_rows)
            count_states.update((("Nacional", ns), ("Extranjera", fs)))
            monthly.append(dict(
                mes=month, codigo=code, estado_periodo=("ANTES_PRIMER_REGISTRO" if month < first else
                    "DESPUES_ULTIMO_REGISTRO" if month > last else "HISTORIA_OBSERVABLE"),
                nacional_estado=ns, extranjera_estado=fs, nacional=n, extranjera=f, combinado=sum_components(n, f),
                nacional_derivacion=row.get("national_status", ""), extranjera_derivacion=row.get("foreign_status", ""),
                nacional_filas_fuente=n_rows, extranjera_filas_fuente=f_rows, calidad_cnbs=row.get("quality_flags", ""),
            ))
        for currency, reference in (("Nacional", national), ("Extranjera", foreign)):
            usable = count_states[currency, "OBSERVED"] + count_states[currency, "OBSERVED_NEGATIVE"]
            blocked = count_states[currency, "BLOCKED_OR_INCOMPLETE"]
            if (usable, blocked) != (int(reference["usable_months"]), int(reference["blocked_months"])):
                raise ValueError(f"Cobertura mensual no concilia: {code}/{currency}")
    return panel, monthly, summary


def keyed_panel():
    amounts = {}
    for row in read_rows(FROZEN / "experimental_observations.csv"):
        code, month = row["institution_code"], row["report_date"]
        for currency, field in zip(SERIES, ("national_monthly", "foreign_monthly", "paired_provisional")):
            if row[field]:
                amounts[currency, code, month] = Decimal(row[field])
    return amounts


def matched_pair(point, naive, reference, actual):
    if any(v is None for v in (point, naive, reference, actual)):
        return None
    if round_amount(naive) != round_amount(reference):
        raise ValueError("Seasonal Naive difiere del importe publicado del mismo mes del año anterior")
    # Use the exact retained prior-year amount for the budgeting reference.
    return point - actual, reference - actual


def matched_history(amounts):
    selections = {(r["series"], r["code"], r["scenario"]): r for r in read_rows(FROZEN / "model_selection.csv")
                  if r["selected"] == "True"}
    pairs = defaultdict(dict)
    with (FROZEN / "backtest_predictions.csv").open(newline="", encoding="utf-8") as source:
        for line, row in enumerate(csv.DictReader(source), 2):
            series, code, scenario, origin, target, model = (
                row[k] for k in ("series", "code", "scenario", "origin", "target", "model"))
            if row["phase"] != "evaluation" or code == MARKET or row["actual_status"] != "OBSERVED":
                continue
            selection = selections.get((series, code, scenario))
            if selection is None or model not in {selection["model"], "seasonal_naive"}:
                continue
            cutoff = row["latest_allowed_observation"]
            horizon, steps = int(row["horizon"]), int(row["steps_from_training"])
            if (selection["last_target"] and selection["last_target"] >= origin
                or cutoff != eligible_end(origin, scenario) or not cutoff <= origin < target
                or horizon != month_distance(origin, target) or steps != month_distance(cutoff, target)):
                raise ValueError(f"Corte u horizonte inválido en backtest V3, fila {line}")
            key = (series, code, scenario, origin, target, horizon, steps, cutoff)
            if model in pairs[key]:
                raise ValueError(f"Par duplicado: {key}, {model}")
            pairs[key][model] = (line, row)

    groups = defaultdict(list)
    for key, models in pairs.items():
        series, code, scenario, origin, target, horizon, steps, cutoff = key
        selection = selections[series, code, scenario]
        chosen, naive = (models.get(model) for model in (selection["model"], "seasonal_naive"))
        reference_month = add_months(target, -12)
        if chosen is None or naive is None or reference_month > cutoff:
            continue
        actual = amounts.get((series, code, target))
        reference = amounts.get((series, code, reference_month))
        if round_amount(number(chosen[1]["actual"])) != round_amount(actual) or (
            round_amount(number(naive[1]["actual"])) != round_amount(actual)
        ):
            raise ValueError(f"Observados incompatibles al emparejar {key}")
        point = number(chosen[1]["point"])
        deltas = matched_pair(point, number(naive[1]["point"]), reference, actual)
        if deltas is None:
            continue
        # A frozen Seasonal Naive model is the reference even if binary floating point differs.
        delta, baseline_delta = deltas
        if selection["model"] == "seasonal_naive":
            delta = baseline_delta
        period = PERIODS[0] if target < AUGUST else PERIODS[1]
        groups[period, series, code, scenario, horizon].append(dict(
            origen=origin, objetivo=target, corte=cutoff, pasos_desde_ajuste=steps, referencia_mes=reference_month,
            pronostico=point, referencia=reference, observado=actual, error_modelo=delta, error_referencia=baseline_delta,
            fila_modelo=chosen[0], fila_referencia=naive[0],
        ))
    return selections, groups


def calculate_metrics(pairs):
    n = len(pairs)
    targets = len({r["objetivo"] for r in pairs})
    origins = len({r["origen"] for r in pairs})
    d1 = [r["error_modelo"] for r in pairs]
    d2 = [r["error_referencia"] for r in pairs]
    abs1, abs2 = sum(map(abs, d1)), sum(map(abs, d2))
    denominator = sum(abs(r["observado"]) for r in pairs)
    wins = sum(abs(a) < abs(b) - Decimal("0.0000001") for a, b in zip(d1, d2))
    losses = sum(abs(b) < abs(a) - Decimal("0.0000001") for a, b in zip(d1, d2))
    valid_wape = n and denominator >= Decimal(str(PROTOCOL["min_wape_denominator"]))
    return dict(
        pares=n, objetivos_unicos=targets, origenes_unicos=origins,
        primer_objetivo=min((r["objetivo"] for r in pairs), default=""),
        ultimo_objetivo=max((r["objetivo"] for r in pairs), default=""),
        **amount_fields("mae_modelo", abs1 / n if n else None),
        **amount_fields("mae_seasonal_naive", abs2 / n if n else None),
        **amount_fields("mejora_mae", (abs2 - abs1) / n if n else None),
        **amount_fields("sesgo_modelo", sum(d1) / n if n else None),
        **amount_fields("sesgo_seasonal_naive", sum(d2) / n if n else None),
        wape_modelo_pct=round_amount(100 * abs1 / denominator) if valid_wape else None,
        wape_seasonal_naive_pct=round_amount(100 * abs2 / denominator) if valid_wape else None,
        victorias=wins, empates=n - wins - losses, derrotas=losses,
        victorias_pct=round_amount(Decimal(100 * wins) / n) if n else None,
    )


def build_metrics(codes, selections, groups):
    metrics, matches = [], []
    for period in PERIODS:
        for code in codes:
            for series, unit in SERIES.items():
                for scenario in SCENARIOS:
                    selection = selections.get((series, code, scenario), {})
                    for horizon in range(1, PROTOCOL["horizon"] + 1):
                        pairs = groups.get((period, series, code, scenario, horizon), [])
                        identity = dict(periodo=period, codigo=code, moneda=series, unidad=unit, escenario=scenario,
                                        horizonte=horizon, modelo=selection.get("model", ""),
                                        seleccion=selection.get("selection_status", ""),
                                        ultimo_objetivo_seleccion=selection.get("last_target", ""))
                        metrics.append(dict(**identity, **calculate_metrics(pairs)))
                        matches.extend(dict(**identity, **pair) for pair in pairs)
    return metrics, matches


def audit_vintages(manifest, legacy_raw, retained_raw):
    receipts = {s["last_report_date"]: s["sha256"] for s in manifest["snapshots"]}
    changes, _ = compare_raw(verified_bytes(retained_raw, receipts[SEPTEMBER]),
                             verified_bytes(legacy_raw, receipts[AUGUST]))
    vehicle = [r for r in changes if r["line"] == "Vehículos Automotores"]
    old_target_changes = {r["change_type"] for r in vehicle if r["report_date"] <= AUGUST}
    counts = Counter(r["change_type"] for r in changes)
    return vehicle, dict(
        sha256_oct03=receipts[AUGUST], sha256_noviembre=receipts[SEPTEMBER],
        cambios_globales=dict(counts), cambios_autos_previos_septiembre=sorted(old_target_changes),
        filas_autos_nuevas_septiembre=sum(r["change_type"] == "NEW_REPORTING_PERIOD_RECORD" for r in vehicle),
    )


def trailing_stats(amounts, series, code, target, actual):
    values = [amounts.get((series, code, add_months(target, -i))) for i in range(24, 0, -1)]
    available = [value for value in values if value is not None]
    center = median(available) if available else None
    mad = median(abs(v - center) for v in available) if available else None
    robust = Decimal("0.67448975") * (actual - center) / mad if actual is not None and len(available) >= 12 and mad else None
    old = [v for v in values[:12] if v is not None]
    recent = [v for v in values[12:] if v is not None]
    old_sd = pstdev(old) if len(old) >= 6 else None
    recent_sd = pstdev(recent) if len(recent) >= 6 else None
    return dict(
        meses_validos_previos_24=len(available), negativos_previos_24=sum(v < 0 for v in available),
        mediana_previos_24=round_amount(center), mad_previos_24=round_amount(mad),
        z_robusto=round_amount(robust), atipico_robusto="" if robust is None else abs(robust) >= Decimal("3.5"),
        n_12_anterior=len(old), n_12_reciente=len(recent),
        mediana_12_anterior=round_amount(median(old)) if len(old) >= 6 else None,
        mediana_12_reciente=round_amount(median(recent)) if len(recent) >= 6 else None,
        desviacion_12_anterior=round_amount(old_sd), desviacion_12_reciente=round_amount(recent_sd),
    )


def build_cases(amounts, panel, profiles, groups, vintages):
    backtest = index_report(read_rows(REPORT / "backtest_retrospectivo.csv"))
    originals = index_report(read_rows(REPORT / "pronosticos_por_aseguradora.csv")
                             + read_rows(REPORT / "pronosticos_mercado.csv"))
    archived = read_rows(REPORT / "comparacion_pronostico_observado.csv")
    markets = {r["report_date"]: r for r in read_rows(DATA / "market_monthly.csv")}
    cases = []
    for row in archived:
        month, code, series = (row[k] for k in ("mes_objetivo", "codigo", "moneda"))
        identity = (month, code, series)
        source = originals.get(identity, {}) if month == OCTOBER else backtest.get(identity, {})
        point = number(source.get("pronostico"))
        actual = amounts.get((series, code, month))
        if round_amount(point) != number(row["pronostico"]) or round_amount(actual) != number(row["observado"]):
            raise ValueError(f"El ejecutivo anterior no concilia con su fuente congelada: {identity}")
        cutoff = source.get("ultimo_mes_elegible_escenario", "")
        origin = source.get("origen_experimento", "")
        horizon = source.get("horizonte_desde_origen_experimento", "") if point is not None else ""
        reference_month = add_months(month, -12)
        ref = amounts.get((series, code, reference_month))
        ref_available = cutoff and reference_month <= cutoff
        paired = next((p for p in groups.get((PERIODS[1], series, code, "reporting_cutoff", int(horizon)), [])
                       if p["origen"] == origin and p["objetivo"] == month), None) if horizon else None
        comparable = row["estado_comparacion"] == "COMPARABLE"
        if code == MARKET:  # The same reporting cohorts are required across all three market values.
            observed_roster = row["cobertura_observada"]
            ref_row = markets[reference_month]
            sides = {"Nacional": ("national",), "Extranjera": ("foreign",), "Combinado": ("national", "foreign")}[series]
            reference_roster = ";".join(f"{side}:{c}" for side in sides
                                       for c in ref_row[f"{side}_contributing_codes"].split(";") if c)
            ref_available = ref_available and comparable and observed_roster == reference_roster
        else:
            ref_available = bool(paired) or (month == OCTOBER and ref_available)
        if not ref_available:
            ref = None
        if paired and round_amount(paired["pronostico"]) != round_amount(point):
            raise ValueError(f"El caso retrospectivo no coincide con el par histórico: {identity}")
        ref_delta, ref_abs, ref_percent = errors(ref, actual, comparable)
        point_delta, point_abs, _ = errors(point, actual, comparable)
        improvement = ref_abs - point_abs if ref_abs is not None and point_abs is not None else None
        if row["modelo"] == "seasonal_naive" and improvement is not None:
            improvement = Decimal("0")
        curr = panel.get((code, month), {})
        prev = panel.get((code, add_months(month, -1)), {})
        n, f = (amounts.get((kind, code, month)) for kind in ("Nacional", "Extranjera"))
        n_ref, f_ref = (amounts.get((kind, code, reference_month)) for kind in ("Nacional", "Extranjera"))
        negatives = [name for name, value in (("Nacional_objetivo", n), ("Extranjera_objetivo", f),
                      ("Nacional_anio_anterior", n_ref), ("Extranjera_anio_anterior", f_ref))
                     if value is not None and value < 0]
        prior = amounts.get((series, code, add_months(month, -1)))
        cases.append(dict(
            **row, corte_ajuste=cutoff, horizonte=horizon,
            pasos_desde_ajuste=source.get("horizonte", "") if point is not None else "",
            estado_fuente=source.get("estado_fuente_pronostico", ""), referencia_mes=reference_month,
            estado_referencia=("ELEGIBLE_MISMO_PAR" if ref is not None and actual is not None else
                               "PENDIENTE_OBSERVADO" if ref is not None else "SIN_REFERENCIA_COMPARABLE"),
            **amount_fields("referencia_anio_anterior", ref), **amount_fields("error_firmado_referencia", ref_delta),
            **amount_fields("error_abs_referencia", ref_abs), error_pct_referencia=ref_percent,
            **amount_fields("mejora_error_abs", improvement), **amount_fields("observado_mes_anterior", prior),
            **amount_fields("cambio_mes_anterior", actual - prior if actual is not None and prior is not None else None),
            **amount_fields("observado_nacional", n), **amount_fields("observado_extranjera", f),
            **amount_fields("referencia_nacional_publicada", n_ref), **amount_fields("referencia_extranjera_publicada", f_ref),
            **amount_fields("aporte_nacional_al_cambio_interanual", n - n_ref if n is not None and n_ref is not None else None),
            **amount_fields("aporte_extranjera_al_cambio_interanual", f - f_ref if f is not None and f_ref is not None else None),
            movimientos_negativos=";".join(negatives), origen_fila_referencia=paired["fila_referencia"] if paired else "",
            filas_nacional_cnbs=curr.get("national_source_rows", ""), filas_extranjera_cnbs=curr.get("foreign_source_rows", ""),
            filas_previas_nacional_cnbs=prev.get("national_source_rows", ""),
            filas_previas_extranjera_cnbs=prev.get("foreign_source_rows", ""),
            estado_revision=("PENDIENTE_DE_PUBLICACION_EN_RETENIDOS" if month == OCTOBER else
                "SIN_VINTAGE_PREVIO_DE_SEPTIEMBRE" if month == SEPTEMBER else
                "SIN_CAMBIOS_ENTRE_RETENIDOS" if not vintages["cambios_autos_previos_septiembre"] else "REVISAR_CAMBIOS"),
            perfil_extranjera=profiles.get(code, {}).get("perfil_extranjera", ""),
            **trailing_stats(amounts, series, code, month, actual),
        ))
    return cases


def contiguous_foreign_months(panel, code, cutoff):
    run = 0
    while panel.get((code, add_months(cutoff, -run)), {}).get("foreign_monthly"):
        run += 1
    return run


def executive_rows(panel, profiles, cases):
    by_case = {(r["mes_objetivo"], r["codigo"], r["moneda"]): r for r in cases}
    output = {}
    for date, label in MONTHS.items():
        rows = read_rows(REPORT / f"resumen_ejecutivo_{label}_2026.csv")
        market, *institutions = rows
        covered = []
        for row in institutions:
            code = row["codigo"]
            profile = profiles[code]
            forecast_case = by_case[date, code, "Nacional"]
            active = not (profile["estado_panel"] == "HISTORICAL_INACTIVE" and profile["ultimo_registro"] < date)
            national, foreign = (number(row[f"{c}_pronostico"]) for c in ("nacional", "extranjera"))
            # No retained source documents a National-only reporting scope for any reviewed code.
            status = coverage_policy(active=active, national=national, foreign=foreign)
            if bool(row["combinado_pronostico"]) != (status == "COMPLETE_BOTH_CURRENCIES"):
                raise ValueError(f"El total ejecutivo no coincide con su alcance elegible: {date}/{code}")
            if status == "COMPLETE_BOTH_CURRENCIES":
                covered.append(code)
            cutoff = forecast_case["corte_ajuste"] or (SEPTEMBER if date == OCTOBER else add_months(AUGUST, -1))
            run = contiguous_foreign_months(panel, code, cutoff)
            reason = profile["extranjera_justificacion"]
            if status == "PARTIAL_COVERAGE" and run and run < MIN_HISTORY:
                reason = (f"Reporta Extranjera. Solo {run} meses utilizables consecutivos al corte de ajuste {cutoff}. "
                          f"V3 exige {MIN_HISTORY} meses.")
            row.update(cobertura_validada=status, justificacion_cobertura=reason,
                       perfil_extranjera=profile["perfil_extranjera"], corte_cobertura=cutoff,
                       racha_extranjera_al_corte=run, codigos_sin_total_reportados="",
                       **{f"estado_pronostico_{kind.lower()}": by_case[date, code, kind]["estado_fuente"] for kind in SERIES})
        if len(covered) != int(market["instituciones_con_total_disponible"]):
            raise ValueError("La cobertura institucional no concilia con la fila Mercado")
        remaining = [r["codigo"] for r in institutions if r["cobertura_validada"] in (
            "PARTIAL_COVERAGE", "INSUFFICIENT_HISTORY")]
        market.update(cobertura_validada="MERCADO_REPORTADO_CNBS",
                      justificacion_cobertura="Pronóstico directo del universo CNBS por clase de moneda.",
                      perfil_extranjera="", corte_cobertura="", racha_extranjera_al_corte="",
                      codigos_sin_total_reportados=";".join(remaining),
                      **{f"estado_pronostico_{kind.lower()}": by_case[date, MARKET, kind]["estado_fuente"] for kind in SERIES})
        output[date] = rows
    return output


def budgeting_status(metrics):
    historical = {(r["codigo"], r["moneda"], r["escenario"], r["horizonte"]): r
                  for r in metrics if r["periodo"] == PERIODS[0]}
    rows = []
    for code, currency in sorted({(code, currency) for code, currency, _, _ in historical}):
        one = historical[code, currency, "reporting_cutoff", 1]
        two = historical[code, currency, "reporting_cutoff", 2]
        lag_one = historical[code, currency, "lag_aware", 1]
        lag_two = historical[code, currency, "lag_aware", 2]
        enough = min(one["objetivos_unicos"], two["objetivos_unicos"]) >= 12
        if not enough:
            conclusion = "EVIDENCIA_INSUFICIENTE"
        elif one["modelo"] == "seasonal_naive":
            conclusion = "REFERENCIA_ESTACIONAL_EVALUADA"
        elif min(one["mejora_mae"], two["mejora_mae"]) > 0:
            conclusion = "MODELO_MEJORA_EN_H1_Y_H2"
        else:
            conclusion = "CONTRASTAR_CON_REFERENCIA"
        rows.append(dict(codigo=code, moneda=currency, modelo=one["modelo"], recomendacion_exploratoria=conclusion,
                         n_h1=one["objetivos_unicos"], n_h2=two["objetivos_unicos"],
                         mejora_h1=one["mejora_mae"], mejora_h2=two["mejora_mae"],
                         n_h1_lag=lag_one["objetivos_unicos"], n_h2_lag=lag_two["objetivos_unicos"],
                         modelo_lag=lag_one["modelo"], mejora_h1_lag=lag_one["mejora_mae"],
                         mejora_h2_lag=lag_two["mejora_mae"]))
    return rows


def markdown_table(headers, rows):
    return ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |",
            *["| " + " | ".join(str(value).replace("|", "\\|") for value in row) + " |" for row in rows], ""]


def amount_text(value, absent="—"):
    return display(number(value) if isinstance(value, str) else value, absent)


def model_text(value):
    return MODELS.get(value, value) if value else "—"


def render_report(profiles, executive, cases, metrics, budgeting, vintages):
    report = [
        "# Fase 6 · Validación de pronósticos por aseguradora", "",
        "Siniestros mensuales de Vehículos Automotores en el panel publicado por la CNBS. Agosto y septiembre son "
        "backtests V3 con origen simulado en julio de 2026. Octubre es la estimación original V3 congelada "
        "el 18 de noviembre, después del cierre de octubre y con insumos hasta septiembre. La última observación "
        "retenida corresponde al 30 de septiembre de 2026. Se mantiene el escenario ejecutivo `reporting_cutoff`.", "",
        "## Pronóstico mensual y mercado", "",
        "Nacional en HNL, Extranjera en la unidad publicada y Combinado en `PROVISIONAL_HNL_EQUIVALENT`. "
        "Los CSV incluyen importes a centavos y en millones de la unidad indicada. Se conserva el signo de los "
        "movimientos contables. El porcentaje es el error absoluto dividido por el absoluto observado, si es distinto de cero.", "",
    ]
    for date, rows in executive.items():
        month = MONTHS[date]
        market = rows[0]
        timing = market["combinado_categoria_temporal"]
        report += [f"### {month.capitalize()} de 2026", "",
                   f"**{timing}**. Directo de mercado menos suma de las "
                   f"**{market['instituciones_con_total_disponible']}** instituciones con total "
                   f"(**{amount_text(market['suma_instituciones_con_total'])}**) "
                   f"da **{amount_text(market['mercado_directo_menos_suma_instituciones'])}**. "
                   f"Universo reportado de referencia con {market['instituciones_reportadas_nacional']} contribuyentes "
                   f"Nacional y {market['instituciones_reportadas_extranjera']} Extranjera. "
                   f"Códigos del panel sin total completo: {market['codigos_sin_total_reportados'].replace(';', ', ')}. "
                   "Las estimaciones directa e individuales se producen por separado.", ""]
        table_rows = []
        for row in rows:
            model = row["combinado_modelo"] or row["nacional_modelo"]
            when = timing if row["nacional_pronostico"] or row["extranjera_pronostico"] else "Sin pronóstico"
            absent = "Pendiente" if date == OCTOBER else "—"
            table_rows.append((
                f"{row['codigo']} · {row['aseguradora']}", amount_text(row["nacional_pronostico"]),
                amount_text(row["extranjera_pronostico"]), amount_text(row["combinado_pronostico"]),
                amount_text(row["combinado_observado"], absent), amount_text(row["combinado_diferencia_absoluta"], absent),
                amount_text(row["combinado_error_porcentual"], absent),
                model_text(model) + (" (Nac.)" if model and not row["combinado_modelo"] else ""),
                STATUSES[row["cobertura_validada"]], when, row["justificacion_cobertura"],
            ))
        report += markdown_table(("Aseguradora", "Nacional", "Extranjera", "Total elegible", "Observado combinado",
                                  "Error absoluto", "Error %", "Modelo", "Cobertura", "Tipo", "Justificación"), table_rows)
        report += [f"[CSV mensual con las tres series](resumen_ejecutivo_{month}_2026.csv)", ""]
    report += [
        "## Cobertura y política", "",
        "La auditoría contiene 105 meses por código, de enero de 2018 a septiembre de 2026. Una fila publicada "
        "puede ser utilizable, negativa o bloqueada. Los meses sin fila se conservan vacíos, incluso dentro "
        "de una secuencia de reportes. El código histórico se identifica por su trayectoria en este panel.", "",
        "- `COMPLETE_BOTH_CURRENCIES` exige dos pronósticos elegibles. El total recomendado usa el combinado directo V3 "
        "de una serie pareada. Para estas cinco aseguradoras también se publica la suma de componentes como contraste, "
        "con una estimación independiente por clase.",
        "- `NATIONAL_ONLY_CONFIRMED` exige documentación verificable de la CNBS o de la institución que delimite el alcance "
        "publicado de Vehículos Automotores a Nacional para el código, fechas y clase examinados. El expediente retenido "
        "carece de esa documentación para los seis casos parciales.",
        "- `PARTIAL_COVERAGE` conserva un componente elegible cuando falta otro. El combinado permanece vacío.",
        "- `INSUFFICIENT_HISTORY` identifica una institución activa sin componentes elegibles para el horizonte. V3 exige "
        "48 meses utilizables consecutivos hasta el corte indicado. Una falla de modelo o un insumo bloqueado se documenta "
        "por separado en el estado de la fuente.",
        "- `HISTORICAL_INACTIVE` identifica un código histórico sin registros en los períodos analizados. 0616 termina "
        "en septiembre de 2019. 0618 empieza en octubre de 2019 y conserva su propia serie.", "",
    ]
    report += markdown_table(("Código", "Aseguradora", "Perfil Extranjera", "Extr. reportados / utilizables",
                             "Bloqueados", "Meses de brecha interna", "Tramo utilizable al corte"),
                            [(c, p["aseguradora"], p["perfil_extranjera"], f"{p['extranjera_reported_months']} / {p['extranjera_usable_months']}",
                              p["extranjera_blocked_months"], p["extranjera_internal_missing_dates"] or "—",
                              p["extranjera_contiguous_usable_through_latest_month"]) for c, p in profiles.items()])
    report += [
        "Los cinco totales elegibles corresponden a **0604, 0608, 0609, 0613 y 0618**. "
        "**0606 Continental** y **0615 Lafise** son candidatos a un total de ambas clases si en el futuro reúnen "
        "historia consecutiva elegible y superan la validación histórica. Su tramo actual es de 30 y 29 meses, "
        "respectivamente. **0601, 0603, 0612 y 0617** podrían calificar como Nacional confirmado si se aporta "
        "una delimitación documentada del alcance. Los seis siguen parciales al corte retenido.", "",
        "[Cobertura por código](cobertura_institucional.csv) · [Auditoría mensual de cobertura](cobertura_mensual_2018_2026.csv) · "
        "[Filas originales CNBS y derivación de movimientos](../../v3/data/source_monthly_audit.csv)", "",
        "## Diagnóstico de agosto y septiembre", "",
        "El signo del error es pronóstico menos observado. La referencia se toma del mismo mes de 2025 dentro del corte "
        "elegible. Las columnas de variación detallan observado 2026 menos 2025 por clase.", "",
    ]
    focus = [r for c in FOCUS for r in cases if r["codigo"] == c and r["moneda"] == "Combinado" and r["mes_objetivo"] != OCTOBER]
    report += markdown_table(("Código", "Mes", "Seleccionado", "Observado", "Error firmado", "Error absoluto",
                              "Referencia anual", "Δ Nacional interanual", "Δ Extranjera interanual", "Z robusto"),
                             [(r["codigo"], MONTHS[r["mes_objetivo"]], model_text(r["modelo"]), amount_text(r["observado"]),
                               amount_text(r["diferencia"]), amount_text(r["diferencia_absoluta"]),
                               amount_text(r["referencia_anio_anterior"]), amount_text(r["aporte_nacional_al_cambio_interanual"]),
                               amount_text(r["aporte_extranjera_al_cambio_interanual"]), amount_text(r["z_robusto"])) for r in focus])
    national_cases = [r for r in cases if r["moneda"] == "Nacional" and r["codigo"] in profiles and r["mes_objetivo"] != OCTOBER]
    report += ["### Nacional · auditoría de todos los códigos", ""]
    report += markdown_table(("Código", "Mes", "Modelo", "Pronóstico", "Observado", "Error firmado",
                              "Error absoluto", "Referencia", "Mejora vs. referencia", "Z robusto"),
                             [(r["codigo"], MONTHS[r["mes_objetivo"]], model_text(r["modelo"]), amount_text(r["pronostico"]),
                               amount_text(r["observado"]), amount_text(r["diferencia"]), amount_text(r["diferencia_absoluta"]),
                               amount_text(r["referencia_anio_anterior"]), amount_text(r["mejora_error_abs"]),
                               amount_text(r["z_robusto"])) for r in national_cases])
    report += [
        f"Las dos vintages CNBS distintas retenidas incluyen {vintages['filas_autos_nuevas_septiembre']} filas nuevas de "
        "Vehículos Automotores en septiembre. El comparador de claves y saldos encontró "
        f"{len(vintages['cambios_autos_previos_septiembre'])} tipos de cambio para los meses hasta agosto. "
        "Julio y agosto coinciden entre las vintages. Para septiembre solo hay una versión de los importes entre las "
        "vintages distintas disponibles. Los archivos permiten identificar cambios de importes y limitan cualquier "
        "atribución de revisiones anteriores, causas operativas o cambios persistentes.", "",
        "El diagnóstico compara la mediana y la desviación estándar poblacional de dos ventanas previas de 12 meses "
        "con al menos seis valores cada una. El Z robusto usa mediana y MAD de hasta 24 meses previos, con al menos "
        "12 valores y MAD positiva. Se marca como atípico `|Z| ≥ 3.5`. Estas son comparaciones descriptivas, "
        "sin inferencia causal ni selección de modelos.", "",
        "[Casos mensuales con horizontes, origen, referencia, negativos y filas fuente](diagnostico_mensual.csv) · "
        "[Cambios entre vintages CNBS](vintages_autos.csv)", "",
        "## Desempeño presupuestario por horizonte", "",
        "El conjunto histórico usa únicamente filas de evaluación V3 con objetivo entre abril de 2025 y julio de 2026. "
        "Agosto y septiembre se publican en un bloque aparte. Cada comparación exige igualdad de institución, serie, "
        "escenario, origen, objetivo, horizonte y corte de ajuste, y exige que el valor del mismo mes del año anterior "
        "esté disponible dentro del corte. La elección congelada se hizo en el bloque de desarrollo o aplicó el fallback "
        "predefinido. La auditoría conserva la selección y sus fechas. La disponibilidad por origen es simulada a partir "
        "del snapshot retenido. Las vintages disponibles no permiten reconstruir la fecha de primera publicación de cada fila.", "",
        "El MAE y el sesgo usan pares idénticos. La mejora es MAE de Seasonal Naive menos MAE del seleccionado. "
        "El WAPE usa la suma de valores absolutos observados y un denominador mínimo de 0.01. Las victorias "
        "son pares con menor error absoluto sobre todos los pares, incluidos empates. Se considera empate una diferencia "
        "menor o igual a 0.0000001 en la unidad de origen. Los horizontes corresponden a meses "
        "desde el origen simulado. El rezago simulado y los pasos efectivos desde el ajuste figuran por separado en el CSV.", "",
        "[Métricas por clase, horizonte, período y escenario](metricas_historicas.csv) · "
        "[Pares y filas fuente](pares_historicos.csv) · "
        "[Selección congelada V3](../../v3/models/results/september-2026/model_selection.csv)", "",
    ]
    short = {(r["codigo"], r["moneda"], r["horizonte"]): r for r in metrics
             if r["periodo"] == PERIODS[0] and r["escenario"] == "reporting_cutoff"}
    wins_rows = []
    for b in budgeting:
        code, currency = b["codigo"], b["moneda"]
        entries = [short[code, currency, h] for h in range(1, 8)]
        if not any(r["pares"] for r in entries):
            continue
        improved = ", ".join(str(r["horizonte"]) for r in entries if r["mejora_mae"] is not None and r["mejora_mae"] > 0)
        wins_rows.append((code, currency, model_text(b["modelo"]), b["n_h1"], b["n_h2"],
                          amount_text(b["mejora_h1"]), amount_text(b["mejora_h2"]), improved or "—",
                          b["recomendacion_exploratoria"]))
    report += markdown_table(("Código", "Serie", "Modelo", "n h1", "n h2", "Mejora MAE h1", "Mejora MAE h2",
                              "Horizontes con mejora", "Lectura exploratoria"), wins_rows)
    strategy = []
    for date, rows in executive.items():
        for row in rows[1:]:
            direct = number(row["combinado_directo"])
            parts = number(row["suma_componentes"])
            if direct is None or parts is None:
                continue
            strategy.append((row["codigo"], MONTHS[date], amount_text(row["nacional_pronostico"]),
                             amount_text(direct), amount_text(parts), amount_text(direct - parts)))
    report += [
        "El criterio exploratorio exige 12 meses objetivo distintos en cada horizonte corto h1 y h2. Si el seleccionado "
        "es Seasonal Naive, se presenta como referencia evaluada. Si otro modelo mejora en ambos horizontes, puede "
        "mostrarse el modelo junto con la referencia. Con resultados mixtos o peores se recomienda contrastar y "
        "conservar la referencia como ancla. El filtro es descriptivo, sensible al escenario y a muestras superpuestas "
        "en horizontes largos. No estima significancia ni aptitud para compromisos presupuestarios.", "",
        "[Elegibilidad presupuestaria exploratoria y sensibilidad al rezago](presupuesto_exploratorio.csv)", "",
        "## Contraste de procedimientos para el combinado", "",
        "En las filas con cobertura completa, el directo estima el historial pareado y la suma usa "
        "los pronósticos separados. La columna Nacional conserva su alcance específico. El contraste presenta "
        "el efecto de la estrategia sin cambiar el método por su resultado en estos dos casos.", "",
    ]
    report += markdown_table(("Código", "Mes", "Nacional", "Directo combinado", "Suma de componentes",
                              "Directo menos suma"), strategy)
    report += [
        "## Lectura para la Cámara de Aseguradoras", "",
        "[Interpretación de los errores, alcance presupuestario y límites](interpretacion.md)", "",
        "El manifiesto de la Fase 6 conserva los hashes de insumos y entregables. La auditoría del reporte anterior "
        "y los artefactos de V1/V2/V3 se verifican antes de generar resultados. La generación es local y no ejecuta ajustes.", "",
        "[Manifiesto de Fase 6](manifest.json) · [Auditoría anterior](../august-october-2026/manifest.json) · "
        "[Instrucciones de reproducción](README.md)", "",
    ]
    return "\n".join(report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--legacy-raw", type=Path, default=ROOT.parent / (
        "o-Actuarial-Signal-Radar/.local/forecasting/monitoring/snapshots/retained-2026-10-03/raw.csv"))
    parser.add_argument("--retained-raw", type=Path)
    args = parser.parse_args()

    manifest = verify_frozen()
    latest = json.loads((DATA / "provenance.json").read_bytes())["sources"][0]["sha256"]
    retained = args.retained_raw or ROOT / ".local/forecast-v3-monitoring/snapshots" / latest / "siniestros.csv"
    revisions, vintages = audit_vintages(manifest, args.legacy_raw, retained)
    panel, monthly, profiles = build_coverage()
    amounts = keyed_panel()
    selections, groups = matched_history(amounts)
    metrics, pairs = build_metrics(profiles, selections, groups)
    cases = build_cases(amounts, panel, profiles, groups, vintages)
    monthly_executive = executive_rows(panel, profiles, cases)
    budget = budgeting_status(metrics)
    outputs = {
        "cobertura_institucional.csv": list(profiles.values()), "cobertura_mensual_2018_2026.csv": monthly,
        "metricas_historicas.csv": metrics, "pares_historicos.csv": pairs, "diagnostico_mensual.csv": cases,
        "presupuesto_exploratorio.csv": budget, "vintages_autos.csv": revisions,
        **{f"resumen_ejecutivo_{MONTHS[date]}_2026.csv": rows for date, rows in monthly_executive.items()},
    }
    report = render_report(profiles, monthly_executive, cases, metrics, budget, vintages)
    args.output.mkdir(parents=True, exist_ok=True)
    for name, rows in outputs.items():
        write_csv(args.output / name, rows)
    (args.output / "reporte_fase_6.md").write_text(report, encoding="utf-8")
    supporting_docs = ("README.md", "interpretacion.md")
    for name in supporting_docs:
        (args.output / name).write_bytes((OUTPUT / name).read_bytes())

    def sha(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    phase6 = dict(
        periodo_cobertura=[FIRST, SEPTEMBER], escenario_ejecutivo="reporting_cutoff",
        minima_historia_v3=MIN_HISTORY, minimo_objetivos_por_horizonte_corto=12, vintages=vintages,
        insumos_sha256={str(p.relative_to(ROOT)): sha(p) for p in (
            REPORT / "manifest.json", FROZEN / "manifest.json", DATA / "provenance.json", Path(__file__).resolve(),
            REPORT / "consolidate.py", REPORT / "comparacion_pronostico_observado.csv",
            *(REPORT / f"resumen_ejecutivo_{label}_2026.csv" for label in MONTHS.values()),
        )},
        filas={name: len(rows) for name, rows in outputs.items()},
        entregables_sha256={name: sha(args.output / name) for name in (*outputs, "reporte_fase_6.md", *supporting_docs)},
    )
    (args.output / "manifest.json").write_text(json.dumps(phase6, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
