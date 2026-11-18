'use client';

import {useState} from 'react';
import {amount, pct, units, useForecast, type ChartRow, type Scenario, type Series, type Unit} from '../../../lib/forecast';
import {ForecastChart, LoadStatus} from '../forecast-shared';

const methods = {
  empirical: 'Original', conformal: 'Conformal temporal',
  block_bootstrap: 'Bootstrap por bloques', adaptive: 'Escalamiento adaptativo',
};
type Method = keyof typeof methods;
type Metric = {
  method: Method; level: number; sample: string;
  n_intervals: number; n_eligible: number; target_months: number;
  coverage: number | null; mean_width: number | null; median_width: number | null; score: number | null;
  pct_no_interval: number | null; max_calibration_n: number | null;
};
type Study = {
  schema_version: 1;
  status: 'AVAILABLE' | 'INSUFFICIENT_DATA'; protocol: string; observation_cutoff: string; unit: Unit;
  overview: Metric[]; matched: Metric[]; preview: ChartRow[];
  confirmation: {method: Method; level: string; confirmation_status: string}[];
};

function Metrics({rows, unit, label}: {rows: Metric[]; unit: Unit; label: string}) {
  return <div className="table-scroll" role="region" aria-label={label} tabIndex={0}>
    <table className="forecast-table">
      <thead><tr>{['Método', 'Nominal', 'Cobertura', 'Amplitud media', 'Amplitud mediana', 'Winkler',
        'Pares con intervalo', 'Meses objetivo', 'Sin intervalo', 'Residuos por ajuste (máx.)']
        .map(title => <th key={title} scope="col">{title}</th>)}</tr></thead>
      <tbody>{rows.map(r => <tr key={r.method + r.level}>
        <th scope="row">{methods[r.method]}</th><td>{r.level}%</td>
        <td>{pct(r.coverage)}</td><td>{amount(r.mean_width, unit)}</td><td>{amount(r.median_width, unit)}</td>
        <td>{amount(r.score, unit)}</td><td>{r.n_intervals} / {r.n_eligible}</td><td>{r.target_months}</td>
        <td>{pct(r.pct_no_interval === null ? null : r.pct_no_interval / 100)}</td><td>{r.max_calibration_n ?? '—'}</td>
      </tr>)}</tbody>
    </table>
  </div>;
}

export function UncertaintyView({series, scenario, code}: {series: Series; scenario: Scenario; code: string}) {
  const [horizon, setHorizon] = useState('0');
  const [method, setMethod] = useState<Method>('empirical');
  const [comparison, setComparison] = useState('all_available_methods');
  const query = new URLSearchParams({series, scenario, code, horizon, preview_horizon: horizon === '0' ? '1' : horizon, method});
  const {data, error, reload} = useForecast<Study>('/api/forecast/v3/uncertainty?' + query);
  const original = data?.overview.filter(r => r.sample === 'original_exact' && r.n_intervals) ?? [];
  const comparable = data?.overview.filter(r => r.sample === 'all_comparable') ?? [];
  const alternatives = comparable.filter(r => r.method !== 'empirical');
  const comparisons = [...new Set(data?.matched.map(r => r.sample) ?? [])];
  const selected = comparisons.includes(comparison) ? comparison : comparisons[0];
  const common = data?.matched.filter(r => r.sample === selected) ?? [];
  const hasBand = data?.preview.some(r => r.band80 || r.band95);
  return <>
    <section className="panel forecast-controls">
      <h2>Calibración de intervalos</h2>
      <p>Evaluación retrospectiva de abril de 2025 a septiembre de 2026 con los pronósticos puntuales congelados.</p>
      <div className="filters"><label>Horizonte de evaluación
        <select value={horizon} onChange={e => setHorizon(e.target.value)}>
          <option value="0">Todos (1 a 7 meses)</option>
          {Array.from({length: 7}, (_, i) => <option key={i} value={i+1}>{i+1} {i === 0 ? 'mes' : 'meses'}</option>)}
        </select>
      </label></div>
      {data && <p className="muted">{units[data.unit]} · Corte {data.observation_cutoff} · {data.protocol}</p>}
      <p className="forecast-warning">Intervalos exploratorios. Los horizontes se solapan y el rezago de publicación se simula. Un Winkler menor favorece intervalos estrechos que cubren el observado.</p>
    </section>
    {!data ? <LoadStatus error={error} reload={reload}/> : data.status === 'INSUFFICIENT_DATA'
      ? <section className="panel"><p>Datos insuficientes para evaluar esta selección.</p></section> : <>
        <section className="panel">
          <h2>Método original</h2>
          {original.length ? <Metrics rows={original} unit={data.unit} label="Métricas del método original"/> :
            <p>El método original no tiene intervalos evaluables en esta selección.</p>}
          {original.some(r => r.coverage !== null && r.coverage < r.level / 100) &&
            <p className="forecast-warning">La cobertura observada del método original quedó por debajo del nivel nominal en esta muestra.</p>}
        </section>
        <section className="panel">
          <h2>Comparación experimental</h2>
          {common.length > 0 && <>
            <label>Muestra de comparación <select value={selected} onChange={e => setComparison(e.target.value)}>
              {comparisons.map(s => <option key={s} value={s}>{s === 'all_available_methods'
                ? 'Pares comunes a todos los métodos disponibles' : methods[s as Method] + ' y original'}</option>)}
            </select></label>
            <Metrics rows={common} unit={data.unit} label="Métricas sobre pares comunes"/>
          </>}
          {common.length === 0 && <p>No hay intervalos alternativos comparables para esta selección.</p>}
          {alternatives.some(r => !r.n_intervals) && <p className="muted">Calibración insuficiente en
            {' '}{alternatives.filter(r => !r.n_intervals).map(r => methods[r.method] + ' ' + r.level + '%').join(' · ')}.</p>}
          {comparable.some(r => r.n_intervals) && <details className="monthly-data">
            <summary>Disponibilidad sobre todos los pares comparables</summary>
            <Metrics rows={comparable.filter(r => r.n_intervals > 0)} unit={data.unit} label="Disponibilidad por método"/>
          </details>}
          {data.confirmation.some(r => r.confirmation_status === 'PASSED_EXPLORATORY_GATE') &&
            <p className="muted">Cumplieron la regla exploratoria en confirmación
              {' '}{data.confirmation.filter(r => r.confirmation_status === 'PASSED_EXPLORATORY_GATE')
                .map(r => methods[r.method] + ' ' + r.level + '%').join(' · ')}.</p>}
        </section>
        <section className="panel">
          <h2>Intervalos sobre el histórico evaluado</h2>
          <div className="filters"><label>Método para el gráfico
            <select value={method} onChange={e => setMethod(e.target.value as Method)}>
              {Object.entries(methods).map(([value, title]) => <option key={value} value={value}>{title}</option>)}
            </select>
          </label></div>
          <p className="muted">Evaluación a {horizon === '0' ? '1' : horizon} mes(es) · {methods[method]}.</p>
          {hasBand ? <ForecastChart rows={data.preview} unit={data.unit} cutoff={data.observation_cutoff}/> :
            <p>Sin intervalos para este método y horizonte.</p>}
        </section>
      </>}
  </>;
}
