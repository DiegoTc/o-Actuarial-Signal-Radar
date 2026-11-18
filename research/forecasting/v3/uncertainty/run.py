"""Reproduce and compare V3 intervals; reads frozen CSVs, writes a new research run."""
import argparse
import csv
import hashlib
import json
import math
import platform
from collections import Counter, defaultdict
from importlib.metadata import version
from pathlib import Path
from statistics import fmean, median
from tempfile import TemporaryDirectory

import numpy as np

from .methods import (P, PROTOCOL_PATH, LEVELS, METHODS, bootstrap, calibrated, choose_settings,
                      contiguous_blocks, eligible, equal_tailed, month_index, residual, rng_for, winkler)

ROOT = Path(__file__).resolve().parents[4]
SOURCE = ROOT / "research/forecasting/v3/models/results/september-2026"
SOURCES = ("backtest_predictions.csv", "interval_coverage.csv", "metrics_by_horizon.csv", "direct_market_forecasts.csv",
           "market_forecasts.csv", "forecasts_by_institution.csv", "model_selection.csv", "metrics_selected_models.csv",
           "experimental_observations.csv")
MANIFEST_HASH = "6d76801540a0894b65fa2c319f704b454a8de8549c709fcdb5427d8919565d11"
GROUP = ("series", "code", "scenario")
KEY = (*GROUP, "horizon")
WIDTH_METRICS = ("coverage", "mean_width", "median_width", "score")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def csv_rows(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def groups(rows, fields):
    result = defaultdict(list)
    for row in rows:
        result[tuple(row[key] for key in fields)].append(row)
    return result


def load():
    manifest_path = SOURCE / "manifest.json"
    if sha(manifest_path) != MANIFEST_HASH:
        raise ValueError("V3 source manifest changed")
    manifest = json.loads(manifest_path.read_bytes())
    if manifest["protocol"]["phases_by_target"] != P["phases_by_target"]:
        raise ValueError("Study windows differ from the frozen experiment")
    for key in SOURCES:
        if sha(SOURCE / key) != manifest["output_sha256"][key]:
            raise ValueError(f"Source checksum failed: {key}")
    return manifest, {key: csv_rows(SOURCE / key) for key in SOURCES}


def panel_matches(observations):
    panels = {}
    for row in observations:
        if row["code" if "code" in row else "institution_code"] != "MERCADO":
            continue
        for series, sides in (("Nacional", ("national",)), ("Extranjera", ("foreign",)),
                              ("Combinado", ("national", "foreign"))):
            cohorts = []
            for field in sides:
                reported = set(filter(None, row[f"{field}_reporters"].split(";")))
                contributes = set(filter(None, row[f"{field}_contributors"].split(";")))
                if not reported or reported != contributes or row[f"{field}_missing_since_prior"]:
                    break
                cohorts.append(tuple(sorted(reported)))
            if len(cohorts) == len(sides):
                panels[series, row["report_date"]] = tuple(cohorts)
    return panels


def prepare(files):
    selection = {tuple(r[k] for k in GROUP): r["model"] for r in files["model_selection.csv"] if r["selected"] == "True"}
    panels = panel_matches(files["experimental_observations.csv"])
    rows = []
    for r in files["backtest_predictions.csv"]:
        key = tuple(r[k] for k in GROUP)
        if selection[key] != r["model"]:
            continue
        for name in ("point", "actual", "lower_80", "upper_80", "lower_95", "upper_95"):
            r[name] = float(r[name]) if r[name] else None
        r["horizon"] = int(r["horizon"])
        r["calibration_n"] = int(r["calibration_n"])
        if r["actual"] is not None:
            end = panels.get((r["series"], r["latest_allowed_observation"]))
            target = panels.get((r["series"], r["target"]))
            r["comparable"] = r["code"] != "MERCADO" or (end is not None and end == target)
        else:
            r["comparable"] = False
        rows.append(r)
    if len({tuple(r[k] for k in KEY) + (r["origin"], r["target"]) for r in rows}) != len(rows):
        raise ValueError("Duplicate frozen decision")
    return rows, selection


def attempts(rows):
    result, diagnostics, sensitivities = [], [], []
    for group, sample in sorted(groups(rows, KEY).items()):
        dev = [r for r in sample if r["phase"] == "development" and r["comparable"]]
        cal = [r for r in sample if r["phase"] == "calibration" and r["actual"] is not None]
        comparable_cal = [r for r in cal if r["comparable"]]
        choice = choose_settings(dev)
        diagnostic = dict(zip(KEY, group), **choice, observed_development_n=len(dev), observed_calibration_n=len(cal),
                          comparable_calibration_n=len(comparable_cal))
        diagnostics.append(diagnostic)
        seen = set()
        for r in sample:
            if r["phase"] not in ("confirmation", "evaluation"):
                continue
            base = eligible(cal, r, strict=r["scenario"] == "lag_aware")
            tight = eligible(comparable_cal, r, strict=True)
            if len(base) != r["calibration_n"]:
                raise ValueError("Frozen observation availability does not reproduce")
            for level in LEVELS:
                for method in METHODS:
                    pool = base if method == "empirical" else tight
                    band, used = calibrated(method, level, r, pool, dev, choice)
                    lo, hi = [r["point"] + b for b in band] if band is not None else (None, None)
                    reference = (r[f"lower_{level}"], r[f"upper_{level}"])
                    if method == "empirical" and not ((lo, hi) == reference or all(
                        a is not None and b is not None and math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-7)
                        for a, b in zip((lo, hi), reference)
                    )):
                        raise ValueError(f"Frozen interval differs for {group} {r['target']}")
                    # Keep frozen bounds exactly, including representation.
                    if method == "empirical":
                        lo, hi = reference
                    if r["actual"] is None:
                        status = "OBSERVATION_UNAVAILABLE"
                    elif not r["comparable"]:
                        status = "NONCOMPARABLE_COHORT"
                    else:
                        status = "AVAILABLE" if lo is not None else "INSUFFICIENT_CALIBRATION_DATA"
                    result.append(dict(
                        **{k:r[k] for k in (*KEY, "origin", "target", "phase", "model", "unit", "point", "actual")},
                        method=method, level=level, lower=lo, upper=hi, status=status, comparable=r["comparable"],
                        calibration_n=len(used), calibration_targets=";".join(x["target"] for x in used),
                        last_calibration_target=used[-1]["target"] if used else None,
                    ))
            if r["phase"] == "evaluation" and len(base) >= P["baseline_min_n"]:
                # One diagnostic per distinct residual footprint; no result is altered.
                dates = tuple(x["target"] for x in base)
                if dates not in seen:
                    seen.add(dates)
                    errors = [residual(x) for x in base]
                    for level in LEVELS:
                        lo, hi = equal_tailed(errors, level)
                        shifted = [equal_tailed(errors[:i] + errors[i+1:], level) for i in range(len(errors))]
                        sensitivities.append(dict(zip(KEY, group), nominal=level, calibration_n=len(errors),
                                                  expected_observations_per_tail=len(errors)*(100-level)/200,
                                                  original_width=hi-lo, min_loo_width=min(b-a for a,b in shifted),
                                                  max_loo_width=max(b-a for a,b in shifted),
                                                  max_endpoint_shift=max(max(abs(a-lo),abs(b-hi)) for a,b in shifted)))
        diagnostic["max_original_calibration"] = max((r["calibration_n"] for r in sample), default=0)
    for _, group in groups(result, (*KEY, "origin", "target", "method")).items():
        a, b = group
        if a["lower"] is not None and b["lower"] is not None and not (
            b["lower"] <= a["lower"] <= a["upper"] <= b["upper"]
        ):
            raise ValueError("Non-nested intervals")
    return result, diagnostics, sensitivities


