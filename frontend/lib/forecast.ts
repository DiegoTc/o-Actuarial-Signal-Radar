import {useEffect, useState} from 'react';
import {request} from './data';

export type Series = 'Nacional' | 'Extranjera' | 'Combinado';
export type Scenario = 'reporting_cutoff' | 'lag_aware';
export type Unit = 'HNL' | 'CNBS_PUBLISHED_UNIT_UNVERIFIED' | 'PROVISIONAL_HNL_EQUIVALENT';
export type Bands = Record<'80' | '95', [number, number] | null>;

export const units: Record<Unit, string> = {
  HNL: 'Lempiras (HNL)',
  CNBS_PUBLISHED_UNIT_UNVERIFIED: 'Unidad publicada por CNBS · pendiente de confirmación',
  PROVISIONAL_HNL_EQUIVALENT: 'HNL equivalente provisional — pendiente de confirmación de unidad CNBS',
};
export const seriesLabels: Record<Series, string> = {Nacional: 'Nacional', Extranjera: 'Extranjera', Combinado: 'Combinado provisional'};
export const scenarios: Record<Scenario, string> = {reporting_cutoff: 'Reporting cutoff', lag_aware: 'Lag-aware'};
export const modelNames: Record<string, string> = {
  seasonal_naive: 'Seasonal Naive',
  trend_seasonality: 'Tendencia + estacionalidad',
  holt_winters: 'Holt-Winters',
  sarima: 'SARIMA',
};
export const methodNames: Record<string, string> = {top_down: 'Top-down', bottom_up: 'Bottom-up', reconciled: 'Reconciliación'};
export const timingNames: Record<string, string> = {
  RETROSPECTIVE_COMPLETED_AT_EXECUTION: 'Retrospectivo · período cerrado al ejecutar',
  TARGET_MONTH_IN_PROGRESS_AT_EXECUTION: 'Mes en curso al ejecutar',
  FUTURE_TARGET_AT_EXECUTION: 'Mes futuro al ejecutar',
  RETROSPECTIVE_BEFORE_INFORMATION_SET: 'Comparación retrospectiva',
  RETROSPECTIVE_BEFORE_EXECUTION: 'Período anterior a la ejecución',
  TARGET_NOT_COMPLETED_AT_EXECUTION: 'Período abierto al ejecutar',
};

export type Institution = {code: string; name: string; first: string; last: string};
export type Roster = {reporters: string[]; contributors: string[]; missing_since_prior: string[]};
export type Observation = {date: string; value: number | null; quality_flags?: string[]; name?: string | null; coverage?: Record<string, Roster>};
export type Estimate = {date: string; value: number | null; interval: Bands; timing: string;
  status?: string; observed?: number | null; simulated_availability?: string; calibration_n?: number | null};
export type Metrics = {n: number; origins: number; unique_targets: number; first_target: string | null; last_target: string | null;
  mae: number | null; rmse: number | null; wape_pct: number | null; interval_n_80: number; interval_n_95: number;
  coverage_80: number | null; coverage_95: number | null};
export type Metadata = {schema_version: 1; execution: string; observation_cutoff: string; targets: string[];
  local_monitoring?: boolean; local_uncertainty?: boolean; local_executive?: boolean; snapshot: {snapshot_id: string; sha256: string; download_timestamp: string}; validation_status: string};
export type Forecast = {schema_version: 1; series: Series; unit: Unit; scenario: Scenario; name: string; code: string;
  cutoff: string; last_observed: string | null; execution: string; training_cutoff: string; training_start: string | null;
  training_n: number | null; training_gaps: number | null; eligible: boolean; model: string | null;
  eligibility_status: string; selection_status: string; roster: string[];
  history: Observation[]; forecasts: Estimate[]; evaluation: Metrics | null;
  profile: {observed_n: number; unavailable_n: number; negative_n: number; names: string[]}};
export type Comparison = {schema_version: 1; unit: Unit; status: string; missing_leaves: string[];
  methods: (Metrics & {method: string})[]};
export type Legacy = {schema_version: 1; unit: Unit; scenario: Scenario; model: string; recommended_model: string; models: string[];
  cutoff: string; training_cutoff: string; execution: string; history: Observation[]; forecasts: Estimate[];
  method_v1: string; method_v2: string; comparison_v1: {model: string; split: string; n: number; mae: number}[];
  comparison_v2: {model: string; n: number; mae: number}[]};

const currency = new Intl.NumberFormat('es-HN', {minimumFractionDigits: 2, maximumFractionDigits: 2});
const percent = new Intl.NumberFormat('es-HN', {style: 'percent', minimumFractionDigits: 1, maximumFractionDigits: 1});
const compact = new Intl.NumberFormat('es-HN', {notation: 'compact', maximumFractionDigits: 1});
export function amount(value: number | null, unit: Unit) {
  return value === null ? '—' : (unit === 'HNL' ? 'L ' : '') + currency.format(value);
}
export const pct = (value: number | null) => value === null ? '—' : percent.format(value);
export const shortAmount = (value: number) => compact.format(value);

export type ChartRow = {date: string; observed: number | null; point: number | null; band80: Bands['80']; band95: Bands['95']; timing?: string};
export function chartData(history: Observation[], forecasts: Estimate[], all: boolean): ChartRow[] {
  const byDate = new Map<string, ChartRow>();
  for (const row of all ? history : history.slice(-24)) {
    byDate.set(row.date, {date: row.date, observed: row.value, point: null, band80: null, band95: null});
  }
  for (const row of forecasts) {
    byDate.set(row.date, {date: row.date, observed: row.observed ?? byDate.get(row.date)?.observed ?? null,
      point: row.value, band80: row.interval['80'], band95: row.interval['95'], timing: row.timing});
  }
  return [...byDate.values()].sort((a, b) => a.date.localeCompare(b.date));
}

export function useForecast<T extends {schema_version: 1}>(url: string | null) {
  const [result, setResult] = useState<{url: string; data?: T; error?: string}>();
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    if (!url) return;
    const abort = new AbortController();
    request(url, {signal: abort.signal}).then((data: T) => {
      if (data?.schema_version !== 1) throw new Error('INVALID_RESPONSE');
      if (!abort.signal.aborted) setResult({url, data});
    }).catch((error: Error) => {
      if (!abort.signal.aborted) setResult({url, error: error.message});
    });
    return () => abort.abort();
  }, [url, retry]);
  return {data: result?.url === url ? result?.data : undefined, error: result?.url === url ? result?.error : undefined,
    reload: () => {setResult(undefined); setRetry(n => n + 1);}};
}
