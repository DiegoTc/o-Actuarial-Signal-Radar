import pytest

from research.forecasting.v3.uncertainty.methods import (bootstrap, calibrated, conformal, contiguous_blocks,
                                                         eligible, equal_tailed, historical_scale, winkler)
from research.forecasting.v3.uncertainty.run import attempts, compare_rows, load, measurement, panel_matches, prepare, replicate


def observation(target, release, actual=-5., point=-10., origin="2023-01-01"):
    return dict(origin=origin, target=target, target_simulated_availability=release, actual=actual, point=point)


def test_eligibility_checks_origin_target_and_release():
    old = observation("2023-08-31", "2023-11-01")
    pending = observation("2023-09-30", "2023-12-01")
    future = observation("2023-11-30", "2024-02-01")
    missing = observation("2023-07-31", "2023-10-01", actual=None)
    same_origin = observation("2023-08-31", "2023-11-01", origin="2023-11-01")
    pool = [old, pending, future, missing, same_origin]
    as_of = dict(origin="2023-11-01")
    assert eligible(pool, as_of, strict=True) == [old]
    assert eligible(pool, as_of, strict=False) == [old, pending]
    assert eligible(pool, dict(origin="2023-12-01"), strict=True) == [old, same_origin, pending]


def test_original_quantiles_and_conformal_finite_rank():
    assert equal_tailed([-10., 10.], 80) == pytest.approx((-8., 8.))
    assert conformal(list(range(8)), 80) == (-7, 7)
    assert conformal(list(range(12)), 95) is None
    assert conformal(list(range(19)), 95) == (-18, 18)


def test_bootstrap_reproducible_and_respects_gaps():
    dates = [f"2023-{m:02d}-28" for m in (1, 2, 3, 5, 6, 7, 8, 9)]
    assert [2, 3] not in contiguous_blocks(dates, 2)
    values = list(range(-4, 4))
    expected = bootstrap(values, dates, 80, 2)
    assert expected == bootstrap(values, dates, 80, 2)
    assert expected[0] <= expected[1]
    assert bootstrap(values[:3], dates[:3], 80, 2) is None


def test_adaptive_scale_and_insufficient_sample():
    pool = [observation(f"2023-{m:02d}-28", f"2023-{m+3:02d}-01", actual=-10.-m) for m in range(1, 9)]
    row = dict(origin="2023-07-01")
    assert historical_scale(pool, row, 4) == 2.5
    assert historical_scale(pool, dict(origin="2023-06-01"), 4) is None
    offsets, used = calibrated("adaptive", 80, row, pool[:4], [], {"adaptive_window": 4})
    assert offsets is None and not used


def test_winkler_preserves_sign_and_measurement():
    assert winkler(-5., -6., -2., 80) == pytest.approx(4.)
    assert winkler(-7., -6., -2., 80) == pytest.approx(14.)
    assert winkler(-1., -6., -2., 95) == pytest.approx(44.)
    with pytest.raises(ValueError):
        winkler(-1., 6., -2., 95)
    assert measurement(dict(actual=-7., lower=-6., upper=-2., level=80))["below"]


def test_frozen_baseline_and_comparable_metrics():
    _, frozen = load()
    records, settings, _ = attempts(prepare(frozen)[0])
    metrics, matched = compare_rows(records)
    assert replicate(metrics, frozen) == 2702
    assert max(r["max_original_calibration"] for r in settings) == 12
    assert all(r["lower"] is None for r in records if r["method"] != "empirical" and r["level"] == 95)
    national = [r for r in matched if (r["code"], r["series"], r["horizon"], r["phase"], r["level"], r["comparison"])
                == ("MERCADO", "Nacional", 0, "evaluation", 80, "all_available_methods")]
    assert len(national) == 8
    assert all(r["n_intervals"] == 90 and r["target_months"] == 18 for r in national)


def test_market_cohorts_do_not_treat_missing_contributions_as_zero():
    rows = [
        dict(institution_code="MERCADO", report_date="2026-09-30",
             national_reporters="0601;0602", national_contributors="0601;0602", national_missing_since_prior="",
             foreign_reporters="0601;0602", foreign_contributors="0601", foreign_missing_since_prior=""),
        dict(institution_code="MERCADO", report_date="2026-08-31",
             national_reporters="0601", national_contributors="0601", national_missing_since_prior="0602",
             foreign_reporters="0601", foreign_contributors="0601", foreign_missing_since_prior=""),
    ]
    panels = panel_matches(rows)
    assert panels["Nacional", "2026-09-30"] == (("0601", "0602"),)
    assert ("Nacional", "2026-08-31") not in panels
    assert ("Extranjera", "2026-09-30") not in panels
    assert not any(series=="Combinado" for series, _ in panels)
