"""Contract and failure checks against the retained experiments, entirely offline."""
import json
import shutil
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from dashboard.deployment import settings
from dashboard.forecast import Forecast, ForecastArtifactError, ROOT, V3, csv_rows, deployment_files, sha, verify_bundle
from dashboard.forecast_executive import ROUTE as EXECUTIVE_ROUTE
from dashboard.forecast_monitoring import ForecastMonitoring
from dashboard.forecast_uncertainty import FOLDER, MANIFEST_SHA, ROUTE, TABLES, ForecastUncertainty
from dashboard.server import create_handler


class ExistingArtifacts:
    def summary(self):
        return {"existing": True}


@pytest.fixture
def serve(tmp_path):
    servers = []

    def start(root=ROOT, token=None):
        config = settings({"DASHBOARD_ENV": "production", "DASHBOARD_BACKEND_TOKEN": token}) if token else settings({})
        handler = create_handler(ExistingArtifacts(), object(), config, Forecast(root),
                                 monitoring=ForecastMonitoring(tmp_path), uncertainty=ForecastUncertainty(root))
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        servers.append(server)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return f"http://127.0.0.1:{server.server_port}"

    yield start
    for server in servers:
        server.shutdown()
        server.server_close()


def get(base, path, token=None, method="GET"):
    headers = {} if token is None else {"Authorization": f"Bearer {token}"}
    request = urllib.request.Request(base + path, headers=headers, method=method)
    try:
        response = urllib.request.urlopen(request, timeout=10)
    except urllib.error.HTTPError as exc:
        response = exc
    with response:
        assert response.headers["Cache-Control"] == "no-store"
        return response.status, json.load(response)


def test_published_bundles_match_pinned_manifests():
    verify_bundle()
    assert V3 + "/direct_market_forecasts.csv" in deployment_files()
    assert V3 + "/market_forecasts.csv" not in deployment_files()  # Market UI explicitly uses the direct model.


@pytest.mark.parametrize("raw", [b"dup,dup\n1,2\n", b"a,b\n1\n", b"a,b\n1,2,3\n", b'a,b\n"unclosed,2\n'])
def test_strict_csv_rejects_bad_records(raw):
    if b"unclosed" in raw:
        import csv
        error = csv.Error
    else:
        error = ForecastArtifactError
    with pytest.raises(error):
        csv_rows(raw)


def test_metadata_and_existing_api_with_production_auth(serve):
    secret = "t" * 64
    base = serve(token=secret)
    path = "/api/forecast/v3/metadata"
    assert get(base, path)[0] == 401
    status, data = get(base, path, secret)
    assert status == 200
    assert data["observation_cutoff"] == "2026-09-30"
    assert data["execution"].startswith("2026-11-18")
    assert data["targets"] == ["2026-10-31", "2026-11-30", "2026-12-31", "2027-01-31", "2027-02-28", "2027-03-31", "2027-04-30"]
    assert len(data["snapshot"]["sha256"]) == 64
    assert "POINT_IN_TIME_NOT_VALIDATED" in data["warnings"]
    assert get(base, path, secret, "POST")[0] == 405
    assert get(base, "/api/summary", secret) == (200, {"existing": True})


def test_market_uses_direct_forecasts_and_correct_temporal_scenario(serve):
    base = serve()
    _, market = get(base, "/api/forecast/v3/market")
    assert market["series"] == "Nacional" and market["unit"] == "HNL"
    assert market["model"] == "trend_seasonality"
    first = market["forecasts"][0]
    assert first["value"] == pytest.approx(156301899.03250003)
    assert first["timing"] == "RETROSPECTIVE_COMPLETED_AT_EXECUTION"
    assert first["interval"]["95"][0] <= first["interval"]["80"][0] <= first["interval"]["80"][1] <= first["interval"]["95"][1]
    assert market["evaluation"]["coverage_80"] == pytest.approx(.69047619)
    assert market["evaluation"]["coverage_95"] == pytest.approx(.75396825)
    assert len(market["history"][-1]["coverage"]["national"]["contributors"]) == 11
    _, lag = get(base, "/api/forecast/v3/market?scenario=lag_aware")
    assert lag["training_cutoff"] == "2026-06-30"
    assert lag["last_observed"] == "2026-09-30"
    assert lag["forecasts"][0]["value"] != first["value"]


