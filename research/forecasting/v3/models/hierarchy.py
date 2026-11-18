"""Coherent forecasts over the origin's documented reporting roster."""
import math
from collections import defaultdict
from statistics import fmean

from research.forecasting.audit import add_months
from research.forecasting.v3.models.evaluation import DEVELOPMENT_RELEASE, accuracy, index, matched
from research.forecasting.v3.models.inputs import CUTOFF, KINDS, MARKET, PROTOCOL, eligible_end, month_ends

METHODS = ("top_down", "bottom_up", "reconciled")


def leaves(kind, market_details, month):
    classes = ("Nacional", "Extranjera") if kind == "Combinado" else (kind,)
    return {(side, code) for side in classes for code in market_details[month][side][1]}


def roster_text(entries):
    return ";".join(f"{kind}:{code}" for kind, code in sorted(entries))


def shares(panel, entries, end):
    totals = dict.fromkeys(sorted(entries), 0.)
    used = []
    for month in month_ends(add_months(end, -11), end):
        vector = {key: panel[key[0]][key[1]].get(month) for key in totals}
        if not vector or any(value is None for value in vector.values()):
            continue
        used.append(month)
        for key, value in vector.items():
            totals[key] += float(value)
    denominator = math.fsum(totals.values())
    if len(used) < 6 or abs(denominator) < PROTOCOL["min_wape_denominator"]:
        return None, used
    return {key: total / denominator for key, total in totals.items()}, used


def vectors(direct, proportions, independent, entries):
    results = {}
    if direct is not None and proportions is not None:
        results["top_down"] = {k: direct * w for k, w in proportions.items()}
    if entries and set(independent) == entries:
        results["bottom_up"] = independent
    if "top_down" in results and "bottom_up" in results:
        results["reconciled"] = {key: (results["top_down"][key] + independent[key]) / 2 for key in sorted(entries)}
    return results


