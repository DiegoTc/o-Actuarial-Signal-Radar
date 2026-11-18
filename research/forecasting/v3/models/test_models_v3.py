import csv
import json
import math
from decimal import Decimal
from pathlib import Path

import pytest

from ingestion.cnbs import checksum
from research.forecasting.audit import ROOT, add_months
from research.forecasting.monitoring.src.evaluation import frozen_references
from research.forecasting.v3.models import inputs
from research.forecasting.v3.models.evaluation import (
    DEVELOPMENT_RELEASE, accuracy, empirical, matched, select_model,
)
from research.forecasting.v3.models.fit import fit, training
from research.forecasting.v3.models.hierarchy import leaves, shares, vectors
from research.forecasting.v3.models.inputs import CUTOFF, MARKET, availability_date, eligible_end, month_ends, prefix, records

RESULTS = Path(__file__).parent / "results/september-2026"


def test_training_cutoff_excludes_future_available_values_and_retains_negative():
    months = list(month_ends("2018-01-31", CUTOFF))
    series = {date: Decimal(i - 50) for i, date in enumerate(months)}
    lag_end = eligible_end(CUTOFF, "lag_aware")
    assert lag_end == "2026-06-30"
    assert eligible_end(CUTOFF, "reporting_cutoff") == CUTOFF
    assert all(availability_date(date) <= CUTOFF for date, _ in prefix(series, lag_end, allow_gaps=False))
    assert any(v < 0 for _, v in prefix(series, lag_end, allow_gaps=False))
    targets = ["2026-10-31", "2026-11-30"]
    before = fit("seasonal_naive", prefix(series, lag_end, allow_gaps=False), targets)
    series["2026-07-31"] = Decimal(10**15)
    series["2026-10-31"] = Decimal(10**18)
    after = fit("seasonal_naive", prefix(series, lag_end, allow_gaps=False), targets)
    assert before == after


def test_incomplete_prefix_never_manufactures_observations():
    series = {"2026-01-31": Decimal("3"), "2026-03-31": Decimal(0)}
    assert prefix(series, "2026-02-28", allow_gaps=True) == []
    assert training(series, "0601", "2026-03-31", "sarima") == [("2026-03-31", Decimal(0))]
    assert training(series, MARKET, "2026-03-31", "holt_winters") == [("2026-03-31", Decimal(0))]
    assert training(series, MARKET, "2026-03-31", "sarima")[1] == ("2026-02-28", None)
    assert fit("seasonal_naive", [("2025-03-31", Decimal(0))], ["2026-03-31", "2026-04-30"])[0] == [0.0, None]


def test_preserved_ids_market_coverage_and_provisional_components():
    all_series, names, _, details, exports = records()
    assert "0616" in names and "0618" in names
    assert all_series["Nacional"]["0616"].get(CUTOFF) is None
    assert all_series["Combinado"]["0601"][CUTOFF] is None
    assert all_series["Combinado"]["0604"][CUTOFF] == (
        all_series["Nacional"]["0604"][CUTOFF] + all_series["Extranjera"]["0604"][CUTOFF])
    assert all_series["Nacional"][MARKET]["2019-10-31"] is None
    assert all_series["Extranjera"][MARKET]["2024-02-29"] is None
    assert all_series["Combinado"][MARKET]["2024-02-29"] is None
    assert all_series["Combinado"][MARKET][CUTOFF].quantize(Decimal(".01")) == Decimal("168727984.59")
    latest = next(r for r in exports if r["level"] == "reported_market" and r["report_date"] == CUTOFF)
    assert latest["combined_status"] == "PROVISIONAL_REPORTED_CLASSES_ONLY"
    cohort = leaves("Combinado", details, CUTOFF)
    assert len(cohort) == 18 and ("Nacional", "0601") in cohort and ("Extranjera", "0601") not in cohort


def test_selection_forces_comparable_origins_and_prefers_parsimonious_near_tie():
    def sample(point, n):
        return [dict(origin=origin, target=add_months(origin, 1), horizon=1, point=point, actual=0.)
                for origin in list(month_ends("2022-01-31", "2022-10-31"))[:n]]

    refs = {"seasonal_naive": sample(10, 10), "holt_winters": sample(9.5, 10), "sarima": sample(1, 7)}
    choice, status, metrics = select_model(refs)
    assert status == "DEVELOPMENT_MATCHED_MAE"
    assert choice == "holt_winters" and "sarima" not in metrics
    choice, _, _ = select_model({"seasonal_naive": sample(10, 10), "holt_winters": sample(9.95, 10)})
    assert choice == "seasonal_naive"
    choice, status, _ = select_model({"holt_winters": sample(4, 1)})
    assert (choice, status) == ("seasonal_naive", "FIXED_NAIVE_INSUFFICIENT_DEVELOPMENT")
    assert matched(refs)["sarima"] == refs["sarima"]


