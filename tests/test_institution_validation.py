"""Phase 6 regression checks against the frozen local portfolio."""
import hashlib
import importlib
import json
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "research/forecasting/reports"


@pytest.fixture(scope="module")
def audit():
    with pytest.MonkeyPatch.context() as patch:
        patch.syspath_prepend(str(REPORTS / "august-october-2026"))
        yield importlib.import_module("validate_institutions")


def test_absence_and_explicit_national_scope_are_distinct(audit):
    classify = audit.coverage_policy
    national = Decimal("12.10")
    assert classify(active=True, national=national, foreign=None) == "PARTIAL_COVERAGE"
    assert classify(active=True, national=national, foreign=None,
                    documented_national_scope=True) == "NATIONAL_ONLY_CONFIRMED"
    assert classify(active=True, national=national, foreign=Decimal("0")) == "COMPLETE_BOTH_CURRENCIES"
    assert classify(active=True, national=None, foreign=None) == "INSUFFICIENT_HISTORY"
    assert classify(active=False, national=None, foreign=None) == "HISTORICAL_INACTIVE"
    assert audit.unit_status(None, "") == "NO_ROW"
    assert audit.unit_status(None, "17451") == "BLOCKED_OR_INCOMPLETE"
    assert audit.unit_status(Decimal("-0.01"), "42") == "OBSERVED_NEGATIVE"
    assert audit.sum_components(national, None) is None
    assert audit.sum_components(national, Decimal("-0.01")) == Decimal("12.09")


def test_intermitent_blocked_retired_and_absent_reporters_remain_distinct(audit):
    panel, rows, profiles = audit.build_coverage()
    assert len(rows) == 12 * 105
    monthly = {(r["codigo"], r["mes"]): r for r in rows}
    for code in ("0601", "0603", "0612", "0617"):
        assert profiles[code]["perfil_extranjera"] == "SIN_REGISTROS_EXTRANJERA"
        assert profiles[code]["evidencia_alcance_solo_nacional"] == ""
    assert monthly["0606", "2024-02-29"]["extranjera_estado"] == "NO_ROW"
    assert monthly["0606", "2024-03-31"]["extranjera_estado"] == "BLOCKED_OR_INCOMPLETE"
    assert "Extranjera:INTERMITENTE" in profiles["0615"]["banderas"]
    assert profiles["0616"]["perfil_extranjera"] == "EXTRANJERA_DEJO_DE_REPORTARSE"
    assert profiles["0616"]["estado_panel"] == "HISTORICAL_INACTIVE"
    assert monthly["0618", "2019-09-30"]["estado_periodo"] == "ANTES_PRIMER_REGISTRO"
    assert audit.contiguous_foreign_months(panel, "0606", "2026-07-31") == 28
    assert audit.contiguous_foreign_months(panel, "0615", "2026-09-30") == 29


def test_matched_errors_preserve_negatives_and_exact_precision(audit):
    d = Decimal
    assert audit.matched_pair(d("-0.20"), d("0.00"), d("0.00"), d("-0.10")) == (d("-0.10"), d("0.10"))
    assert audit.matched_pair(d("9"), None, d("0"), d("1")) is None
    with pytest.raises(ValueError, match="Seasonal Naive difiere"):
        audit.matched_pair(d("9"), d("10"), d("11"), d("1"))
    metrics = audit.calculate_metrics([
        dict(objetivo="2026-08-31", origen="2026-07-31", error_modelo=d("-0.10"),
             error_referencia=d("0.10"), observado=d("-0.10")),
        dict(objetivo="2026-09-30", origen="2026-08-31", error_modelo=d("0.00"),
             error_referencia=d("-0.24"), observado=d("0.10")),
    ])
    assert metrics["mae_modelo"] == d("0.05")
    assert metrics["mae_seasonal_naive"] == d("0.17")
    assert metrics["mejora_mae"] == d("0.12")
    assert metrics["sesgo_modelo"] == d("-0.05")
    assert metrics["wape_modelo_pct"] == d("50.00")
    assert metrics["victorias_pct"] == d("50.00")
    assert metrics["empates"] == 1
    assert audit.errors(d("0.19"), d("0"), True) == (d("0.19"), d("0.19"), None)


def test_pairs_keep_frozen_models_matched_cutoffs_and_separate_validation(audit):
    selections, groups = audit.matched_history(audit.keyed_panel())
    assert sum(map(len, groups.values())) == 4864
    for key, pairs in groups.items():
        period, series, code, scenario, horizon = key
        selection = selections[series, code, scenario]
        for p in pairs:
            assert p["referencia_mes"] <= p["corte"] <= p["origen"] < p["objetivo"]
            assert not selection["last_target"] or selection["last_target"] < p["origen"]
            assert p["corte"] == audit.eligible_end(p["origen"], scenario)
            assert audit.month_distance(p["origen"], p["objetivo"]) == horizon
            assert (p["objetivo"] >= audit.AUGUST) == (period == audit.PERIODS[1])
            if selection["model"] == "seasonal_naive":
                assert p["fila_modelo"] == p["fila_referencia"]
                assert p["error_modelo"] == p["error_referencia"]
    h1 = groups[audit.PERIODS[0], "Combinado", "0604", "reporting_cutoff", 1]
    assert audit.calculate_metrics(h1)["mejora_mae"] == Decimal("1341317.71")


def test_frozen_hashes_and_executive_release_are_unchanged(audit):
    audit.verify_frozen()
    release = json.loads((audit.OUTPUT / "manifest.json").read_text())
    for path, digest in release["insumos_sha256"].items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest
    for path, digest in release["entregables_sha256"].items():
        assert hashlib.sha256((audit.OUTPUT / path).read_bytes()).hexdigest() == digest
    for date, month in audit.MONTHS.items():
        file = f"resumen_ejecutivo_{month}_2026.csv"
        old, new = (audit.read_rows(folder / file) for folder in (audit.REPORT, audit.OUTPUT))
        assert [{k: r[k] for k in old[0]} for r in new] == old
        assert sum(r["cobertura_validada"] == "COMPLETE_BOTH_CURRENCIES" for r in new) == 5
        assert sum(r["cobertura_validada"] == "PARTIAL_COVERAGE" for r in new) == 6
        if date == audit.OCTOBER:
            assert new[0]["combinado_pronostico"] == "173778055.27"
            assert all(not r["combinado_observado"] for r in new)
