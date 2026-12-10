'use client';

import {useState} from 'react';
import Link from 'next/link';
import {
  amount, chartData, methodNames, modelNames, pct, scenarios, seriesLabels, units, useForecast,
  type Comparison, type Forecast, type Institution, type Metadata, type Scenario, type Series,
} from '../../../lib/forecast';
import {ForecastChart, ForecastShell, ForecastTable, LoadStatus} from '../forecast-shared';
import {MonitoringView} from './monitoring-view';
import {UncertaintyView} from './uncertainty-view';

const api = '/api/forecast/v3';
const sideLabels: Record<string, string> = {national: 'Nacional', foreign: 'Extranjera'};
const statusText: Record<string, string> = {
  INSUFFICIENT_DATA: 'Historia consecutiva insuficiente para ajustar el modelo.',
  TRAINING_CUTOFF_MISSING_OR_BLOCKED: 'El último período permitido por el escenario carece de un saldo mensual elegible.',
  MODEL_FIT_FAILED: 'El ajuste del modelo seleccionado no convergió o produjo un resultado inválido.',
  TARGET_MODEL_INPUT_UNAVAILABLE: 'Faltan observaciones requeridas por el modelo seleccionado.',
  NO_SELECTED_FORECAST: 'La combinación seleccionada carece de pronósticos guardados.',
};

function MetricPanel({data}: {data: Forecast}) {
  const m = data.evaluation;
  const low = m && ((m.coverage_80 !== null && m.coverage_80 < .80) || (m.coverage_95 !== null && m.coverage_95 < .95));
  return <section className="panel">
    <h2>Evaluación retrospectiva</h2>
    {m && m.n > 0 ? <>
      <dl className="facts forecast-facts">
        <div><dt>MAE</dt><dd>{amount(m.mae, data.unit)}</dd></div>
        <div><dt>RMSE</dt><dd>{amount(m.rmse, data.unit)}</dd></div>
        <div><dt>WAPE</dt><dd>{pct(m.wape_pct === null ? null : m.wape_pct / 100)}</dd></div>
        <div><dt>Pares origen–período</dt><dd>{m.n}</dd></div>
        <div><dt>Cobertura empírica del 80%</dt><dd>{pct(m.coverage_80)} <small>n={m.interval_n_80}</small></dd></div>
        <div><dt>Cobertura empírica del 95%</dt><dd>{pct(m.coverage_95)} <small>n={m.interval_n_95}</small></dd></div>
      </dl>
      {low && <p className="forecast-warning" role="note">La cobertura empírica de esta evaluación quedó por debajo de la cobertura nominal.</p>}
    </> : <p className="muted">No hay métricas de evaluación comparables para esta selección.</p>}
    <p className="muted">Los intervalos son exploratorios. Los períodos con calibración insuficiente quedan sin límites.</p>
  </section>;
}