def measurement(row):
    return dict(row, covered=row["lower"] <= row["actual"] <= row["upper"],
                below=row["actual"] < row["lower"], above=row["actual"] > row["upper"],
                width=row["upper"] - row["lower"], score=winkler(row["actual"], row["lower"], row["upper"], row["level"]))


def summarize(rows, level):
    available = list(map(measurement, (r for r in rows if r["lower"] is not None)))
    coverage = fmean(r["covered"] for r in available) if available else None
    used = {(r["horizon"], t) for r in available for t in r["calibration_targets"].split(";") if t}
    return dict(n_eligible=len(rows), n_intervals=len(available),
                target_months=len({r["target"] for r in available}), origins=len({r["origin"] for r in available}),
                unique_calibration_errors=len(used),
                unique_calibration_months=len({t for _, t in used}),
                min_calibration_n=min((r["calibration_n"] for r in available), default=None),
                max_calibration_n=max((r["calibration_n"] for r in rows), default=None),
                pct_no_interval=100*(1-len(available)/len(rows)) if rows else None,
                coverage=coverage, coverage_error_pp=100*(coverage-level/100) if coverage is not None else None,
                mean_width=fmean(r["width"] for r in available) if available else None,
                median_width=median(r["width"] for r in available) if available else None,
                score=fmean(r["score"] for r in available) if available else None,
                lower_violations=sum(r["below"] for r in available), upper_violations=sum(r["above"] for r in available),
                lower_violation_rate=fmean(r["below"] for r in available) if available else None,
                upper_violation_rate=fmean(r["above"] for r in available) if available else None)