def test_currency_filters_keep_negatives_and_missing_intervals(serve):
    base = serve()
    _, foreign = get(base, "/api/forecast/v3/market?series=Extranjera")
    assert foreign["unit"] == "CNBS_PUBLISHED_UNIT_UNVERIFIED"
    assert any(r["value"] is not None and r["value"] < 0 for r in foreign["history"])
    assert foreign["forecasts"][0]["interval"]["80"] is not None
    assert foreign["forecasts"][1]["interval"] == {"80": None, "95": None}
    assert next(r for r in foreign["history"] if r["date"] == "2024-02-29")["value"] is None
    _, combined = get(base, "/api/forecast/v3/market?series=Combinado")
    assert combined["unit"] == "PROVISIONAL_HNL_EQUIVALENT"
    assert combined["history"][-1]["value"] == pytest.approx(168727984.59)
    assert set(combined["history"][-1]["coverage"]) == {"national", "foreign"}


def test_codes_remain_separate_and_unsupported_forecasts_are_null(serve):
    base = serve()
    _, catalog = get(base, "/api/forecast/v3/institutions")
    assert len(catalog["institutions"]) == 12
    by_code = {row["code"]: row for row in catalog["institutions"]}
    assert by_code["0616"]["name"] != by_code["0618"]["name"]
    _, retired = get(base, "/api/forecast/v3/institution?code=0616")
    assert retired["last_observed"] == "2019-09-30"
    assert retired["eligible"] is False and retired["model"] is None
    assert all(r["value"] is None for r in retired["forecasts"])
    _, valid = get(base, "/api/forecast/v3/institution?code=0613")
    assert valid["eligible"] is True and valid["forecasts"][0]["value"] == pytest.approx(11183931.30)
    assert valid["evaluation"]["n"] == 126
    _, not_paired = get(base, "/api/forecast/v3/institution?series=Combinado&code=0601")
    assert not_paired["last_observed"] is None and not not_paired["eligible"]
    assert get(base, "/api/forecast/v3/institution?code=9999")[0] == 404


@pytest.mark.parametrize("query", ["?series=USD", "?scenario=", "?scenario=now", "?series=Nacional&series=Combinado", "?code=0601"])
def test_invalid_filters_return_400(serve, query):
    assert get(serve(), "/api/forecast/v3/market" + query) == (400, {"error": "INVALID_FORECAST_QUERY"})


def test_method_comparison_uses_matched_cohorts_only(serve):
    base = serve()
    _, series = get(base, "/api/forecast/v3/comparison")
    assert series["status"] == "MATCHED_EVALUATION"
    rows = {r["method"]: r for r in series["methods"]}
    assert set(rows) == {"top_down", "bottom_up", "reconciled"}
    assert {r["unique_targets"] for r in rows.values()} == {18}
    assert [round(rows[m]["mae"] / 1e6, 2) for m in ("top_down", "bottom_up", "reconciled")] == [7.69, 11.26, 9.16]
    _, absent = get(base, "/api/forecast/v3/comparison?series=Extranjera")
    assert absent["status"] == "INSUFFICIENT_INSTITUTIONAL_COVERAGE" and not absent["methods"]
    assert set(absent["missing_leaves"]) == {"Extranjera:0606", "Extranjera:0615"}


def test_legacy_preserves_original_forecast_and_methodology(serve):
    _, data = get(serve(), "/api/forecast/legacy")
    assert data["unit"] == "HNL" and data["recommended_model"] == "trend_seasonality"
    assert data["forecasts"][0]["date"] == "2026-08-31"
    assert data["forecasts"][0]["value"] == pytest.approx(157402825.05)
    assert data["forecasts"][-1]["date"] == "2027-02-28"
    assert data["method_v1"] and data["method_v2"] and data["comparison_v2"]


