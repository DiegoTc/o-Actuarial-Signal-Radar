"""Local read-only projection of immutable V3 monitoring evaluations."""
import json
import re
from pathlib import Path

from dashboard.forecast import (
    ForecastArtifactError, ForecastInstitutionNotFound, ForecastQueryError, ROOT, SCENARIOS, VALUES, checked, options,
)

MONITOR_ROUTE = "/api/forecast/v3/monitoring"


class ForecastMonitoring:
    def __init__(self, root=ROOT):
        self.store = Path(root) / ".local/forecast-v3-monitoring"

    def read_state(self):
        try:
            return json.loads((self.store / "state.json").read_bytes())
        except FileNotFoundError:
            return None

    def read_evaluation(self, selected):
        if not re.fullmatch(r"(?:baseline-september-2026|cnbs-[A-Za-z0-9-]+)", selected["id"]):
            raise ForecastArtifactError("Invalid stored evaluation ID")
        version = json.loads(checked(self.store / "versions" / (selected["id"] + ".json"), selected["sha256"]))
        if version["snapshot"]["sha256"] != selected["snapshot_sha256"]:
            raise ForecastArtifactError("Monitoring version does not match snapshot")
        return version

    def latest_evaluation(self):
        state = self.read_state()
        return self.read_evaluation(state["versions"][-1]) if state is not None else None

    def get(self, query):
        params = options(query, ("code", "series", "scenario", "version"))
        series, scenario, code = (params.get(key, default) for key, default in (
            ("series", "Nacional"), ("scenario", SCENARIOS[0]), ("code", "MERCADO"),
        ))
        if series not in VALUES or scenario not in SCENARIOS or not re.fullmatch(r"MERCADO|\d{4}", code):
            raise ForecastQueryError("Invalid monitoring filters")
        state = self.read_state()
        if state is None:
            return {"schema_version": 1, "status": "NOT_INITIALIZED"}
        versions = state["versions"]
        selected = next((r for r in versions if r["id"] == params.get("version", versions[-1]["id"])), None)
        if selected is None:
            raise ForecastQueryError("Unknown monitoring version")
        version = self.read_evaluation(selected)
        matching = [r for r in version["rows"] if (r["series"], r["scenario"]) == (series, scenario)]
        rows = [r for r in matching if r["code"] == code]
        if not rows:
            raise ForecastInstitutionNotFound(code)
        observations = [r for r in version["observations"] if (r["code"], r["series"]) == (code, series)]
        revisions = [r for r in version["monthly_changes"] if r["series"] == series and r["classification"] == "HISTORICAL_REVISION"]
        raw_revisions = [r for r in version["raw_changes"] if r["in_forecast_scope"]
                         and r["change_type"] != "NEW_REPORTING_PERIOD_RECORD"
                         and (series == "Combinado" or r["currency_code"] == ("1" if series == "Nacional" else "2"))]
        return dict(schema_version=1, status="AVAILABLE", series=series, scenario=scenario, code=code,
                    unit=VALUES[series][1], query=state["latest"], versions=versions, selected=selected,
                    rows=rows, peers=[r for r in matching if r["code"] != "MERCADO"], observations=observations,
                    revisions=revisions, raw_revisions=raw_revisions)