def compare_rows(records):
    metrics, paired = [], []
    for horizon in (False, True):
        fields = (*GROUP, "phase", "level", *(("horizon",) if horizon else ()))
        for key, group in sorted(groups(records, fields).items()):
            subject = dict(zip(fields, key), horizon=key[-1] if horizon else 0, unit=group[0]["unit"])
            original = [r for r in group if r["actual"] is not None and r["method"] == "empirical"]
            comparable = [r for r in group if r["actual"] is not None and r["comparable"]]
            methods = {m: [r for r in comparable if r["method"] == m] for m in METHODS}
            level = subject["level"]
            metrics.append(dict(subject, footprint="original_exact", method="empirical", **summarize(original, level)))
            for method, sample in methods.items():
                metrics.append(dict(subject, footprint="all_comparable", method=method, **summarize(sample, level)))
            keys = lambda r: (r["origin"], r["target"], r["horizon"])
            maps = {m: {keys(r):r for r in rs if r["lower"] is not None} for m, rs in methods.items()}
            valid = [m for m in METHODS if maps[m]]
            contests = [(m, ("empirical", m)) for m in METHODS[1:]]
            if len(valid) > 1 and "empirical" in valid:
                contests.append(("all_available_methods", valid))
            for label, contestants in contests:
                common = sorted(set.intersection(*(set(maps[m]) for m in contestants)))
                for m in contestants:
                    sample = [maps[m][k] for k in common]
                    paired.append(dict(subject, comparison=label, method=m, **summarize(sample, level)))
    return metrics, paired


def replicate(metrics, artifacts):
    summary = lambda r: (*[r[k] for k in GROUP], r["phase"])
    selections = {tuple(r[k] for k in GROUP):r["model"] for r in artifacts["model_selection.csv"] if r["selected"] == "True"}
    official = {(*summary(r), int(r["horizon"])):r for r in artifacts["metrics_by_horizon.csv"]
                if r["phase"] in ("confirmation", "evaluation") and r["model"] == selections[tuple(r[k] for k in GROUP)]}
    independent = {(*summary(r), int(r["horizon"])):r for r in artifacts["interval_coverage.csv"]
                   if r["method_family"] == "independent" and r["model"] == selections[tuple(r[k] for k in GROUP)]}
    totals = {(*summary(r), 0):r for r in artifacts["metrics_selected_models.csv"]}
    checked = 0
    for r in metrics:
        if r["footprint"] != "original_exact":
            continue
        key = (*summary(r),r["horizon"])
        references = [official[key], independent[key]] if r["horizon"] else [totals[key]]
        for ref in references:
            level = r["level"]
            assert int(ref["n"]) == r["n_eligible"]
            assert int(ref[f"interval_n_{level}"]) == r["n_intervals"]
            for col, prefix in (("coverage","coverage"), ("mean_width","mean_width")):
                v = ref[f"{prefix}_{level}"]
                assert r[col] is None if not v else math.isclose(r[col],float(v),rel_tol=1e-12)
            checked += 1
    return checked


def acceptance(metrics, paired):
    all_available = {(tuple(r[k] for k in GROUP),r["phase"],r["level"],r["method"]):r
                     for r in metrics if r["footprint"] == "all_comparable" and r["horizon"] == 0}
    cfg = P["acceptance_confirmation"]
    records = []
    for key, rows in sorted(groups((r for r in paired if not r["horizon"] and r["phase"]=="confirmation"
                                   and r["comparison"] != "all_available_methods"), (*GROUP,"level","comparison")).items()):
        series, code, scenario, level, method = key
        base = next(r for r in rows if r["method"] == "empirical")
        candidate = next(r for r in rows if r["method"] == method)
        end = all_available[tuple(key[:3]),"confirmation",level,method]
        failures = []
        if candidate["target_months"] < cfg["min_targets"] or candidate["n_intervals"] < cfg["min_pairs"]:
            failures.append("INSUFFICIENT_MATCHED_CONFIRMATION")
        if end["pct_no_interval"] is None or 1-end["pct_no_interval"]/100 < cfg["min_availability"]:
            failures.append("LOW_AVAILABILITY")
        if not failures:
            if candidate["coverage"] < level/100 - cfg["max_coverage_shortfall"]:
                failures.append("COVERAGE_SHORTFALL")
            if candidate["score"] >= base["score"]*(1-cfg["min_score_improvement"]):
                failures.append("NO_MATERIAL_SCORE_GAIN")
            if candidate["mean_width"] > base["mean_width"]*cfg["max_width_ratio"]:
                failures.append("TOO_WIDE")
        records.append(dict(series=series,code=code,scenario=scenario,level=level,method=method,
                            confirmation_status="PASSED_EXPLORATORY_GATE" if not failures else "RETAIN_BASELINE",
                            reasons=";".join(failures)))
    return records


