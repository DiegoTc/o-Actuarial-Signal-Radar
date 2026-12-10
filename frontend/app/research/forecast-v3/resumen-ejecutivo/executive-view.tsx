'use client';

import {useState} from 'react';
import Link from 'next/link';
import {modelNames, useForecast} from '../../../../lib/forecast';
import {ForecastShell, LoadStatus} from '../../forecast-shared';

const months = {
  '2026-08': 'Agosto 2026',
  '2026-09': 'Septiembre 2026',
  '2026-10': 'Octubre 2026',
};
type Month = keyof typeof months;

const series = {combinado: 'Combinado provisional', nacional: 'Nacional', extranjera: 'Extranjera'};
type Series = keyof typeof series;
type Row = Record<string, string>;
type Summary = {schema_version: 1; rows: Row[]};
type MonthlySummary = Summary & {published: boolean};
const api = '/api/forecast/v3/executive';
const historySeries = {combinado: 'Combinado', nacional: 'Nacional', extranjera: 'Extranjera'};

const cents = new Intl.NumberFormat('es-HN', {minimumFractionDigits: 2, maximumFractionDigits: 2});
const millions = new Intl.NumberFormat('es-HN', {minimumFractionDigits: 2, maximumFractionDigits: 8});
const forecastTiming: Record<string, string> = {
  RETROSPECTIVE_BACKTEST: 'Retrospectivo',
  V3_ORIGINAL_POSCIERRE: 'V3 original poscierre',
  SIN_PRONOSTICO: 'Sin pronóstico',
};
const coverage: Record<string, string> = {
  MERCADO_REPORTADO_CNBS: 'Mercado reportado',
  COMPLETE_BOTH_CURRENCIES: 'Total completo',
  NATIONAL_ONLY_CONFIRMED: 'Nacional confirmado',
  PARTIAL_COVERAGE: 'PARCIAL',
  INSUFFICIENT_HISTORY: 'Historia insuficiente',
  HISTORICAL_INACTIVE: 'Histórica · sin pronóstico',
};
const combinedFields = [
  ['nacional_pronostico', 'Pron. Nacional'],
  ['extranjera_pronostico', 'Pron. Extranjera'],
  ['combinado_directo', 'Combinado directo'],
  ['suma_componentes', 'Suma de componentes'],
];

function money(row: Row, field: string, inMillions: boolean, missing = '—') {
  const value = row[inMillions ? field + '_millones' : field];
  return !value ? missing : (inMillions ? millions : cents).format(Number(value));
}