function CoveragePanel({data}: {data: Forecast}) {
  const last = data.history.find(r => r.date === data.last_observed);
  const groups = last?.coverage;
  return <section className="panel">
    <h2>Calidad y cobertura</h2>
    <dl className="facts forecast-facts">
      <div><dt>Meses con dato</dt><dd>{data.profile.observed_n}</dd></div>
      <div><dt>Meses sin dato utilizable</dt><dd>{data.profile.unavailable_n}</dd></div>
      <div><dt>Movimientos negativos conservados</dt><dd>{data.profile.negative_n}</dd></div>
      <div><dt>Meses utilizados en el ajuste</dt><dd>{data.training_start ? data.training_n : '—'}</dd></div>
      {data.training_start && <div><dt>Inicio del entrenamiento</dt><dd>{data.training_start}</dd></div>}
      {data.profile.names.length > 1 && <div><dt>Nombres históricos del mismo código</dt><dd>{data.profile.names.join(' · ')}</dd></div>}
    </dl>
    {groups && <>
      <p className="muted">La cobertura corresponde a las instituciones reportadas por la CNBS para cada clasificación. El padrón legal completo sigue sin verificarse.</p>
      <div className="forecast-roster">
        {Object.entries(groups).map(([side, roster]) => <div key={side}>
          <strong>{sideLabels[side]}</strong>
          <p>{roster.contributors.length} con aporte utilizable de {roster.reporters.length} reportadas · {last?.date}</p>
          <p className="muted">{roster.contributors.join(', ') || '—'}</p>
        </div>)}
      </div>
      <details><summary>Cohorte al corte de entrenamiento</summary><p>{data.roster.join(' · ') || '—'}</p></details>
    </>}
    <details className="monthly-data">
      <summary>Ver histórico mensual y banderas de calidad</summary>
      <div className="table-scroll" role="region" aria-label="Histórico mensual" tabIndex={0}><table className="forecast-table">
        <thead><tr><th scope="col">Mes</th><th scope="col">Observado</th><th scope="col">Cobertura y calidad</th></tr></thead>
        <tbody>{data.history.toReversed().map(r => <tr key={r.date}>
          <th scope="row">{r.date}</th><td>{amount(r.value, data.unit)}</td>
          <td>{r.coverage && Object.entries(r.coverage).map(([side, c]) =>
            <small key={side}>{sideLabels[side]} · {c.contributors.length}/{c.reporters.length} con aporte
              {c.missing_since_prior.length > 0 && ' · ausentes respecto al mes anterior: ' + c.missing_since_prior.join(', ')}</small>)}
            {r.value === null && <small>Mes sin dato utilizable</small>}
            {!!r.quality_flags?.length && <small>{r.quality_flags.join(' · ')}</small>}</td>
        </tr>)}</tbody>
      </table></div>
    </details>
  </section>;
}

function TimelineFacts({data}: {data: Forecast}) {
  return <dl className="facts forecast-facts">
        <div><dt>Último mes observado</dt><dd>{data.last_observed ?? '—'}</dd></div>
        <div><dt>Corte elegible para entrenamiento</dt><dd>{data.training_cutoff}</dd></div>
        <div><dt>Fecha de ejecución · hora de Honduras</dt><dd>{data.execution.slice(0, 10)} · {data.execution.slice(11, 16)}</dd></div>
      </dl>;
}

function ForecastDetails({data}: {data: Forecast}) {
  const [all, setAll] = useState(false);
  const chart = chartData(data.history, data.forecasts, all);
  return <>
    <section className="panel forecast-heading">
      <div className="section-top">
        <div><h2>{data.code === 'MERCADO' ? 'Mercado reportado por CNBS' : data.code + ' · ' + data.name}</h2>
          <p className="muted">{data.code === 'MERCADO' ? 'Pronóstico directo del agregado' : 'Pronóstico individual'} · {data.model ? modelNames[data.model] : 'Sin modelo disponible'}</p>
        </div>
        <p className="forecast-unit">{units[data.unit]}</p>
      </div>
      {data.series === 'Combinado' && <p className="forecast-warning">El modelo se ajustó a la serie combinada. Su pronóstico puede diferir de la suma de las estimaciones de Nacional y Extranjera.</p>}
      <TimelineFacts data={data}/>
      {!data.eligible && <p className="forecast-warning" role="note"><strong>Sin pronóstico disponible.</strong> {statusText[data.eligibility_status]}</p>}
      {data.eligible && data.selection_status === 'FIXED_NAIVE_INSUFFICIENT_DEVELOPMENT' &&
        <p className="muted">Seasonal Naive fue la referencia predefinida por falta de muestra de desarrollo comparable.</p>}
    </section>
    <section className="panel">
      <div className="section-top">
        <h2>Observado y pronóstico mensual</h2>
        <button className="language" onClick={() => setAll(current => !current)} aria-pressed={all}>
          {all ? 'Mostrar últimos 24 meses' : 'Mostrar todo el histórico'}
        </button>
      </div>
      <ForecastChart rows={chart} unit={data.unit} cutoff={data.training_cutoff}/>
      <p className="muted">El histórico muestra lo observado en el snapshot. En Lag-aware, parte de ese histórico queda después del corte de entrenamiento.</p>
    </section>
    <section className="panel">
      <h2>Octubre de 2026 a abril de 2027</h2>
      <ForecastTable rows={data.forecasts} unit={data.unit}/>
    </section>
    <MetricPanel data={data}/>
    <CoveragePanel data={data}/>
  </>;
}