def hierarchy(predictions, choices, panel, market_details):
    selected = [r for r in predictions if r["model"] == choices[(r["series"], r["code"], r["scenario"])]
                and r["phase"] != "development" and r["origin"] >= DEVELOPMENT_RELEASE]
    lookup = {(r["series"], r["code"], r["scenario"], r["origin"], r["target"]): r for r in selected}
    attempts, forecasts, sensitivity = [], [], []
    for group, rows in sorted(index(selected, ("scenario", "origin", "target")).items()):
        scenario, origin, target = group
        end = eligible_end(origin, scenario)
        for kind in KINDS:
            direct = lookup.get((kind, MARKET, *group))
            entries = leaves(kind, market_details, end)
            template = direct or rows[0]
            independent = {}
            for side, code in sorted(entries):
                candidate = lookup.get((side, code, *group))
                if candidate is not None:
                    independent[side, code] = candidate["point"]
            weights, shares_months = shares(panel, entries, end)
            estimates = vectors(direct["point"] if direct is not None else None, weights, independent, entries)
            target_entries = leaves(kind, market_details, target) if target <= CUTOFF else set()
            matched_roster = target_entries == entries
            market_actual = panel[kind][MARKET].get(target) if matched_roster else None
            scope = "PROVISIONAL_REPORTED_CLASSES_ONLY" if kind == "Combinado" else "CNBS_REPORTING_ROSTER"
            base = dict(series=kind, scenario=scenario, origin=origin, target=target, horizon=template["horizon"],
                        phase=template["phase"], latest_allowed_observation=end,
                        target_simulated_availability=template["target_simulated_availability"],
                        roster=roster_text(entries), target_roster=roster_text(target_entries),
                        roster_size=len(entries), predicted_leaf_count=len(independent),
                        scope_status=scope, observed_coverage=("UNCHANGED" if matched_roster else
                            "NO_OBSERVATION_AFTER_CUTOFF" if target > CUTOFF else "ROSTER_CHANGED"))
            for method in METHODS:
                vector = estimates.get(method)
                if vector is None:
                    reasons = []
                    if method != "bottom_up" and direct is None:
                        reasons.append("NO_SELECTED_DIRECT_FORECAST")
                    if method != "bottom_up" and weights is None:
                        reasons.append("INSUFFICIENT_PAIRED_SHARE_HISTORY")
                    if method != "top_down" and set(independent) != entries:
                        reasons.append("INCOMPLETE_INDEPENDENT_COHORT")
                    status = ";".join(reasons) or "NO_ELIGIBLE_ROSTER"
                else:
                    status = "FORECAST"
                attempts.append(dict(base, method=method, status=status, share_months=len(shares_months),
                                     missing_leaves=roster_text(entries - independent.keys())))
                if vector is None:
                    continue
                aggregate = math.fsum(vector.values())
                total_base = direct["point"] if direct is not None else None
                expected = (total_base if method == "top_down" else math.fsum(independent.values())
                            if method == "bottom_up" else (total_base + math.fsum(independent.values())) / 2)
                if not math.isclose(aggregate, expected, rel_tol=1e-11, abs_tol=1e-7):
                    raise ValueError("Incoherent forecast sum")
                forecasts.append(dict(base, code=MARKET, model=method, point=aggregate,
                                      actual=float(market_actual) if market_actual is not None else None,
                                      coherence_gap=aggregate - expected))
                by_code = defaultdict(list)
                for (side, code), point in vector.items():
                    by_code[code].append(point)
                for code, components in sorted(by_code.items()):
                    valid = kind != "Combinado" or len(components) == 2
                    actual = panel[kind][code].get(target) if matched_roster and valid else None
                    forecasts.append(dict(base, code=code, model=method, point=math.fsum(components),
                                          actual=float(actual) if actual is not None else None,
                                          scope_status=scope if valid else "ONE_CLASS_COMPONENT_ONLY",
                                          coherence_gap=None))
            if origin == CUTOFF and scenario == "reporting_cutoff":
                for side, code in sorted(independent):
                    partial = math.fsum(value for key, value in independent.items() if key != (side, code))
                    sensitivity.append(dict(base, omitted_class=side, omitted_code=code,
                                            partial_independent_sum=partial, omitted_point=independent[side, code],
                                            status="PARTIAL_EXPERIMENT_NEVER_FULL_MARKET"))
    return forecasts, attempts, sensitivity


def hierarchy_matched(rows):
    fields = ("series", "code", "scenario", "phase", "horizon")
    comparable = []
    for key, group in sorted(index(rows, fields).items()):
        methods = {m[0]: entries for m, entries in index(group, ("model",)).items()}
        if set(methods) != set(METHODS):
            continue
        for method, sample in matched(methods).items():
            if sample:
                comparable.append(dict(zip(fields, key), method=method, **accuracy(sample)))
    return comparable


def hierarchy_summary(rows):
    fields = ("series", "code", "scenario", "phase")
    output = []
    for key, group in sorted(index(rows, fields).items()):
        all_methods = {m[0]: rs for m, rs in index(group, ("model",)).items()}
        if set(all_methods) != set(METHODS):
            continue
        samples = matched(all_methods)
        for method, sample in samples.items():
            if not sample:
                continue
            same_target = index(sample, ("target", "roster"))
            revisions = []
            for members in same_target.values():
                members.sort(key=lambda r: r["origin"])
                revisions.extend(abs(b["point"] - a["point"]) for a, b in zip(members, members[1:])
                                 if add_months(a["origin"], 1) == b["origin"])
            gaps = [abs(r["coherence_gap"]) for r in sample if r["coherence_gap"] is not None]
            output.append(dict(zip(fields, key), method=method, **accuracy(sample),
                successive_revision_n=len(revisions), mean_absolute_forecast_revision=fmean(revisions) if revisions else None,
                max_absolute_coherence_gap=max(gaps, default=None)))
    return output
