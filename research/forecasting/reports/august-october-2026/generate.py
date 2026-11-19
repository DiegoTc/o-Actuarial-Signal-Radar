"""Rebuild the report from frozen artifacts and retained receipts, without network or fitting."""
import argparse
import csv
import hashlib
import json
import subprocess
from collections import Counter
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

from research.forecasting.audit import add_months
from research.forecasting.v3.models.inputs import KINDS, SCENARIOS, UNITS, availability_date, eligible_end, records
from research.forecasting.v3.series import detail_rows, exact_sum, institution_rows, market_rows
from research.forecasting.v3.sources import read_snapshot

ROOT = Path(__file__).resolve().parents[4]
V1 = "research/forecasting/results/2026-10-18-v1"
V2 = "research/forecasting/robustness/results/2026-10-18-v2"
V3 = "research/forecasting/v3/models/results/september-2026"
DATA = "research/forecasting/v3/data"
MONITOR = "research/forecasting/monitoring/results/2026-10-18-retained-oct03-r2"
REGISTRY = "research/forecasting/monitoring/snapshots/retained-2026-10-03.json"
POLICY = "config/cnbs_semantics.json"
BASE = "216d029"
JULY = "2026-07-31"
TARGETS = ("2026-08-31", "2026-09-30", "2026-10-31")
MARKET = "MERCADO"
A = "A_ORIGINAL_VERIFICABLE"
B = "B_RETROSPECTIVO"
C = "C_NO_DISPONIBLE"
ZONE = ZoneInfo("America/Tegucigalpa")
ABSENT = "NO DISPONIBLE"
MODELS = dict(trend_seasonality="Tendencia + estacionalidad", seasonal_naive="Mismo mes del año anterior",
              holt_winters="Holt-Winters amortiguado", sarima="SARIMA")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def json_in(path):
    return json.loads(path.read_bytes())