def test_missing_and_tampered_bundle_return_controlled_errors(serve, tmp_path):
    status, data = get(serve(tmp_path), "/api/forecast/v3/market")
    assert (status, data) == (503, {"error": "FORECAST_ARTIFACT_UNAVAILABLE"})
    for filename in deployment_files():
        if filename.startswith(V3):
            copy = tmp_path / filename
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / filename, copy)
    base = serve(tmp_path)
    assert get(base, "/api/forecast/v3/market")[0] == 200
    direct = tmp_path / V3 / "direct_market_forecasts.csv"
    with direct.open("a") as file:
        file.write("\n")
    assert get(base, "/api/forecast/v3/market") == (503, {"error": "FORECAST_ARTIFACT_UNAVAILABLE"})
    shutil.copyfile(ROOT / V3 / direct.name, direct)
    with (tmp_path / V3 / "manifest.json").open("a") as file:
        file.write(" ")
    assert get(base, "/api/forecast/v3/metadata")[0] == 503
    assert get(base, "/api/summary") == (200, {"existing": True})


def test_uncertainty_uses_frozen_coverage_and_only_available_bands(serve):
    base = serve()
    assert get(base, "/api/forecast/v3/metadata")[1]["local_uncertainty"]
    _, data = get(base, ROUTE + "?method=conformal")
    original = next(r for r in data["overview"] if r["sample"]=="original_exact" and r["level"]==80)
    assert original["coverage"] == pytest.approx(87/126)
    assert original["n_intervals"] == 126 and original["target_months"] == 18
    assert any(r["band80"] for r in data["preview"])
    assert all(r["band95"] is None for r in data["preview"])
    assert get(base, ROUTE + "?horizon=8")[0] == 400
    assert get(base, ROUTE + "?code=9999")[0] == 404
    assert get(base, ROUTE, method="POST")[0] == 405


def test_uncertainty_keeps_institutions_and_monetary_units_separate(serve):
    base = serve()
    _, data = get(base, ROUTE + "?series=Combinado&scenario=lag_aware&code=0616")
    assert data["unit"] == "PROVISIONAL_HNL_EQUIVALENT"
    assert data["status"] == "INSUFFICIENT_DATA"
    _, data = get(base, ROUTE + "?series=Extranjera&code=0613&horizon=7&preview_horizon=7")
    assert data["unit"] == "CNBS_PUBLISHED_UNIT_UNVERIFIED"
    assert not any(r["method"] == "conformal" and r["level"] == 95 for r in data["matched"])


def test_uncertainty_is_local_and_reports_missing_or_tampered_release(serve, tmp_path):
    secret = "v"*64
    assert get(serve(token=secret), ROUTE, secret)[0] == 404
    base = serve(root=tmp_path)
    assert get(base, ROUTE) == (503, {"error":"FORECAST_ARTIFACT_UNAVAILABLE"})
    release = tmp_path / FOLDER
    release.mkdir(parents=True)
    for file in ("manifest.json", *TABLES):
        shutil.copyfile(ROOT / FOLDER / file, release / file)
    assert get(base, ROUTE)[0] == 200
    with (release / "metrics.csv").open("a") as f:
        f.write("changed\n")
    assert get(base, ROUTE)[0] == 503
    assert get(base, "/api/summary") == (200, {"existing":True})


