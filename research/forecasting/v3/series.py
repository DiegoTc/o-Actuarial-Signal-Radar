"""V3 monthly accounting series by currency classification, without FX conversion."""
import calendar
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, localcontext

from preprocessing.prepare import parse_saldo
from preprocessing.semantics import derive_rows, exact_difference, previous_date, row_key

LINE = ("Seguros Generales", "Vehículos Automotores")
CURRENCIES = {"1": ("national", "Nacional"), "2": ("foreign", "Extranjera")}
OCTOBER = "2026-10-31"
MINIMUM_CONTIGUOUS_MONTHS = 48
FX_FLAG = "foreign_unit_and_fx_treatment_unverified"


def in_scope(row):
    return (row["parent_line"], row["line"]) == LINE


def valid_period(report_date):
    if not report_date:
        return False
    day = date.fromisoformat(report_date)
    return day.day == calendar.monthrange(day.year, day.month)[1]


def month_ends(start, end):
    year, month = map(int, start[:7].split("-"))
    while True:
        current = date(year, month, calendar.monthrange(year, month)[1]).isoformat()
        if current > end:
            break
        yield current
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)


def exact_sum(values):
    values = list(values)
    if not values:
        return None
    integer_places = max(v.adjusted() + 1 for v in values)
    decimal_places = max(0, max(-v.as_tuple().exponent for v in values))
    with localcontext() as context:
        context.prec = max(28, integer_places + decimal_places + len(str(len(values))) + 2)
        return sum(values, Decimal(0))


def foreign_increment(row, index):
    result = dict(row, saldo_reported=row["saldo"], saldo_monthly_derived=None,
                  prior_report_date=None, prior_saldo_reported=None)
    flags = [FX_FLAG, "provisional_calendar_year_difference"]
    status = ""
    if not valid_period(row["report_date"]):
        status = "blocked_invalid_or_non_month_end"
    elif not row["institution_code"] or row["currency"] != "Extranjera":
        status = "blocked_invalid_identity_or_currency_label"
    elif len(index[row_key(row)]) != 1:
        status = "blocked_duplicate_key"
    elif not row["saldo"]:
        status = "blocked_invalid_reported_saldo"
    else:
        amount = parse_saldo(row["saldo"])
        if row["report_date"][5:7] == "01":
            result["saldo_monthly_derived"] = amount
            status = "derived_january"
        else:
            prior_date = previous_date(row["report_date"])
            candidates = index.get((prior_date, *row_key(row)[1:]), [])
            if not candidates:
                status = "blocked_missing_prior_month"
            elif len(candidates) != 1:
                status = "blocked_ambiguous_prior_month"
            else:
                prior = candidates[0]
                result.update(prior_report_date=prior_date, prior_saldo_reported=prior["saldo"])
                if prior["institution"] != row["institution"]:
                    flags.append("institution_label_change_same_code")
                if prior["currency"] != row["currency"] or not prior["saldo"]:
                    status = "blocked_invalid_prior_saldo_or_currency_label"
                else:
                    result["saldo_monthly_derived"] = exact_difference(amount, parse_saldo(prior["saldo"]))
                    status = "derived_consecutive_month"
    if result["saldo_monthly_derived"] is not None and result["saldo_monthly_derived"] < 0:
        flags.append("negative_increment_review")
    return dict(result, saldo_derivation_status=status, saldo_derivation_flags=";".join(flags))


def detail_rows(prepared, policy):
    selected = [row for row in prepared if in_scope(row)]
    index = defaultdict(list)
    for row in prepared:
        index[row_key(row)].append(row)
    national = {r["source_row"]: r for r in derive_rows(prepared, "siniestros", policy)}
    details = []
    for row in selected:
        if row["currency_code"] == "2":
            detail = foreign_increment(row, index)
        elif row["source_row"] in national:
            detail = national[row["source_row"]]
        else:
            detail = dict(row, saldo_reported=row["saldo"], saldo_monthly_derived=None,
                          prior_report_date=None, prior_saldo_reported=None,
                          saldo_derivation_status="blocked_unexpected_currency_classification",
                          saldo_derivation_flags="")
        amount = detail["saldo_monthly_derived"]
        details.append(dict(detail, saldo_monthly_derived=Decimal(amount) if amount not in (None, "") else None))
    return details


def institution_rows(details, snapshot_id):
    by_month = defaultdict(list)
    by_institution = defaultdict(set)
    for row in details:
        month, code = row["report_date"], row["institution_code"]
        if not valid_period(month) or not code:
            continue
        by_month[month, code].append(row)
        by_institution[code].add(month)
    results = []
    for code, reported in sorted(by_institution.items()):
        last_names = ()
        for month in month_ends(min(reported), max(reported)):
            source = by_month[month, code]
            current_names = tuple(sorted({row["institution"] for row in source if row["institution"]}))
            flags = {FX_FLAG}
            if not current_names:
                flags.add("institution_name_not_observed")
            if current_names and last_names and current_names != last_names:
                flags.add("institution_label_change_same_code")
            if len(current_names) > 1:
                flags.add("multiple_institution_labels_same_month")
            if current_names:
                last_names = current_names
            result = {
                "report_date": month, "institution_code": code,
                "institution_name": " | ".join(current_names),
                "combined_monthly_HNL": None, "source_snapshot": snapshot_id,
            }
            for raw_code, (field, _) in CURRENCIES.items():
                candidates = [row for row in source if row["currency_code"] == raw_code]
                if len(candidates) == 1:
                    status = candidates[0]["saldo_derivation_status"]
                    value = candidates[0]["saldo_monthly_derived"]
                else:
                    status = "missing_report" if not candidates else "blocked_duplicate_key"
                    value = None
                result[f"{field}_monthly"] = value
                result[f"{field}_status"] = status
                result[f"{field}_source_rows"] = ";".join(r["source_row"] for r in candidates)
                if value is None:
                    flags.add(f"{field}:{status}")
                for row in candidates:
                    for item in ("quality_flags", "saldo_derivation_flags"):
                        flags.update(f"{field}:{flag}" for flag in row[item].split(";") if flag)
            flags.update(row["saldo_derivation_status"] for row in source if row["currency_code"] not in CURRENCIES)
            results.append(dict(result, quality_flags=";".join(sorted(flags))))
    return sorted(results, key=lambda row: (row["report_date"], row["institution_code"]))