def csv_in(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def indexed(rows, *keys):
    result = {}
    for row in rows:
        key = tuple(row[k] for k in keys)
        require(key not in result, f"Duplicated identity {key}")
        result[key] = row
    return result


def anchored(relative):
    revision = subprocess.check_output(["git", "show", f"{BASE}:{relative}"], cwd=ROOT)
    path = ROOT / relative
    require(path.read_bytes() == revision, f"Frozen source differs from {BASE}: {relative}")
    return digest(path)


def release(directory, manifest_name, hash_key):
    relative = f"{directory}/{manifest_name}"
    verified = {relative: anchored(relative)}
    manifest = json_in(ROOT / relative)
    for filename, checksum in manifest[hash_key].items():
        name = f"{directory}/{filename}"
        require(digest(ROOT / name) == checksum, f"Incorrect frozen hash {name}")
        verified[name] = checksum
    return manifest, verified


def dec(value):
    return Decimal(value) if value not in ("", None) else None


def round2(value):
    return value.quantize(Decimal(".01"), rounding=ROUND_HALF_UP) if value is not None else None


def months_between(origin, target):
    return (int(target[:4]) - int(origin[:4])) * 12 + int(target[5:7]) - int(origin[5:7])


def snapshot(raw, receipt, metadata, policy):
    prepared, info = read_snapshot(raw, receipt, metadata)
    info.setdefault("snapshot_id", raw.parent.name)
    details = detail_rows(prepared, policy)
    institutions = institution_rows(details, info["snapshot_id"])
    markets = market_rows(institutions, info["first_report_date"], info["last_report_date"], info["snapshot_id"])
    summary = {k: info[k] for k in ("snapshot_id", "sha256", "source_url", "download_timestamp",
                                    "last_report_date", "october_2026_rows", "rows")}
    summary.update(receipt_sha256=digest(receipt), metadata_sha256=digest(metadata),
                   retained_files=[str(raw.relative_to(ROOT.parent)), str(receipt.relative_to(ROOT.parent)),
                                   str(metadata.relative_to(ROOT.parent))])
    return indexed(institutions, "report_date", "institution_code"), indexed(markets, "report_date"), summary


def scope(row, kind):
    fields = {"Nacional": ("national",), "Extranjera": ("foreign",), "Combinado": ("national", "foreign")}[kind]
    return ";".join(f"{field}:{code}" for field in fields
                    for code in row.get(f"{field}_contributing_codes", "").split(";") if code)


def observed_from_raw(row, kind, is_market):
    fields = {"Nacional": ("national",), "Extranjera": ("foreign",), "Combinado": ("national", "foreign")}[kind]
    for field in fields:
        if is_market and (not row[f"{field}_reported_codes"]
                          or row[f"{field}_blocked_codes"] or row[f"{field}_missing_since_prior_month"]):
            return None
    values = [row[f"{field}_monthly"] for field in fields]
    return exact_sum(values) if all(v is not None for v in values) else None


def errors(point, actual, comparable=True):
    if point is None or actual is None or not comparable:
        return None, None, None
    delta = point - actual
    percentage = (100 * abs(delta) / abs(actual)).quantize(Decimal(".000001"), rounding=ROUND_HALF_UP) if actual else None
    return delta, abs(delta), percentage


def classify(target, execution, data_cutoff, backtest, point):
    if point is None:
        return C, "SIN_PUNTO_EN_ARTEFACTO"
    if backtest:
        return B, "BACKTEST_CON_ORIGEN_SIMULADO"
    if target <= data_cutoff:
        return B, "OBJETIVO_EN_SNAPSHOT_DE_ENTRADA_EXCLUIDO_DEL_AJUSTE"
    local_day = execution.astimezone(ZONE).date().isoformat()
    if local_day < target:
        return A, "GENERADO_ANTES_DEL_CIERRE"
    return A, "GENERADO_POSCIERRE_SIN_OBJETIVO_EN_SNAPSHOT"


def provenance(row, *, version, source, line, snapshot, cutoff, market=False, backtest=False, primary=False):
    if version == "V1":
        series, code, name = "Nacional", MARKET, "Mercado reportado CNBS"
        origin, end, target = (row[k] for k in ("origin_report_cutoff", "training_cutoff", "report_date"))
        point, scenario, execution = row["point_forecast_HNL"], row["timing"], row["execution_utc"]
        decision, h_decision, h_training = (row[k] for k in
            ("information_set_date", "forecast_horizon", "horizon_from_last_training_month"))
        require(end == (origin if scenario == "reporting_cutoff" else eligible_end(origin, scenario)),
                "V1 cutoff or lag differs from expected")
        details = "AVAILABLE"
    else:
        series, code, name = (row[k] for k in ("series", "code", "institution_name"))
        origin, end, target = (row[k] for k in ("origin", "latest_allowed_observation", "target"))
        point, scenario, execution = row["point"], row["scenario"], row["actual_execution_local"]
        decision, h_decision, h_training = (row[k] for k in ("simulated_decision_date", "horizon", "steps_from_training"))
        require(row["snapshot_id"] == snapshot and end == eligible_end(origin, scenario), "V3 snapshot or cutoff mismatch")
        details = row.get("forecast_status", row.get("actual_status", ""))
        if point and not backtest:
            require(not row["actual"], "Forecast from after the cutoff already has an observation")
    if point:
        require(end < target and origin < target and end <= cutoff and bool(row["model"]),
                f"Point forecast uses an invalid information set: {version}/{code}/{series}/{target}")
        require(int(h_training) == months_between(end, target) and int(h_decision) == months_between(origin, target),
                "Forecast horizon does not match calendar dates")
        if scenario == "lag_aware":
            require(availability_date(end) <= origin, "Observation not yet eligible under simulated lag")
    classification, temporal = classify(target, datetime.fromisoformat(execution), cutoff, backtest, dec(point))
    return dict(version=version, aseguradora=name, codigo=code, mes_objetivo=target, moneda=series, unidad=UNITS[series],
                escenario=scenario, modelo=row["model"], pronostico=dec(point), categoria=classification,
                temporalidad=temporal, origen_experimento=origin, origen=end if point else None,
                ultimo_mes_elegible_escenario=end, horizonte=h_training if point else None,
                horizonte_desde_origen_experimento=h_decision if point else None, fecha_informacion_simulada=decision,
                ejecucion=execution, snapshot_entrenamiento=snapshot, ultimo_mes_snapshot_entrenamiento=cutoff,
                objetivo_en_snapshot=target <= cutoff, objetivo_excluido_del_ajuste=bool(point),
                alcance_pronostico=row.get("forecast_scope", "CNBS_REPORTING_ROSTER" if market else "INSTITUTION"),
                cohorte_pronostico=row.get("roster", ""),
                estado_fuente_pronostico=details, fuente_pronostico=source, fila_csv_pronostico=line,
                principal=primary)


def forecast_key(row):
    return tuple(row[k] for k in ("version", "escenario", "codigo", "moneda", "mes_objetivo"))


def write_csv(path, values):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for row in values for k in row)), lineterminator="\n")
        writer.writeheader()
        writer.writerows({k:format(v, "f") if isinstance(v, Decimal) else v for k,v in row.items()} for row in values)