def test_uncertainty_release_includes_verified_frozen_sources_and_figures():
    directory = ROOT / FOLDER
    manifest = (directory / "manifest.json").read_bytes()
    assert sha(manifest) == MANIFEST_SHA
    release = json.loads(manifest)
    assert sha((ROOT / V3 / "manifest.json").read_bytes()) == release["source_manifest_sha256"]
    for name, digest in release["source_sha256"].items():
        assert sha((ROOT / V3 / name).read_bytes()) == digest
    for name, digest in release["artifact_sha256"].items():
        assert sha((directory / name).read_bytes()) == digest
    for name, digest in release["implementation_sha256"].items():
        assert sha((directory.parents[1] / name).read_bytes()) == digest
    assert len(list((directory / "figures").glob("*.png"))) == 7


@pytest.mark.parametrize("month,point,actual,timing", [
    ("2026-08", "170499867.90", "165464449.96", "RETROSPECTIVE_BACKTEST"),
    ("2026-09", "174573557.45", "168727984.59", "RETROSPECTIVE_BACKTEST"),
    ("2026-10", "173778055.27", "", "V3_ORIGINAL_POSCIERRE"),
])
def test_executive_summary_keeps_backtests_in_main_table_and_market_direct(serve, month, point, actual, timing):
    status, data = get(serve(), EXECUTIVE_ROUTE + "?month=" + month)
    assert status == 200
    rows = {row["codigo"]: row for row in data["rows"]}
    assert len(rows) == 13
    market = rows["MERCADO"]
    assert market["combinado_pronostico"] == market["combinado_directo"] == point
    assert market["combinado_pronostico"] != market["suma_componentes"]
    assert market["combinado_observado"] == actual
    assert data["published"] is (month != "2026-10")
    assert market["combinado_categoria_temporal"] == timing
    assert sum(bool(row["nacional_pronostico"]) for row in rows.values()) == 12
    assert sum(bool(row["extranjera_pronostico"]) for row in rows.values()) == 6
    assert sum(bool(row["combinado_pronostico"]) for row in rows.values()) == 6
    assert rows["0604"]["combinado_categoria_temporal"] == timing
    assert rows["0606"]["cobertura_total"] == "PARCIAL"
    assert rows["0606"]["combinado_pronostico"] == ""
    assert rows["0616"]["estado_institucion"] == "HISTORICA"
    if month == "2026-10":
        assert all(row["combinado_estado_observado"] == "PENDIENTE" for row in rows.values())
        assert all(not row["combinado_error_porcentual"] for row in rows.values())


def test_executive_summary_rejects_invalid_month_and_is_local_only(serve):
    assert get(serve(), EXECUTIVE_ROUTE + "?month=2026-07")[0] == 400
    secret = "v"*64
    assert get(serve(token=secret), EXECUTIVE_ROUTE + "?month=2026-08", secret)[0] == 404


def test_executive_history_uses_matched_horizons_and_reports_absent_coverage(serve):
    base = serve()
    query = "&moneda=Combinado&escenario=reporting_cutoff&periodo=HISTORICO_PRE_AGOSTO"
    status, data = get(base, EXECUTIVE_ROUTE + "?code=0604" + query)
    assert status == 200
    assert [r["horizonte"] for r in data["rows"]] == list(map(str, range(1, 8)))
    assert data["rows"][0]["pares"] == "16"
    assert data["rows"][0]["mejora_mae"] == "1341317.71"
    status, data = get(base, EXECUTIVE_ROUTE + "?code=0601" + query)
    assert status == 200
    assert all(r["pares"] == "0" and r["mae_modelo"] == "" for r in data["rows"])
    assert get(base, EXECUTIVE_ROUTE + "?code=1234" + query)[0] == 400
    assert get(base, EXECUTIVE_ROUTE + "?code=0604" + query + "&code=0613")[0] == 400
    status, data = get(base, EXECUTIVE_ROUTE + "?month=2026-08")
    assert status == 200
    rows = {r["codigo"]: r for r in data["rows"]}
    assert rows["0606"]["cobertura_validada"] == "PARTIAL_COVERAGE"
    assert "28 meses" in rows["0606"]["justificacion_cobertura"]
    assert rows["0616"]["cobertura_validada"] == "HISTORICAL_INACTIVE"