function MethodComparison({series, scenario, forecast}: {series: Series; scenario: Scenario; forecast: Forecast}) {
  const result = useForecast<Comparison>(api + '/comparison?' + new URLSearchParams({series, scenario}));
  if (!result.data) return <LoadStatus error={result.error} reload={result.reload}/>;
  const data = result.data;
  const sample = data.methods[0];
  return <section className="panel">
    <h2>Evaluación de métodos del mercado</h2>
    <p className="muted">{seriesLabels[series]} · {scenarios[scenario]} · {units[data.unit]}</p>
    <TimelineFacts data={forecast}/>
    {data.status === 'MATCHED_EVALUATION' && sample ? <>
      <p>{sample.unique_targets} meses comunes, {sample.n} pares origen–período · {sample.first_target} a {sample.last_target}</p>
      <div className="table-scroll" role="region" aria-label="Comparación jerárquica" tabIndex={0}><table className="forecast-table">
        <thead><tr><th scope="col">Método</th><th scope="col">MAE</th><th scope="col">RMSE</th><th scope="col">WAPE</th></tr></thead>
        <tbody>{data.methods.map(row => <tr key={row.method}><th scope="row">{methodNames[row.method]}</th>
          <td>{amount(row.mae, data.unit)}</td><td>{amount(row.rmse, data.unit)}</td>
          <td>{pct(row.wape_pct === null ? null : row.wape_pct / 100)}</td></tr>)}</tbody>
      </table></div>
    </> : <div className="forecast-warning" role="status">
      <strong>Comparación jerárquica no disponible por cobertura institucional insuficiente</strong>
      {!!data.missing_leaves.length && <p>Contribuciones sin pronóstico individual elegible al corte · {data.missing_leaves.join(', ')}</p>}
    </div>}
  </section>;
}