def test_metrics_for_negative_and_zero_actuals_and_valid_denominator():
    rows = [dict(origin="2025-03-31", target="2025-04-30", point=5., actual=-5.),
            dict(origin="2025-03-31", target="2025-05-31", point=0., actual=10.),
            dict(origin="2025-05-31", target="2025-06-30", point=100000., actual=None)]
    r = accuracy(rows)
    assert (r["n"], r["mae"], r["rmse"], r["bias"], r["absolute_bias"], r["bias_pct"]) == (2, 10., 10., 0., 0., 0.)
    assert r["wape_pct"] == pytest.approx(100 * 20 / 15)
    assert accuracy([dict(rows[0], actual=0.)])["wape_pct"] is None


def test_interval_calibration_is_purged_and_nested():
    def example(origin, target, phase, actual, scenario="lag_aware"):
        return dict(origin=origin, target=target, phase=phase, actual=actual, point=10.,
                    target_simulated_availability=availability_date(target), horizon=1, scenario=scenario,
                    series="Nacional", code="0601", model="seasonal_naive")

    calibration = [example(add_months(target, -1), target, "calibration", i)
                   for i, target in enumerate(month_ends("2023-07-31", "2024-06-30"))]
    assert calibration[0]["origin"] >= DEVELOPMENT_RELEASE
    future_poison = example("2024-10-31", "2024-11-30", "calibration", 1e9)
    first = example("2024-02-29", "2024-03-31", "confirmation", 9.)
    second = example("2024-11-30", "2024-12-31", "confirmation", 9.)
    empirical([*calibration, future_poison, first, second])
    assert first["calibration_n"] < 6 and first["lower_95"] is None
    assert second["calibration_n"] == 12
    assert second["calibration_last_target"] == "2024-06-30"
    assert second["lower_95"] <= second["lower_80"] <= second["upper_80"] <= second["upper_95"] < 100


def test_partial_membership_and_coherent_reconciliation():
    entries = {("Nacional", "0601"), ("Nacional", "0602")}
    weights = {("Nacional", "0601"): .4, ("Nacional", "0602"): .6}
    independent = {("Nacional", "0601"): 20., ("Nacional", "0602"): 90.}
    result = vectors(100., weights, independent, entries)
    assert set(result) == {"top_down", "bottom_up", "reconciled"}
    assert math.fsum(result["top_down"].values()) == 100.
    assert math.fsum(result["bottom_up"].values()) == 110.
    assert math.fsum(result["reconciled"].values()) == 105.
    assert set(vectors(100., weights, {("Nacional", "0601"): 20.}, entries)) == {"top_down"}
    panel, _, _, market_details, _ = records()
    weights, dates = shares(panel, leaves("Nacional", market_details, CUTOFF), CUTOFF)
    assert math.fsum(weights.values()) == pytest.approx(1.)
    assert len(dates) == 12 and max(dates) == CUTOFF


def test_frozen_v1_v2_and_phase1_artifact_integrity():
    frozen = frozen_references()
    assert any("2026-10-18-v1/seven_month_forecast.csv" in f for f in frozen)
    assert any("2026-10-18-v2/manifest.json" in f for f in frozen)
    provenance = json.loads((inputs.DATA / "provenance.json").read_text())
    for filename, digest in provenance["output_sha256"].items():
        assert checksum((inputs.DATA / filename).read_bytes()) == digest


def test_experiment_artifacts_verify_timing_and_coverage():
    manifest = json.loads((RESULTS / "manifest.json").read_text())
    for filename, digest in manifest["output_sha256"].items():
        assert checksum((RESULTS / filename).read_bytes()) == digest
    for filename, digest in manifest["model_source_sha256"].items():
        assert checksum((ROOT / filename).read_bytes()) == digest
    assert manifest["network_used"] is False and manifest["cutoff"] == CUTOFF
    assert manifest["immutable_v1_v2_sha256"] == frozen_references()
    for name in ("forecasts_by_institution.csv", "market_forecasts.csv", "backtest_predictions.csv", "hierarchy_predictions.csv"):
        with (RESULTS / name).open() as f:
            rows = list(csv.DictReader(f))
        for row in rows:
            assert row["latest_allowed_observation"] <= row["origin"] < row["target"]
            if row["scenario"] == "lag_aware":
                assert availability_date(row["latest_allowed_observation"]) <= row["origin"]
            if row.get("calibration_last_target"):
                assert row["calibration_last_target"] <= row["origin"]
            if row["lower_80"]:
                lo95, lo80, hi80, hi95 = (float(row[k]) for k in ("lower_95", "lower_80", "upper_80", "upper_95"))
                assert lo95 <= lo80 <= hi80 <= hi95
            if row["phase"] == "future":
                assert not row["actual"] and CUTOFF < row["target"] <= "2027-04-30"
            if row.get("observed_coverage") == "ROSTER_CHANGED":
                assert not row["actual"]
