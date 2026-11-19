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
  PARTIAL_COVERAGE: 'Total parcial',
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
  const [month, setMonth] = useState<Month>('2026-08');
  const [currency, setCurrency] = useState<Series>('combinado');
  const [inMillions, setInMillions] = useState(false);
  const report = useForecast<Summary>(api + '?month=' + month);
  const market = report.data?.rows[0];
  const pending = month === '2026-10';
  const combined = currency === 'combinado';

  return <ForecastShell view="forecast-v3">
    <section className="hero forecast-hero">
      <div className="section-top">
        <div>
          <h1>Pronóstico mensual por aseguradora</h1>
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
        <label><span id="executive-series">Serie para comparar</span>
          <select aria-labelledby="executive-series" value={currency} onChange={e => setCurrency(e.target.value as Series)}>
            {Object.entries(series).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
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
    {market && report.data ? <section className="panel">
      <h2>{months[month]}</h2>
      <p><strong>{market.combinado_categoria_temporal}</strong> · {pending
        ? 'V3 congelado el 18 de noviembre, con datos hasta septiembre. Octubre sigue pendiente en el snapshot retenido.'
        : 'Backtest V3 con origen simulado en julio, calculado después del mes evaluado.'}</p>
      <dl className="facts forecast-facts">
        <div><dt>Mercado combinado directo</dt><dd>{money(market, 'combinado_directo', inMillions)}</dd></div>
        <div><dt>Mercado combinado observado</dt><dd>{money(market, 'combinado_observado', inMillions, 'Pendiente')}</dd></div>
        <div><dt>Desvío absoluto del mercado combinado</dt><dd>{money(market, 'combinado_diferencia_absoluta', inMillions, 'Pendiente')}</dd></div>
      </dl>
      <p className="muted">
        La suma de las {market.instituciones_con_total_disponible} aseguradoras con total disponible es{' '}
        <strong>{money(market, 'suma_instituciones_con_total', inMillions)}</strong>. La diferencia entre el mercado directo y esa suma es{' '}
        <strong>{money(market, 'mercado_directo_menos_suma_instituciones', inMillions)}</strong>.
        El agregado directo se estima de forma independiente. Su corte de referencia tiene{' '}
        {market.instituciones_reportadas_nacional} contribuyentes en Nacional y{' '}
        {market.instituciones_reportadas_extranjera} en Extranjera.
      </p>
      <p className="muted">
        {inMillions ? 'Millones de cada unidad.' : 'Importes a centavos.'} Nacional en HNL, Extranjera en la unidad publicada por CNBS y
        Combinado en <strong>PROVISIONAL_HNL_EQUIVALENT</strong>, sin conversión cambiaria.
      </p>
      <div className="table-scroll" role="region" tabIndex={0} aria-label={series[currency] + ' · ' + months[month]}>
        <table className="forecast-table executive-table">
          <thead><tr>
            <th scope="col">Aseguradora</th>
            <th scope="col">{combined ? 'Total recomendado' : 'Pronóstico'}</th>
            <th scope="col">Observado</th>
            <th scope="col">Desvío absoluto</th>
            <th scope="col">Error %</th>
            <th scope="col">Cobertura</th>
            {combined && combinedFields.map(([key, label]) => <th scope="col" key={key}>{label}</th>)}
            <th scope="col">Modelo seleccionado</th>
            <th scope="col">Tipo de pronóstico</th>
          </tr></thead>
          <tbody>{report.data.rows.map(row => {
            const observedStatus = row[currency + '_estado_observado'];
            const absent = pending ? 'Pendiente' : '—';
            const percentage = row[currency + '_error_porcentual'];
            const model = row[currency + '_modelo'];
            const partialModel = combined && !model && (row.nacional_modelo || row.extranjera_modelo);
            const displayedModel = model || partialModel;
            const modelSeries = partialModel ? (row.nacional_modelo ? 'nacional' : 'extranjera') : currency;
            return <tr key={row.codigo} className={row.codigo === 'MERCADO' ? 'executive-market' : undefined}>
              <th scope="row">{row.codigo}<small>{row.aseguradora}</small></th>
              <td>
                <strong>{money(row, currency + '_pronostico', inMillions)}</strong>
                {combined && row.cobertura_validada === 'PARTIAL_COVERAGE' && <small>
                  {row.nacional_pronostico !== '' ? 'Nacional ' + money(row, 'nacional_pronostico', inMillions)
                    : 'Extranjera ' + money(row, 'extranjera_pronostico', inMillions)}
                </small>}
              </td>
              <td>{money(row, currency + '_observado', inMillions, absent)}</td>
              <td>{money(row, currency + '_diferencia_absoluta', inMillions, absent)}</td>
              <td>{percentage === '' ? absent : cents.format(Number(percentage)) + ' %'}</td>
              <td>
                <details>
                  <summary>{coverage[row.cobertura_validada]}</summary>
                  <p>{row.justificacion_cobertura}</p>
                </details>
                {observedStatus === 'SIN_OBSERVACION' && <small>Sin observado{combined ? ' combinado' : ''}</small>}
              </td>
              {combined && combinedFields.map(([key]) => <td key={key}>{money(row, key, inMillions)}</td>)}
              <td>{displayedModel ? modelNames[displayedModel] ?? displayedModel : '—'}
                {partialModel && <small>{row.nacional_modelo ? 'Nacional' : 'Extranjera'}</small>}
              </td>
              <td>{forecastTiming[row[modelSeries + '_categoria_temporal']]}</td>
            </tr>;
          })}</tbody>
        </table>
      </div>
      <p className="muted">«—» indica dato ausente. El error % divide el desvío absoluto entre el valor absoluto observado.</p>
    </section> : <LoadStatus error={report.error} reload={report.reload}/>}
    <HistoricalPerformance institutions={report.data?.rows.slice(1)} currency={currency} inMillions={inMillions}/>
  </ForecastShell>;
}


function HistoricalPerformance({institutions, currency, inMillions}: {
  institutions?: Row[]; currency: Series; inMillions: boolean;
}) {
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