def dependence(records):
    output = []
    cfg = P["dependent_diagnostics"]
    rows = [r for r in records if r["phase"] == "evaluation" and r["code"] == "MERCADO" and r["comparable"]
            and r["actual"] is not None and r["lower"] is not None]
    for key, group in sorted(groups(rows, (*GROUP,"level")).items()):
        series, code, scenario, level = key
        by_method = {m[0]:g for m,g in groups(group,("method",)).items()}
        for method, sample in sorted(by_method.items()):
            baseline = {(r["origin"],r["target"],r["horizon"]):r for r in by_method["empirical"]}
            joined = [(r,baseline[(r["origin"],r["target"],r["horizon"])]) for r in sample
                      if (r["origin"],r["target"],r["horizon"]) in baseline]
            for scope in ("ALL_HORIZONS", "H1_ONLY"):
                pairs = [(a,b) for a,b in joined if scope=="ALL_HORIZONS" or a["horizon"] == 1]
                entries = defaultdict(list)
                for a,b in pairs:
                    entries[a["target"]].append((measurement(a),measurement(b)))
                dates=sorted(entries)
                if len(dates)<cfg["min_targets"]:
                    continue
                sums = np.array([[len(entries[d]),sum(a["covered"] for a,b in entries[d]),
                                  sum(a["score"]-b["score"] for a,b in entries[d])] for d in dates])
                for length in cfg["target_month_blocks"]:
                    blocks = contiguous_blocks(dates,length)
                    if len(blocks)<3:
                        continue
                    rng = rng_for(cfg["seed"], (key,scope,length))
                    pick=rng.integers(len(blocks), size=(cfg["replicates"],math.ceil(len(dates)/length)))
                    totals=sums[np.asarray(blocks)[pick].reshape(cfg["replicates"],-1)[:,:len(dates)]].sum(axis=1)
                    cover=np.quantile(totals[:,1]/totals[:,0],[.025,.975])
                    delta=np.quantile(totals[:,2]/totals[:,0],[.025,.975])
                    output.append(dict(series=series,code=code,scenario=scenario,level=level,method=method,scope=scope,
                                       block=length, pairs=len(pairs), targets=len(dates),
                                       observed_coverage=sum(a["covered"] for d in entries.values() for a,b in d)/len(pairs),
                                       coverage_lower=float(cover[0]),coverage_upper=float(cover[1]),
                                       score_delta_lower=float(delta[0]),score_delta_upper=float(delta[1])))
    return output


def write_csv(path, rows):
    if not rows:
        raise ValueError(f"No results for {path.name}")
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", newline="", encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=fields,lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(output):
    if output.exists():
        raise FileExistsError(output)
    manifest, files = load()
    prepared, _ = prepare(files)
    records, diagnostics, sensitivity = attempts(prepared)
    overview, matched = compare_rows(records)
    checks = replicate(overview, files)
    gates = acceptance(overview, matched)
    uncertainty = dependence(records)
    from .report import figures, report
    output.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        directory=Path(tmp)/"study"
        directory.mkdir()
        tables = {"interval_predictions.csv":records, "metrics.csv":overview, "matched_metrics.csv":matched,
                  "settings_and_sample.csv":diagnostics, "tail_sensitivity.csv":sensitivity,
                  "confirmation_gate.csv":gates, "dependence.csv":uncertainty}
        for name, rows in tables.items():
            write_csv(directory/name,rows)
        report(directory, overview, matched, diagnostics, gates, uncertainty, checks)
        figures(directory, overview, matched, records, sensitivity)
        payload=dict(protocol=P["id"], observation_cutoff=manifest["cutoff"], source_manifest_sha256=MANIFEST_HASH,
                     source_sha256={f:manifest["output_sha256"][f] for f in SOURCES}, original_checks=checks,
                     implementation_sha256={f.name:sha(f) for f in sorted(PROTOCOL_PATH.parent.glob("*.py"))}
                     | {"protocol.json":sha(PROTOCOL_PATH)},
                     versions={"python":platform.python_version(),"numpy":version("numpy"),"matplotlib":version("matplotlib")},
                     row_counts={f:len(r) for f,r in tables.items()},
                     artifact_sha256={str(f.relative_to(directory)):sha(f) for f in sorted(directory.rglob("*")) if f.is_file()},
                     cnbs_requested=False, point_models_refitted=False)
        (directory/"manifest.json").write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n")
        directory.rename(output)
    print(json.dumps(dict(output=str(output),original_checks=checks,row_counts=payload["row_counts"]),indent=2))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    run(parser.parse_args().output)
