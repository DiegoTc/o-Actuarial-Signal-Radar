"""Temporal holdouts, comparable metrics and historical error intervals."""
import math
from collections import defaultdict
from statistics import fmean

import numpy as np

from research.forecasting.v3.models.fit import MODELS
from research.forecasting.v3.models.inputs import PROTOCOL, availability_date

DEVELOPMENT_RELEASE = availability_date(PROTOCOL["phases_by_target"]["development"][1])
HIERARCHY_RELEASE = availability_date(PROTOCOL["phases_by_target"]["confirmation"][1])
LEVELS = (80, 95)


def index(rows, fields):
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[key] for key in fields)].append(row)
    return groups


def target_key(r):
    return r["origin"], r["target"], r["horizon"]


def observed(rows):
    return (row for row in rows if row["actual"] is not None)


def accuracy(rows):
    rows = list(observed(rows))
    y = [r["actual"] for r in rows]
    errors = [r["point"] - r["actual"] for r in rows]
    n = len(errors)
    denominator = math.fsum(abs(x) for x in y)
    bias = fmean(errors) if n else None
    result = dict(
        n=n, origins=len({r["origin"] for r in rows}), unique_targets=len({r["target"] for r in rows}),
        first_target=min((r["target"] for r in rows), default=None),
        last_target=max((r["target"] for r in rows), default=None),
        mae=fmean(abs(e) for e in errors) if n else None,
        rmse=math.sqrt(fmean(e * e for e in errors)) if n else None,
        wape_pct=100 * math.fsum(abs(e) for e in errors) / denominator if denominator >= PROTOCOL["min_wape_denominator"] else None,
        bias=bias, absolute_bias=abs(bias) if n else None,
        bias_pct=100 * math.fsum(errors) / denominator if denominator >= PROTOCOL["min_wape_denominator"] else None,
        absolute_actual_denominator=denominator,
    )
    for level in LEVELS:
        valid = [r for r in rows if r.get(f"lower_{level}") is not None]
        result[f"interval_n_{level}"] = len(valid)
        result[f"coverage_{level}"] = fmean(r[f"lower_{level}"] <= r["actual"] <= r[f"upper_{level}"] for r in valid) if valid else None
        result[f"mean_width_{level}"] = fmean(r[f"upper_{level}"] - r[f"lower_{level}"] for r in valid) if valid else None
    return result


def matched(by_model):
    keyed = {name: {target_key(r): r for r in observed(rows)} for name, rows in by_model.items()}
    keys = set.intersection(*(set(r) for r in keyed.values())) if keyed else set()
    return {name: [rows[k] for k in sorted(keys)] for name, rows in keyed.items()}


def select_model(dev):
    min_origins = PROTOCOL["minimum_selection_origins"]
    allowed = {m: rows for m, rows in dev.items() if accuracy(rows)["origins"] >= min_origins}
    if not allowed:
        return "seasonal_naive", "FIXED_NAIVE_INSUFFICIENT_DEVELOPMENT", {}
    # Keep competitors with ample shared forecasts against the comparator.
    anchor = "seasonal_naive" if "seasonal_naive" in allowed else max(
        allowed, key=lambda m: (accuracy(allowed[m])["n"], -MODELS.index(m)))
    comparator_n = accuracy(allowed[anchor])["n"]
    for model in list(allowed):
        if model == anchor:
            continue
        pair = matched({anchor: allowed[anchor], model: allowed[model]})
        sample = accuracy(pair[model])
        if sample["n"] < .8 * comparator_n or sample["origins"] < min_origins:
            del allowed[model]
    common = matched(allowed)
    stats = {model: accuracy(rows) for model, rows in common.items()}
    if stats[anchor]["origins"] < min_origins:
        return anchor, "ANCHOR_INSUFFICIENT_COMMON_DEVELOPMENT", stats
    best = min(stat["mae"] for stat in stats.values())
    choice = next(model for model in MODELS if model in stats
                  and stats[model]["mae"] <= best * (1 + PROTOCOL["parsimony_tolerance"]))
    return choice, ("DEVELOPMENT_MATCHED_MAE" if len(stats) > 1 else "SINGLE_DEVELOPMENT_MODEL"), stats


def selections(predictions, identifiers):
    selection = {}
    report = []
    grouped = index((r for r in predictions if r["phase"] == "development"), ("series", "code", "scenario"))
    for key in identifiers:
        by_model = {group[0]: rows for group, rows in index(grouped.get(key, []), ("model",)).items()}
        model, status, stats = select_model(by_model)
        selection[key] = model
        subject = dict(zip(("series", "code", "scenario"), key))
        for candidate in MODELS:
            metrics = stats.get(candidate)
            report.append(dict(subject, model=candidate, selected=model == candidate, selection_status=status,
                               selection_model=model, common_sample=metrics is not None,
                               **(metrics or accuracy([]))))
    return selection, report


def empirical(predictions, group=("series", "code", "scenario", "model", "horizon")):
    pools = index((r for r in predictions if r["phase"] == "calibration" and r["actual"] is not None
                   and r["origin"] >= DEVELOPMENT_RELEASE), group)
    for row in predictions:
        pool = []
        if row["phase"] in {"confirmation", "evaluation", "future"}:
            key = tuple(row[f] for f in group)
            pool = [r for r in pools.get(key, []) if (
                r["origin"] < row["origin"] and r["target"] <= row["origin"]
                and (row["scenario"] == "reporting_cutoff" or r["target_simulated_availability"] <= row["origin"])
            )]
        row.update(calibration_n=len(pool), calibration_last_target=max((r["target"] for r in pool), default=None),
                   interval_status="INSUFFICIENT_INDEPENDENT_CALIBRATION",
                   lower_80=None, upper_80=None, lower_95=None, upper_95=None)
        if len(pool) < PROTOCOL["minimum_interval_origins"]:
            continue
        residuals = [r["actual"] - r["point"] for r in pool]
        q025, q10, q90, q975 = np.quantile(residuals, [.025, .10, .90, .975])
        row.update(lower_80=row["point"] + float(q10), upper_80=row["point"] + float(q90),
                   lower_95=row["point"] + float(q025), upper_95=row["point"] + float(q975),
                   interval_status=("EXPLORATORY_SMALL_CALIBRATION_SAMPLE"
                                    if len(pool) < PROTOCOL["minimum_interval_origins_for_larger_sample"]
                                    else "EMPIRICAL_CALIBRATION"))
    return predictions


def metric_table(rows, fields):
    return [dict(zip(fields, key), **accuracy(group)) for key, group in sorted(index(rows, fields).items())]


def comparable_models(rows):
    fields = ("series", "code", "scenario", "phase", "horizon")
    output = []
    scored_phases = {"development", "confirmation", "evaluation"}
    for key, group in sorted(index((r for r in rows if r["phase"] in scored_phases), fields).items()):
        by_model = {m[0]: g for m, g in index(group, ("model",)).items()}
        # Export each comparison against the baseline with its own exact footprint.
        if "seasonal_naive" not in by_model:
            continue
        for model in (m for m in MODELS if m != "seasonal_naive" and m in by_model):
            paired = matched({m: by_model[m] for m in ("seasonal_naive", model)})
            for candidate, subset in paired.items():
                output.append(dict(zip(fields, key), comparison_model=model, model=candidate, **accuracy(subset)))
    return output