def build(output):
    require(not output.exists(), f"Output already exists: {output}")
    v1, hashes = release(V1, "manifest.json", "artifact_sha256")
    v2, files = release(V2, "manifest.json", "artifact_sha256")
    hashes.update(files)
    v3, files = release(V3, "manifest.json", "output_sha256")
    hashes.update(files)
    monitoring, files = release(MONITOR, "manifest.json", "artifact_sha256")
    hashes.update(files)
    phase1, files = release(DATA, "provenance.json", "output_sha256")
    hashes.update(files)
    for relative in (REGISTRY, POLICY, "research/forecasting/models.py", "research/forecasting/experiment.py",
                     "research/forecasting/v3/models/fit.py", "research/forecasting/v3/models/inputs.py",
                     "research/forecasting/v3/models/run.py"):
        hashes[relative] = anchored(relative)
    require(v2["v1_manifest_sha256"] == hashes[V1 + "/manifest.json"]
            and v3["phase1_provenance_sha256"] == hashes[DATA + "/provenance.json"]
            and v1["research_source_sha256"]["research/forecasting/models.py"] == hashes["research/forecasting/models.py"]
            and v3["model_source_sha256"]["research/forecasting/v3/models/fit.py"] == hashes["research/forecasting/v3/models/fit.py"],
            "Upstream chain of provenance changed")
    require(not any(r.get(key) in TARGETS for name in v2["artifact_sha256"] if name.endswith(".csv")
                    for r in csv_in(ROOT / V2 / name) for key in ("report_date", "target")),
            "V2 already has predictions for this report window")
    for filename in ("seven_month_forecast.csv", "all_model_forecasts.csv"):
        require(hashes[V1 + "/" + filename] == monitoring["frozen_reference_sha256"][V1 + "/" + filename],
                "Legacy evaluator does not reference this V1 archive")

    policy = json_in(ROOT / POLICY)
    baseline = json_in(ROOT / REGISTRY)
    central = ROOT.parent / "o-Actuarial-Signal-Radar"
    legacy_dir = central / ".local/forecasting/monitoring/snapshots"
    monitoring_dir = ROOT / ".local/forecast-v3-monitoring"
    current_dir = monitoring_dir / "snapshots" / phase1["sources"][0]["sha256"]
    _, old_mkt, old_info = snapshot(*(legacy_dir / "retained-2026-10-03" / name
                                           for name in ("raw.csv", "source_receipt.json", "dataset_metadata.json")), policy)
    ins, mkt, info = snapshot(*(current_dir / name for name in ("siniestros.csv", "receipt.json", "dataset.metadata.json")),
                               policy)
    require(old_info["sha256"] == baseline["raw_sha256"] == json_in(ROOT / V1 / "source_provenance.json")
            ["source_snapshot"]["siniestros"]["sha256"], "Mismatch in original V1 raw snapshot")
    require(info["sha256"] == v3["phase1_snapshot"]["sha256"] == phase1["sources"][0]["sha256"],
            "Mismatch in V3 raw snapshot")
    audited = [old_info, info]
    for directory in (legacy_dir / "cnbs-2026-09-observed", legacy_dir / "cnbs-2026-10-23-august-check"):
        _, _, evidence = snapshot(*(directory / name for name in ("raw.csv", "source_receipt.json", "dataset_metadata.json")), policy)
        require(evidence["sha256"] in {old_info["sha256"], info["sha256"]}, "Additional vintage needs review")
        audited.append(evidence)
    live_monitoring = ROOT.parent / "o-Actuarial-Signal-Radar-v3-monitoring" / ".local/forecast-v3-monitoring"
    state_path = live_monitoring / "state.json"
    state = json_in(state_path)
    last = state["latest"]
    check = live_monitoring / "checks" / last["check_id"]
    _, _, latest = snapshot(current_dir / "siniestros.csv", check / "receipt.json",
                            check / "dataset.metadata.json", policy)
    audited.append(latest)
    require(latest["download_timestamp"] == last["date"] and latest["snapshot_id"] == last["check_id"],
            "Latest retained check does not match its receipt")
    for archive in (central / "data/raw/cnbs/snapshots", monitoring_dir / "snapshots", live_monitoring / "snapshots"):
        require(all(digest(raw) in {old_info["sha256"], info["sha256"]} for raw in archive.glob("*/siniestros.csv")),
                f"Additional snapshot requires review: {archive}")
    require(last["last_official"] == info["last_report_date"] and last["snapshot_sha256"] == info["sha256"]
            and all(not s["october_2026_rows"] for s in audited),
            "New or revised publication detected. Review retained observations before reporting")
    require(old_info["last_report_date"] == TARGETS[0] and info["last_report_date"] == TARGETS[1],
            "Reporting cutoff changed")
    panel, names, _, _, _ = records()
    codes = sorted(names)
    check_months = (*TARGETS[:2], *(add_months(t, -12) for t in TARGETS))
    for target in check_months:
        row = mkt[(target,)]
        for kind in KINDS:
            amount = observed_from_raw(row, kind, True)
            require(amount == panel[kind][MARKET].get(target), f"Market reconstruction differs: {kind} {target}")
            for code in codes:
                leaf = ins.get((target, code))
                require((observed_from_raw(leaf, kind, False) if leaf else None) == panel[kind][code].get(target),
                        f"Institution reconstruction differs: {kind} {code} {target}")
        for field in ("national", "foreign"):
            group = {c for c in codes if (target, c) in ins and ins[target, c][f"{field}_monthly"] is not None}
            require(group == set(row[f"{field}_contributing_codes"].split(";"))
                    and row[f"{field}_monthly"] == exact_sum(ins[target, c][f"{field}_monthly"] for c in group),
                    f"Reported total or roster differs: {target} {field}")
    require([round2(panel[k][MARKET][TARGETS[1]]) for k in KINDS] ==
            list(map(Decimal, ("154462843.97", "14265140.62", "168727984.59"))),
            "September benchmark failed. No report generated")
    require(round2(old_mkt[TARGETS[0],]["national_monthly"]) == round2(panel["Nacional"][MARKET][TARGETS[0]]),
            "Legacy August actual differs across snapshots")
    require(all(panel[k][MARKET].get(TARGETS[2]) is None for k in KINDS), "Unexpected October outcome")

    all_points, secondary = [], []
    for line, row in enumerate(csv_in(ROOT / V1 / "all_model_forecasts.csv"), 2):
        if row["report_date"] not in TARGETS:
            continue
        require(row["execution_utc"] == v1["execution_started_utc"], "V1 run dates differ")
        point = provenance(row, version="V1", source=V1 + "/all_model_forecasts.csv", line=line,
                           snapshot=baseline["snapshot_id"], cutoff=old_info["last_report_date"],
                           market=True, primary=row["model"] == v1["selected_model"])
        point["cohorte_pronostico"] = scope(old_mkt[point["origen"],], "Nacional")
        if point["modelo"] == "seasonal_naive":
            prior = add_months(row["report_date"], -12)
            require(round2(point["pronostico"]) == round2(old_mkt[prior,]["national_monthly"])
                    == round2(panel["Nacional"][MARKET][prior]), "Frozen Seasonal Naive does not match retained reference")
        all_points.append(point)
    original_v1 = indexed((r for r in all_points if r["principal"]), "mes_objetivo", "escenario")
    for row in csv_in(ROOT / V1 / "seven_month_forecast.csv"):
        if row["report_date"] in TARGETS:
            require(dec(row["point_forecast_HNL"]) == original_v1[row["report_date"], row["timing"]]["pronostico"],
                    "V1 selected file does not match all-model file")
    require(len({(*forecast_key(row), row["modelo"]) for row in all_points}) == len(all_points) == 24,
            "Duplicate or incomplete V1 forecast inventory")
    selectors = indexed((r for r in csv_in(ROOT / V3 / "model_selection.csv") if r["selected"] == "True"),
                        "series", "code", "scenario")
    for name in ("direct_market_forecasts.csv", "forecasts_by_institution.csv", "backtest_predictions.csv"):
        backtest = name == "backtest_predictions.csv"
        for line, row in enumerate(csv_in(ROOT / V3 / name), 2):
            if row["target"] not in TARGETS:
                continue
            selection = selectors[row["series"], row["code"], row["scenario"]]
            if backtest and (row["origin"] != JULY or row["model"] != selection["model"]):
                continue
            require(row["actual_execution_local"] == v3["execution_local"], "V3 run dates differ")
            require(not row["point"] or row["model"] == selection["model"], "Unexpected V3 selected model")
            if backtest:
                require(row["phase"] == "evaluation" and selection["last_target"] < row["origin"], "Model selection is post-origin")
                require(round2(dec(row["actual"])) == round2(panel[row["series"]][row["code"]].get(row["target"])),
                        "Backtest actual differs from this retained vintage")
            else:
                require(row["target"] == TARGETS[2] and row["origin"] == info["last_report_date"],
                        "Unexpected original V3 target")
            point = provenance(row, version="V3", source=V3 + "/" + name, line=line, snapshot=info["snapshot_id"],
                               cutoff=info["last_report_date"], market=row["code"] == MARKET, backtest=backtest, primary=not backtest)
            if point["codigo"] == MARKET:
                point["cohorte_pronostico"] = scope(mkt[point["origen"],], row["series"])
            (secondary if backtest else all_points).append(point)
    main = {forecast_key(r):r for r in all_points if r["principal"]}
    require(len(main) == sum(r["principal"] for r in all_points), "Duplicate main forecast identity")

    def attach(pred):
        row = dict(pred)
        code, kind, target = (row[k] for k in ("codigo", "moneda", "mes_objetivo"))
        is_market = code == MARKET
        data = mkt.get((target,)) if is_market else ins.get((target, code))
        actual = panel[kind][code].get(target)
        cohorts = scope(data, kind) if is_market and data else ""
        comparable = not is_market or (bool(cohorts) and row.get("cohorte_pronostico") == cohorts)
        point = row.get("pronostico")
        delta, ae, ap = errors(point, actual, comparable)
        if row["categoria"] == C:
            status = "NO DISPONIBLE"
        elif actual is None:
            status = "PENDIENTE" if target == TARGETS[2] else "OBSERVACION_NO_DISPONIBLE"
        elif not comparable:
            status = "COHORTE_NO_COMPARABLE"
        else:
            status = "RETROSPECTIVO" if row["categoria"] == B else "VALIDADO_CON_SNAPSHOT_RETENIDO"
        data_status = ("OBSERVADO" if actual is not None else "PENDIENTE_DE_PUBLICACION_EN_RETENIDOS"
                       if target == TARGETS[2] else "SIN_OBSERVACION_ELEGIBLE")
        quality = data.get("quality_flags", "") if data else ""
        nat_status = data.get("national_status", "") if data else ""
        foreign_status = data.get("foreign_status", "") if data else ""
        return dict(row, observado=actual, diferencia=delta, error_absoluto=ae, error_porcentual=ap, estado=status,
                    estado_observado=data_status, calidad_observado=quality,
                    cobertura_observada=cohorts, estado_nacional_cnbs=nat_status, estado_extranjera_cnbs=foreign_status,
                    snapshot_observado=info["snapshot_id"], fuente_observado=f"{DATA}/" +
                    ("market_monthly.csv" if is_market else "institution_monthly.csv"))

    def row_for(code, target, kind, version, scenario):
        existing = main.get((version, scenario, code, kind, target))
        if existing is not None:
            return attach(existing)
        day_name = ins.get((target, code), {}).get("institution_name")
        historic_name = next((n for d, n in sorted(names.get(code, {}).items(), reverse=True) if d <= target and n), "")
        reason = ("V2_NO_EMITIO_NUEVOS_PUNTOS" if version == "V2" else
                  "V1_SOLO_MERCADO_NACIONAL" if version == "V1" else "V3_ORIGINAL_INICIA_EN_OCTUBRE")
        return attach(dict(version=version, aseguradora="Mercado reportado CNBS" if code == MARKET else day_name or historic_name,
                           codigo=code, mes_objetivo=target, moneda=kind, unidad=UNITS[kind], escenario=scenario,
                           modelo="", pronostico=None, categoria=C, temporalidad=reason, origen_experimento=None,
                           origen=None, horizonte=None, estado_fuente_pronostico=reason))

    market = [row_for(MARKET, t, k, v, s) for t in TARGETS for v in ("V1", "V2", "V3")
              for s in (SCENARIOS if v != "V2" else ("no_aplica",)) for k in KINDS]
    insurer = [row_for(c, t, k, "V3", s) for t in TARGETS for c in codes for k in KINDS for s in SCENARIOS]
    historical = [attach(r) for r in secondary]
    require(len({forecast_key(r) for r in historical}) == len(historical), "Duplicate V3 backtest case")
    reference = [benchmark(r, panel, mkt, old_mkt) for r in market if r["version"] in ("V1", "V3")
                 and (r["moneda"] == "Nacional" or r["version"] == "V3")]
    reference += [benchmark(r, panel, mkt, old_mkt) for r in insurer]
    for table in (market, insurer, reference):
        require(len({forecast_key(r) for r in table}) == len(table), "Report has duplicate keys")

    main_markdown = render(market, insurer, historical, reference, last, v1, v3, codes)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        staging = Path(temp) / "report"
        staging.mkdir()
        for name, values in (("pronosticos_por_aseguradora.csv", insurer), ("pronosticos_mercado.csv", market),
                             ("comparacion_seasonal_naive.csv", reference), ("inventario_pronosticos.csv", all_points),
                             ("backtest_retrospectivo.csv", historical)):
            write_csv(staging / name, values)
        (staging / "reporte_agosto_septiembre_octubre_2026.md").write_text(main_markdown, encoding="utf-8")
        manifest = dict(report_version=1, base_commit=BASE, targets=TARGETS, code_sha256=digest(Path(__file__)),
                        input_sha256=hashes, snapshots=audited, last_retained_check={**last,
                        "state_sha256": digest(state_path)}, verified_september=[str(round2(panel[k][MARKET][TARGETS[1]])) for k in KINDS],
                        rows=dict(market=len(market), insurers=len(insurer), benchmark=len(reference), inventory=len(all_points),
                                  retrospective_backtest=len(historical)), fit_performed=False, network_used=False,
                        output_sha256={p.name:digest(p) for p in sorted(staging.iterdir())})
        (staging / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        staging.rename(output)


def benchmark(row, panel, markets, legacy_markets):
    target, kind, code = (row[k] for k in ("mes_objetivo", "moneda", "codigo"))
    prior = add_months(target, -12)
    assert prior < target and (not row.get("origen") or prior <= row["origen"])
    if row["version"] == "V1":
        reference_row = legacy_markets[prior,]
        naive = observed_from_raw(reference_row, kind, True)
    else:
        reference_row = markets[prior,]
        naive = panel[kind][code].get(prior)
    naive_scope = scope(reference_row, kind) if code == MARKET else ""
    cohort_ok = code != MARKET or naive_scope == row["cobertura_observada"]
    signed, absolute, percent = errors(naive, row["observado"], cohort_ok)
    forecast_error = row["error_absoluto"]
    same_method = row["modelo"] == "seasonal_naive" and naive is not None and row["pronostico"] is not None
    if same_method:
        require(round2(naive) == round2(row["pronostico"]), "Seasonal Naive should match reference to cents")
    improvement = (absolute - forecast_error if absolute is not None and forecast_error is not None
                   else None)
    if same_method and improvement is not None:
        require(round2(improvement) == 0, "Seasonal Naive should have the same accuracy as the reference")
        improvement = Decimal(0)
    relative = (100 * improvement / absolute).quantize(Decimal(".000001"), rounding=ROUND_HALF_UP) if (
        improvement is not None and absolute) else None
    return dict(row, periodo_referencia=prior, observado_anio_anterior=naive,
                snapshot_referencia=reference_row["source_snapshot"], cohorte_referencia=naive_scope,
                diferencia_referencia=signed, error_absoluto_referencia=absolute, error_porcentual_referencia=percent,
                mejora_absoluta_vs_referencia=improvement, mejora_porcentual_vs_referencia=relative,
                coincide_con_modelo_seasonal_naive=same_method,
                estado_comparacion=("MISMO_MODELO" if same_method else "COMPARABLE" if improvement is not None
                                    else "SIN_REFERENCIA_ELEGIBLE" if naive is None else
                                    "PENDIENTE_DE_OBSERVACION" if row["observado"] is None else
                                    "PRONOSTICO_NO_DISPONIBLE" if row["pronostico"] is None else "COHORTE_NO_COMPARABLE"))


def fmt(value, millions=False, unavailable="—"):
    if value is None:
        return unavailable
    return f"{round2(value / (1_000_000 if millions else 1)):,.2f}"


def table(headers, rows):
    clean = lambda c: str(c).replace("|", r"\|")
    result = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    result.extend("| " + " | ".join(map(clean, row)) + " |" for row in rows)
    return result + [""]


def render(market, insurer, history, bench, last, v1, v3, codes):
    cut = indexed((r for r in market if r["escenario"] == "reporting_cutoff"), "mes_objetivo", "version", "moneda")
    references = indexed((r for r in bench if r["codigo"] == MARKET and r["escenario"] == "reporting_cutoff"),
                         "mes_objetivo", "version", "moneda")
    fallback = indexed((r for r in insurer if r["escenario"] == "reporting_cutoff"), "codigo", "mes_objetivo", "moneda")
    oct_code = {k: [r["codigo"] for r in insurer if r["escenario"] == "reporting_cutoff" and r["mes_objetivo"] == TARGETS[2]
                    and r["moneda"] == k and r["pronostico"] is not None] for k in KINDS}
    v1_local = datetime.fromisoformat(v1["execution_started_utc"]).astimezone(ZONE)
    v3_local = datetime.fromisoformat(v3["execution_local"]).astimezone(ZONE)
    checked_local = datetime.fromisoformat(last["date"]).astimezone(ZONE)
    obs_label = dict(zip(TARGETS, ("Agosto", "Septiembre", "Octubre")))
    aug, sep = [references[t, "V1", "Nacional"] for t in TARGETS[:2]]
    lines = ["# Pronósticos de siniestros de Vehículos Automotores", "", "Honduras · agosto, septiembre y octubre de 2026", "",
             "## Resumen ejecutivo", "",
             "- **Agosto y septiembre** tienen observaciones oficiales retenidas. **Octubre** queda pendiente en el "
             f"reporte. La última consulta retenida fue el {checked_local:%d/%m/%Y a las %H:%M} en Honduras. "
             f"Su último cierre disponible fue el {last['last_official']}.",
             "- **Agosto.** El archivo V1 congeló un punto fuera de la muestra de ajuste. La cifra de agosto ya estaba "
             "en el snapshot de entrada antes de ejecutar el modelo. Se clasifica como retrospectivo.",
             "- **Septiembre.** V1 se ejecutó después del cierre. El snapshot y el corte de ajuste excluyeron septiembre. "
             "Es un pronóstico original verificable sin el objetivo en los insumos. La fecha de primera publicación "
             "no quedó acreditada.",
             "- **Octubre.** V1 es el pronóstico original generado antes del cierre del mes. V3 también congeló "
             "estimaciones con octubre excluido de los insumos, pero las produjo en noviembre, después del cierre. "
             "Son estimaciones originales poscierre. El error de ambas versiones queda pendiente.",
             "- **Aseguradoras.** V1 pronosticó únicamente Mercado Nacional. V2 estudió la robustez de V1 sin emitir "
             "nuevos puntos para estos meses. V3 inicia su serie original en octubre, con "
             f"{len(oct_code['Nacional'])} códigos en Nacional y {len(oct_code['Extranjera'])} tanto en Extranjera como en "
             f"Combinado provisional. Códigos con las tres series disponibles en octubre en reporting_cutoff: "
             f"{', '.join(oct_code['Combinado'])}. Los resultados retrospectivos de agosto y septiembre se entregan aparte.",
             f"- **Error de V1 en Mercado Nacional.** En septiembre, Tendencia + estacionalidad se desvió "
             f"L {fmt(sep['error_absoluto'])}, frente a L {fmt(sep['error_absoluto_referencia'])} del presupuesto anual "
             f"({fmt(sep['mejora_porcentual_vs_referencia'])}% menos error). En agosto, el resultado retrospectivo "
             f"se desvió L {fmt(aug['error_absoluto'])}, frente a L {fmt(aug['error_absoluto_referencia'])} "
             f"({fmt(aug['mejora_porcentual_vs_referencia'])}% menos error).",
             "", "## Mercado reportado CNBS · tabla de presentación", "",
             "Nacional en millones de HNL. Extranjera en millones de la unidad publicada. Combinado en millones de HNL "
             "equivalente provisional. La observación de mercado suma todos los contribuyentes elegibles de cada clase.",
             ""]
    displays = [(TARGETS[0], "V1"), (TARGETS[1], "V1"), (TARGETS[2], "V1"), (TARGETS[2], "V3")]
    for millions, title in ((True, None), (False, "Mercado reportado CNBS · cifras a centavos")):
        if title:
            lines += [f"## {title}", "",
                      "Los CSV conservan los decimales de los artefactos. «Pendiente» indica que los snapshots retenidos "
                      "carecen del mes oficial. «NO DISPONIBLE» indica ausencia de pronóstico en la versión.", ""]
        table_rows = []
        for target, version in displays:
            n, f, c = (cut[target, version, k] for k in KINDS)
            table_rows.append([obs_label[target], version,
                               *(fmt(r["pronostico"], millions, ABSENT) if col == "p" else
                                 fmt(r["observado"], millions, "Pendiente")
                                 for r in (n, f, c) for col in ("p", "o")),
                               {TARGETS[0]: "Retrospectivo", TARGETS[1]: "Validado con snapshot",
                                TARGETS[2]: "Pendiente"}[target]])
        lines += table(["Mes", "Versión", "Pron. Nacional", "Obs. Nacional", "Pron. Extranjera", "Obs. Extranjera",
                        "Pron. Combinado", "Obs. Combinado", "Estado"], table_rows)
    lines += ["El observado de septiembre reproduce **L 154,462,843.97** Nacional, **14,265,140.62** Extranjera y "
              "**168,727,984.59** Combinado provisional. Agosto y septiembre tienen 11 contribuyentes Nacional y "
              "7 Extranjera, con cobertura completa del panel reportado de cada clase. En el combinado por aseguradora "
              "se exigen ambos componentes. Por ello la suma de las filas institucionales combinadas disponibles "
              "representa solo el subconjunto pareado. El combinado de mercado suma los dos totales completos.",
              "", "## Comparación con el mismo mes del año anterior", "",
              "Mercado Nacional en HNL, escenario reporting_cutoff. La mejora es el error absoluto de la referencia "
              "menos el error absoluto del modelo. Un valor negativo indica deterioro. Las filas distinguen la "
              "categoría temporal y no se promedian entre sí.", ""]
    lines += table(["Mes", "Versión", "Pronóstico", "Mismo mes 2025", "Observado", "Error abs. modelo",
                    "Error abs. referencia", "Mejora vs. referencia", "Categoría"], [
        (obs_label[t], v, fmt(r["pronostico"]), fmt(r["observado_anio_anterior"]), fmt(r["observado"]),
         fmt(r["error_absoluto"]), fmt(r["error_absoluto_referencia"]),
         (fmt(r["mejora_absoluta_vs_referencia"]) +
          f" ({fmt(r['mejora_porcentual_vs_referencia'])}%)") if r["mejora_absoluta_vs_referencia"] is not None else "Pendiente",
         "Retrospectivo" if r["categoria"] == B else "Original verificable")
        for t, v in displays for r in [references[t, v, "Nacional"]]])
    lines += ["La referencia anual usa un mes objetivo de 2025 disponible antes del corte de ajuste. Para V1 su "
              "valor coincide a centavos con el Seasonal Naive congelado y con el snapshot original. Para V3 se usa "
              "el snapshot congelado en noviembre. Si el modelo seleccionado es Seasonal Naive, la tabla CSV lo "
              "identifica como la misma estimación, incluido Mercado Extranjera de octubre. El signo de la diferencia "
              "es pronóstico menos observado. El error porcentual es absoluto sobre el valor absoluto observado y "
              "queda vacío ante denominador cero.", "", "## Desglose por aseguradora", "",
              "Importes a centavos y códigos CNBS históricos preservados. El cuadro muestra las observaciones de "
              "agosto y septiembre y las estimaciones V3 de octubre bajo reporting_cutoff. Octubre queda sin observación "
              "en todas las filas. El CSV incluye también lag_aware y las filas sin pronóstico original para agosto "
              "y septiembre. V1/V2 carecen de pronóstico individual.", ""]
    for kind in KINDS:
        title = "Combinado provisional" if kind == "Combinado" else kind
        lines += [f"### {title}", ""]
        lines += table(["Código", "Aseguradora", "Agosto observado", "Septiembre observado", "Octubre pronóstico", "Modelo de octubre"], [
            (code, r["aseguradora"], fmt(fallback[code, TARGETS[0], kind]["observado"]),
             fmt(fallback[code, TARGETS[1], kind]["observado"]), fmt(r["pronostico"], unavailable=ABSENT),
             MODELS[r["modelo"]] if r["pronostico"] is not None else "—") for code in codes for r in [fallback[code, TARGETS[2], kind]]])
    lines += ["## Auditoría de fechas y modelos", "",
              f"- V1 seleccionó **{MODELS[v1['selected_model']]}** y se ejecutó el {v1_local:%d/%m/%Y a las %H:%M} "
              "hora de Honduras. Su origen declarado es julio de 2026. El último mes de ajuste fue julio en "
              "reporting_cutoff y abril en lag_aware. El conjunto de información simulado del escenario principal "
              "lleva fecha 1 de octubre. El snapshot real se descargó el 3 de octubre y cerró en agosto.",
              f"- V3 se ejecutó el {v3_local:%d/%m/%Y a las %H:%M} hora de Honduras. Para octubre el origen declarado "
              "es septiembre, con último mes de ajuste septiembre bajo reporting_cutoff y junio bajo lag_aware. "
              "El mercado principal se pronostica directamente. Según clase y escenario, seleccionó tendencia "
              "más estacionalidad o Seasonal Naive. Por aseguradora también figuran Holt-Winters amortiguado y SARIMA.",
              "- **Horizonte** cuenta meses desde el último dato elegible para el ajuste. El CSV incluye además el "
              "horizonte desde el origen declarado. La fecha de ejecución viene de cada artefacto. El rezago "
              "se simula y las fechas de descarga no acreditan la primera publicación ni una emisión externa.",
              "- **Extranjera** conserva la unidad publicada. **Combinado** conserva PROVISIONAL_HNL_EQUIVALENT. "
              "La unidad de Extranjera y su tratamiento cambiario siguen pendientes de confirmación. Los negativos "
              "son movimientos contables retenidos. Los pronósticos del Combinado estiman una serie propia.",
              "", "### Evidencia retrospectiva V3", "",
              "Para comparación secundaria se extrajeron las filas congeladas de evaluación con origen declarado "
              "julio de 2026, los mismos objetivos y los modelos seleccionados en desarrollo. Es un backtest sobre "
              "un snapshot adquirido posteriormente. Los errores se reportan cuando existe observación comparable y "
              "quedan separados de los pronósticos originales.", ""]
    lines += table(["Mes", "Serie de mercado", "Modelo", "Pronóstico", "Observado", "Error absoluto"],
                   [(obs_label[r["mes_objetivo"]], r["moneda"], MODELS[r["modelo"]], fmt(r["pronostico"]),
                     fmt(r["observado"]), fmt(r["error_absoluto"])) for r in history
                    if r["codigo"] == MARKET and r["escenario"] == "reporting_cutoff"])
    counts = Counter(r["moneda"] for r in history if r["codigo"] != MARKET and r["escenario"] == "reporting_cutoff")
    lines += [f"El CSV secundario contiene {counts['Nacional']} filas institución–mes Nacional, "
              f"{counts['Extranjera']} Extranjera y {counts['Combinado']} Combinado en reporting_cutoff. "
              "Incluye ambos escenarios.", "", "## Archivos y procedencia", "",
              "- [Pronósticos por aseguradora](pronosticos_por_aseguradora.csv) y [mercado](pronosticos_mercado.csv).",
              "- [Comparación con el año anterior](comparacion_seasonal_naive.csv).",
              "- [Inventario de los puntos congelados](inventario_pronosticos.csv) y [backtest secundario](backtest_retrospectivo.csv).",
              "- [Manifiesto de insumos, snapshots, comprobaciones y entregables](manifest.json). Los CSV indican la "
              "ruta y fila original del pronóstico. Los importes observados se recalcularon con las reglas V3 "
              "desde Siniestros acumulado y se conciliaron con los paneles congelados.",
              "", "El generador se ejecuta desde la raíz del repositorio con "
              "`PYTHONPATH=.:actuarial-engine python research/forecasting/reports/august-october-2026/generate.py --output /tmp/reporte-cnbs`. "
              "Requiere los snapshots locales identificados en el manifiesto y una ruta de salida nueva.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    build(parser.parse_args().output)
