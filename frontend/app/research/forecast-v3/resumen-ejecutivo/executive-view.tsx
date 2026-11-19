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

const cents = new Intl.NumberFormat('es-HN', {minimumFractionDigits: 2, maximumFractionDigits: 2});
const millions = new Intl.NumberFormat('es-HN', {minimumFractionDigits: 2, maximumFractionDigits: 8});
const coverage: Record<string, string> = {
  MERCADO_REPORTADO_CNBS: 'Mercado reportado',
  COMPLETA: 'Total completo',
  PARCIAL: 'Total parcial',
  SIN_PRONOSTICO: 'Sin pronóstico',
};
const combinedFields = [
  ['nacional_pronostico', 'Pron. Nacional'],
  ['extranjera_pronostico', 'Pron. Extranjera'],
  ['combinado_directo', 'Combinado directo'],
  ['suma_componentes', 'Suma de componentes'],
];

function money(row: Row, field: string, inMillions: boolean, missing = '—') {
  const value = row[inMillions ? field + '_millones' : field];
  return value === '' ? missing : (inMillions ? millions : cents).format(Number(value));
}

export function ExecutiveView() {
  const [month, setMonth] = useState<Month>('2026-08');
  const [currency, setCurrency] = useState<Series>('combinado');
  const [inMillions, setInMillions] = useState(false);
  const report = useForecast<Summary>('/api/forecast/v3/executive?month=' + month);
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
          </tr></thead>
          <tbody>{report.data.rows.map(row => {
            const observedStatus = row[currency + '_estado_observado'];
            const absent = pending ? 'Pendiente' : '—';
            const percentage = row[currency + '_error_porcentual'];
            const model = row[currency + '_modelo'];
            const partialModel = combined && !model && (row.nacional_modelo || row.extranjera_modelo);
            const displayedModel = model || partialModel;
            return <tr key={row.codigo} className={row.codigo === 'MERCADO' ? 'executive-market' : undefined}>
              <th scope="row">{row.codigo}<small>{row.aseguradora}</small></th>
              <td>
                <strong>{money(row, currency + '_pronostico', inMillions)}</strong>
                {combined && row.cobertura_total === 'PARCIAL' && <small>
                  {row.nacional_pronostico !== '' ? 'Nacional ' + money(row, 'nacional_pronostico', inMillions)
                    : 'Extranjera ' + money(row, 'extranjera_pronostico', inMillions)}
                </small>}
              </td>
              <td>{money(row, currency + '_observado', inMillions, absent)}</td>
              <td>{money(row, currency + '_diferencia_absoluta', inMillions, absent)}</td>
              <td>{percentage === '' ? absent : cents.format(Number(percentage)) + ' %'}</td>
              <td>
                {combined ? coverage[row.cobertura_total] : model ? 'Con pronóstico' : 'Sin pronóstico'}
                {row.estado_institucion === 'HISTORICA' && <small>Histórica</small>}
                {observedStatus === 'SIN_OBSERVACION' && <small>Sin observado{combined ? ' combinado' : ''}</small>}
              </td>
              {combined && combinedFields.map(([key]) => <td key={key}>{money(row, key, inMillions)}</td>)}
              <td>{displayedModel ? modelNames[displayedModel] ?? displayedModel : '—'}
                {partialModel && <small>{row.nacional_modelo ? 'Nacional' : 'Extranjera'}</small>}
              </td>
            </tr>;
          })}</tbody>
        </table>
      </div>
      <p className="muted">«—» indica dato ausente. El error % divide el desvío absoluto entre el valor absoluto observado.</p>
    </section> : <LoadStatus error={report.error} reload={report.reload}/>}
  </ForecastShell>;
}