export function ExecutiveView() {
  const [month, setMonth] = useState<Month>('2026-10');
  const [inMillions, setInMillions] = useState(false);
  const report = useForecast<MonthlySummary>(api + '?month=' + month);
  const market = report.data?.rows[0];
  const pending = report.data?.published === false;
  const institutions = report.data?.rows.slice(1);

  return <ForecastShell view="forecast-v3">
    <section className="hero forecast-hero">
      <div className="section-top">
        <div>
          <h1>Resumen ejecutivo de siniestros</h1>
          <p>Siniestros de Vehículos Automotores · Honduras · Agosto a octubre de 2026</p>
        </div>
        <Link className="forecast-link" href="/research/forecast-v3">Volver a Forecast V3</Link>
      </div>
    </section>
    <section className="panel forecast-controls" aria-label="Filtros del resumen ejecutivo">
      <div className="filters">
        <label><span id="executive-month">Mes</span>
          <select aria-labelledby="executive-month" value={month} onChange={e => setMonth(e.target.value as Month)}>
            {Object.entries(months).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
          </select>
        </label>
        <label><span id="executive-scale">Escala de importes</span>
          <select aria-labelledby="executive-scale" value={inMillions ? 'millones' : 'centavos'} onChange={e => setInMillions(e.target.value === 'millones')}>
            <option value="centavos">A centavos</option>
            <option value="millones">En millones</option>
          </select>
        </label>
      </div>
    </section>
    {market && institutions ? <>
      <section className="panel">
        <h2>{months[month]}</h2>
        <p><strong>{forecastTiming[market.combinado_categoria_temporal]}</strong> · {month === '2026-10'
          ? pending ? 'Observaciones pendientes en el registro local de la CNBS.'
            : 'Observaciones oficiales incorporadas desde el registro local de la CNBS.'
          : 'Backtest V3 con origen simulado en julio, calculado después del mes evaluado.'}</p>
        <p className="muted">Nacional en HNL. Combinado en HNL equivalente provisional, sin conversión cambiaria adicional.
          El error % divide el desvío absoluto entre el valor absoluto observado. «—» indica un dato o comparación no disponible.</p>
      </section>
      <MonthlyTable title="Mercado solo Nacional" currency="nacional" rows={[market]} marketOnly
        inMillions={inMillions} pending={pending}/>
      <MonthlyTable title="Aseguradoras solo Nacional" currency="nacional" rows={institutions}
        inMillions={inMillions} pending={pending}/>
      <MonthlyTable title="Mercado Nacional + Extranjera" currency="combinado" rows={[market]} marketOnly
        inMillions={inMillions} pending={pending}/>
      <MonthlyTable title="Aseguradoras Nacional + Extranjera" currency="combinado" rows={institutions}
        inMillions={inMillions} pending={pending}/>
    </> : <LoadStatus error={report.error} reload={report.reload}/>}
    <HistoricalPerformance institutions={institutions} inMillions={inMillions}/>
  </ForecastShell>;
}

function MonthlyTable({title, currency, rows, marketOnly, inMillions, pending}: {
  title: string; currency: 'nacional' | 'combinado'; rows: Row[]; marketOnly?: boolean;
  inMillions: boolean; pending: boolean;
}) {
  const combined = currency === 'combinado';
  const absent = pending ? 'Pendiente' : '—';
  const showComponents = combined && !marketOnly;
  const market = rows[0];
  return <section className="panel">
    <h2>{title}</h2>
    <div className="table-scroll" role="region" tabIndex={0} aria-label={title}>
      <table className="forecast-table executive-table">
        <thead><tr>
          <th scope="col">{marketOnly ? 'Mercado' : 'Aseguradora'}</th>
          <th scope="col">Pronóstico</th>
          <th scope="col">Observado CNBS</th>
          <th scope="col">Desvío absoluto</th>
          <th scope="col">Error %</th>
          {!marketOnly && <th scope="col">Cobertura</th>}
          {showComponents && combinedFields.map(([key, label]) => <th scope="col" key={key}>{label}</th>)}
          <th scope="col">Modelo seleccionado</th>
          <th scope="col">Tipo de pronóstico</th>
        </tr></thead>
        <tbody>{rows.map(row => {
          const error = row[currency + '_error_porcentual'];
          const model = row[currency + '_modelo'];
          const partial = row.cobertura_validada === 'PARTIAL_COVERAGE';
          return <tr key={row.codigo} className={marketOnly ? 'executive-market' : undefined}>
            <th scope="row">{marketOnly ? row.aseguradora : <>{row.codigo}<small>{row.aseguradora}</small></>}</th>
            <td><strong>{money(row, currency + '_pronostico', inMillions)}</strong></td>
            <td>{money(row, currency + '_observado', inMillions, absent)}</td>
            <td>{money(row, currency + '_diferencia_absoluta', inMillions, absent)}</td>
            <td>{error ? cents.format(Number(error)) + ' %' : absent}
              {!combined && partial && error && <small>Error solo Nacional</small>}
            </td>
            {!marketOnly && <td>
              <details>
                <summary>{coverage[row.cobertura_validada]}</summary>
                <p>{row.justificacion_cobertura}</p>
              </details>
              {combined && partial && <small>Pronóstico combinado incompleto</small>}
            </td>}
            {showComponents && combinedFields.map(([key]) => <td key={key}>{money(row, key, inMillions)}</td>)}
            <td>{model ? modelNames[model] ?? model : '—'}</td>
            <td>{forecastTiming[row[currency + '_categoria_temporal']]}</td>
          </tr>;
        })}</tbody>
      </table>
    </div>
    {marketOnly && combined && <p className="muted">
      El pronóstico directo de mercado se estima de forma independiente. La suma de las {market.instituciones_con_total_disponible}{' '}
      aseguradoras con total disponible es <strong>{money(market, 'suma_instituciones_con_total', inMillions)}</strong>.
      La diferencia es <strong>{money(market, 'mercado_directo_menos_suma_instituciones', inMillions)}</strong>.
      El corte de referencia tiene {market.instituciones_reportadas_nacional} contribuyentes en Nacional y{' '}
      {market.instituciones_reportadas_extranjera} en Extranjera.
    </p>}
  </section>;
}

function HistoricalPerformance({institutions, inMillions}: {
  institutions?: Row[]; inMillions: boolean;
}) {
  const [currency, setCurrency] = useState<Series>('combinado');
  const [code, setCode] = useState('0604');
  const [scenario, setScenario] = useState('reporting_cutoff');
  const [period, setPeriod] = useState('HISTORICO_PRE_AGOSTO');
  const params = new URLSearchParams({code, moneda: historySeries[currency], escenario: scenario, periodo: period});
  const history = useForecast<Summary>(api + '?' + params.toString());
  const model = history.data?.rows[0]?.modelo;
  const supported = history.data?.rows.some(row => Number(row.pares) > 0);
  const pct = (value: string) => value ? cents.format(Number(value)) + ' %' : '—';
  if (!institutions) return null;

  return <section className="panel forecast-controls" aria-labelledby="executive-history-title">
    <h2 id="executive-history-title">Desempeño frente al mismo mes del año anterior</h2>
    <p className="muted">{series[currency]} · {inMillions ? 'Importes en millones' : 'Importes a centavos'}</p>
    <div className="filters">
      <label><span id="executive-history-code">Aseguradora</span>
        <select aria-labelledby="executive-history-code" value={code} onChange={e => setCode(e.target.value)}>
          {institutions.map(r => <option key={r.codigo} value={r.codigo}>{r.codigo} · {r.aseguradora}</option>)}
        </select>
      </label>
      <label><span id="executive-history-series">Serie histórica</span>
        <select aria-labelledby="executive-history-series" value={currency} onChange={e => setCurrency(e.target.value as Series)}>
          {Object.entries(series).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
        </select>
      </label>
      <label><span id="executive-history-scenario">Escenario histórico</span>
        <select aria-labelledby="executive-history-scenario" value={scenario} onChange={e => setScenario(e.target.value)}>
          <option value="reporting_cutoff">Al cierre reportado</option>
          <option value="lag_aware">Con rezago simulado</option>
        </select>
      </label>
      <label><span id="executive-history-period">Período de evaluación</span>
        <select aria-labelledby="executive-history-period" value={period} onChange={e => setPeriod(e.target.value)}>
          <option value="HISTORICO_PRE_AGOSTO">Abril 2025–julio 2026</option>
          <option value="AGOSTO_SEPTIEMBRE_2026">Agosto–septiembre 2026</option>
        </select>
      </label>
    </div>
    {history.data ? <>
      <p>{supported && model ? <strong>{modelNames[model] ?? model}</strong> : 'Sin pares comparables para esta selección.'}</p>
      <div className="table-scroll" role="region" tabIndex={0} aria-label="Comparación histórica por horizonte">
        <table className="forecast-table executive-table">
          <thead><tr>
            <th scope="col">Meses desde el origen</th><th scope="col">Pares</th><th scope="col">MAE modelo</th>
            <th scope="col">MAE Seasonal Naive</th><th scope="col">Mejora MAE</th>
            <th scope="col">WAPE modelo</th><th scope="col">WAPE referencia</th>
            <th scope="col">Sesgo modelo</th><th scope="col">Sesgo referencia</th><th scope="col">Victorias %</th>
          </tr></thead>
          <tbody>{history.data.rows.map(row => <tr key={row.horizonte}>
            <th scope="row">{row.horizonte}</th><td>{row.pares}</td>
            <td>{money(row, 'mae_modelo', inMillions)}</td><td>{money(row, 'mae_seasonal_naive', inMillions)}</td>
            <td>{money(row, 'mejora_mae', inMillions)}</td>
            <td>{pct(row.wape_modelo_pct)}</td><td>{pct(row.wape_seasonal_naive_pct)}</td>
            <td>{money(row, 'sesgo_modelo', inMillions)}</td><td>{money(row, 'sesgo_seasonal_naive', inMillions)}</td>
            <td>{pct(row.victorias_pct)}</td>
          </tr>)}</tbody>
        </table>
      </div>
      <p className="muted">Los métodos se comparan en los mismos pares origen–objetivo. Una mejora MAE positiva favorece al modelo.
        El período agosto–septiembre reúne orígenes simulados de evaluación y contiene los casos de origen julio del resumen.</p>
    </> : <LoadStatus error={history.error} reload={history.reload}/>}
  </section>;
}