export function ForecastView() {
  const [level, setLevel] = useState<'market' | 'institution'>('market');
  const [series, setSeries] = useState<Series>('Nacional');
  const [scenario, setScenario] = useState<Scenario>('reporting_cutoff');
  const [institution, setInstitution] = useState('');
  const [view, setView] = useState<'forecast' | 'comparison' | 'monitoring' | 'uncertainty'>('forecast');
  const metadata = useForecast<Metadata>(api + '/metadata');
  const catalog = useForecast<{schema_version: 1; institutions: Institution[]}>(level === 'institution' ? api + '/institutions' : null);
  const code = institution || catalog.data?.institutions[0]?.code || '';
  const query = new URLSearchParams({series, scenario});
  if (level === 'institution') query.set('code', code);
  const monitoringVisible = view === 'monitoring' && metadata.data?.local_monitoring;
  const uncertaintyVisible = view === 'uncertainty' && metadata.data?.local_uncertainty;
  const comparison = level === 'market' && view === 'comparison';
  const results = useForecast<Forecast>(
    monitoringVisible || uncertaintyVisible || (level === 'institution' && !code) ? null : api + '/' + level + '?' + query,
  );

  return <ForecastShell view="forecast-v3">
    <section className="hero forecast-hero">
      <div className="section-top"><div>
        <h1>Forecast V3 — Siniestros</h1>
        <p>Importes mensuales de siniestros de vehículos automotores · Honduras</p>
      </div><div className="forecast-report-links">
        {metadata.data?.local_executive && <Link className="forecast-link" href="/research/forecast-v3/resumen-ejecutivo">
          Resumen ejecutivo ago–oct 2026 ↗
        </Link>}
        <Link className="forecast-link" href="/research/forecast">Forecast original V1/V2 ↗</Link>
      </div></div>
      <div className="forecast-tabs segmented" aria-label="Nivel de análisis">
        <button className={level === 'market' ? 'selected' : ''} aria-pressed={level === 'market'}
          onClick={() => setLevel('market')}>Mercado</button>
        <button className={level === 'institution' ? 'selected' : ''} aria-pressed={level === 'institution'}
          onClick={() => {setLevel('institution'); if (view === 'comparison') setView('forecast');}}>Por aseguradora</button>
      </div>
    </section>
    <section className="panel forecast-controls" aria-label="Filtros del pronóstico">
      <div className="filters">
        {level === 'institution' && <label>Aseguradora
          <select value={code} onChange={e => setInstitution(e.target.value)} disabled={!catalog.data}>
            {!catalog.data && <option value="">Cargando aseguradoras…</option>}
            {catalog.data?.institutions.map(entry => <option key={entry.code} value={entry.code}>{entry.code} · {entry.name}</option>)}
          </select>
        </label>}
        <label>Clasificación monetaria<select value={series} onChange={e => setSeries(e.target.value as Series)}>
          {Object.entries(seriesLabels).map(([value, title]) => <option key={value} value={value}>{title}</option>)}
        </select></label>
        <label>Escenario temporal<select value={scenario} onChange={e => setScenario(e.target.value as Scenario)}>
          {Object.entries(scenarios).map(([value, title]) => <option key={value} value={value}>{title}</option>)}
        </select></label>
      </div>
      <p className="muted">{scenario === 'reporting_cutoff'
        ? 'Reporting cutoff utiliza las observaciones hasta el corte del experimento.'
        : 'Lag-aware aplica el rezago simulado del estudio. Cada mes es elegible el primer día del tercer mes siguiente.'}</p>
      {metadata.data && <details className="forecast-source">
        <summary>Snapshot y alcance de la investigación</summary>
        <p>Fecha de corte del experimento · {metadata.data.observation_cutoff}. Snapshot · {metadata.data.snapshot.snapshot_id}.</p>
        <p>Descarga oficial · {metadata.data.snapshot.download_timestamp}. SHA-256 · <code>{metadata.data.snapshot.sha256}</code>.</p>
        <p>Estudio exploratorio sobre una versión histórica retenida. La disponibilidad real de los datos en cada fecha pasada sigue pendiente de verificación.</p>
      </details>}
      <p className="muted">En la evaluación se utiliza un rezago simulado. La disponibilidad histórica real sigue pendiente de verificación.</p>
    </section>
    <div className="forecast-tabs segmented forecast-subnav" aria-label="Vista del pronóstico">
      <button className={!comparison && !monitoringVisible && !uncertaintyVisible ? 'selected' : ''} aria-pressed={!comparison && !monitoringVisible && !uncertaintyVisible} onClick={() => setView('forecast')}>Pronóstico</button>
      {level === 'market' && <button className={comparison ? 'selected' : ''} aria-pressed={comparison} onClick={() => setView('comparison')}>Comparación de métodos</button>}
      {metadata.data?.local_monitoring && <button className={monitoringVisible ? 'selected' : ''} aria-pressed={!!monitoringVisible}
        onClick={() => setView('monitoring')}>Seguimiento de pronósticos</button>}
      {metadata.data?.local_uncertainty && <button className={uncertaintyVisible ? 'selected' : ''}
        aria-pressed={!!uncertaintyVisible} onClick={() => setView('uncertainty')}>Calibración de intervalos</button>}
    </div>
    {uncertaintyVisible && (level === 'market' || code)
      ? <UncertaintyView series={series} scenario={scenario} code={level === 'market' ? 'MERCADO' : code}/>
      : monitoringVisible && (level === 'market' || code)
      ? <MonitoringView series={series} scenario={scenario} code={level === 'market' ? 'MERCADO' : code}/>
      : results.data ? (comparison
      ? <MethodComparison series={series} scenario={scenario} forecast={results.data}/>
      : <ForecastDetails key={level + code + series + scenario} data={results.data}/>)
      : <LoadStatus error={results.error ?? (level === 'institution' ? catalog.error : undefined)}
        reload={level === 'institution' && !code ? catalog.reload : results.reload}/>}
  </ForecastShell>;
}