def market_rows(institutions, start, end, snapshot_id):
    groups = defaultdict(list)
    for row in institutions:
        groups[row["report_date"]].append(row)
    result = []
    previous_reporters = {}
    for month in month_ends(start, end):
        group = groups[month]
        flags = {FX_FLAG}
        out = {"report_date": month, "source_snapshot": snapshot_id, "combined_monthly_HNL": None}
        for field, _ in CURRENCIES.values():
            included = {r["institution_code"]: r[f"{field}_monthly"] for r in group if r[f"{field}_monthly"] is not None}
            reported = {r["institution_code"] for r in group if r[f"{field}_source_rows"]}
            previous = previous_reporters.get(field, reported)
            missing = previous - reported
            blocked = reported - included.keys()
            out[f"{field}_monthly"] = exact_sum(included.values())
            out[f"{field}_contributing_codes"] = ";".join(sorted(included))
            out[f"{field}_reported_codes"] = ";".join(sorted(reported))
            out[f"{field}_blocked_codes"] = ";".join(sorted(blocked))
            out[f"{field}_missing_since_prior_month"] = ";".join(sorted(missing))
            if reported != previous:
                flags.add(f"{field}:reporter_set_changed")
            if missing or blocked:
                flags.add(f"{field}:partial_reporter_coverage")
            if not included:
                flags.add(f"{field}:no_eligible_contributors")
            flags.update(flag for r in group if r["institution_code"] in included
                         for flag in r["quality_flags"].split(";") if flag.startswith(f"{field}:"))
            previous_reporters[field] = reported
        result.append(dict(out, quality_flags=";".join(sorted(flags))))
    return result


def coverage_rows(institutions, market_end):
    groups = defaultdict(list)
    for row in institutions:
        groups[row["institution_code"]].append(row)
    results = []
    for code, group in sorted(groups.items()):
        for field, currency in CURRENCIES.values():
            reports = [row["report_date"] for row in group if row[f"{field}_source_rows"]]
            usable = [row["report_date"] for row in group if row[f"{field}_monthly"] is not None]
            present = set(reports)
            missing = [month for month in month_ends(reports[0], reports[-1]) if month not in present] if reports else []
            streak = longest = 0
            usable_set = set(usable)
            for month in month_ends(group[0]["report_date"], market_end):
                streak = streak + 1 if month in usable_set else 0
                longest = max(streak, longest)
            results.append({
                "institution_code": code, "currency": currency,
                "institution_names": " | ".join(sorted({name for r in group for name in r["institution_name"].split(" | ") if name})),
                "first_report_date": reports[0] if reports else None, "last_report_date": reports[-1] if reports else None,
                "reported_months": len(reports), "usable_months": len(usable),
                "blocked_months": len(reports) - len(usable), "internal_missing_months": len(missing),
                "internal_missing_dates": ";".join(missing), "longest_contiguous_usable_months": longest,
                "contiguous_usable_through_latest_month": streak,
                "passes_history_screen": streak >= MINIMUM_CONTIGUOUS_MONTHS,
            })
    return results


def quality_report(details, institutions, market, coverage):
    keys = Counter(row_key(row) for row in details)
    duplicate_keys = [dict(key=key, rows=n) for key, n in sorted(keys.items()) if n > 1]
    return {
        "selected_source_rows": len(details), "duplicate_source_keys": duplicate_keys,
        "institution_months": len(institutions), "market_months": len(market),
        "derivation_status_counts": {
            label: dict(Counter(r["saldo_derivation_status"] for r in details if r["currency_code"] == code))
            for code, (_, label) in CURRENCIES.items()
        },
        "negative_increments": {
            label: sum(r["currency_code"] == code and r["saldo_monthly_derived"] is not None
                       and r["saldo_monthly_derived"] < 0 for r in details)
            for code, (_, label) in CURRENCIES.items()
        },
        "name_change_institution_months": sum("institution_label_change" in r["quality_flags"] for r in institutions),
        "codes_with_internal_reporting_gaps": {
            label: [r["institution_code"] for r in coverage if r["currency"] == label and r["internal_missing_months"]]
            for _, label in CURRENCIES.values()
        },
        "minimum_contiguous_months_screen": MINIMUM_CONTIGUOUS_MONTHS,
        "passes_history_screen": {
            label: [r["institution_code"] for r in coverage if r["currency"] == label and r["passes_history_screen"]]
            for _, label in CURRENCIES.values()
        },
        "combined_HNL_status": "blocked_foreign_unit_unverified",
    }
