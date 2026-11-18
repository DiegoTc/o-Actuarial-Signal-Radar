'use client';

import {useState} from 'react';
import Link from 'next/link';
import {amount, chartData, modelNames, scenarios, useForecast, type Legacy, type Scenario} from '../../../lib/forecast';
import {ForecastChart, ForecastShell, ForecastTable, LoadStatus} from '../forecast-shared';

export function OriginalForecast() {
  const [scenario, setScenario] = useState<Scenario>('reporting_cutoff');
  const [model, setModel] = useState('');
  const query = new URLSearchParams({scenario});
  if (model) query.set('model', model);
  const result = useForecast<Legacy>('/api/forecast/legacy?' + query);
  const data = result.data;
  return <ForecastShell view="forecast-original">
    <section className="hero forecast-hero"><div className="section-top">
      <div><h1>Forecast original V1/V2</h1><p>Nacional (HNL) · agosto de 2026 a febrero de 2027</p></div>
      <Link className="forecast-link" href="/research/forecast-v3">Forecast V3 — Siniestros ↗</Link>
    </div></section>
    <section className="panel forecast-controls">
      <div className="filters">
        <label>Modelo<select value={model} onChange={event => setModel(event.target.value)} disabled={!data}>
          <option value="">Modelo seleccionado</option>
          {(data?.models ?? []).map(value => <option key={value} value={value}>{modelNames[value]}</option>)}
        </select></label>
        <label>Escenario temporal<select value={scenario} onChange={event => setScenario(event.target.value as Scenario)}>
          {Object.entries(scenarios).map(([value, name]) => <option key={value} value={value}>{name}</option>)}
        </select></label>
      </div>
      <p className="muted">Esta vista conserva la corrida original, su monitoreo archivado y la evaluación de robustez V2.</p>
    </section>
    {!data ? <LoadStatus error={result.error} reload={result.reload}/> : <>
      <section className="panel">
        <h2>Pronóstico original y observado archivado</h2>
        <dl className="facts forecast-facts">
          <div><dt>Modelo mostrado</dt><dd>{modelNames[data.model]}</dd></div>
          <div><dt>Corte de observación</dt><dd>{data.cutoff}</dd></div>
          <div><dt>Corte de entrenamiento</dt><dd>{data.training_cutoff}</dd></div>
        </dl>
        <ForecastChart rows={chartData(data.history, data.forecasts, false)} unit={data.unit} cutoff={data.training_cutoff}/>
        <ForecastTable rows={data.forecasts} unit={data.unit} legacy/>
      </section>
      <details className="panel"><summary>Selección y comparación de modelos V1</summary>
        <div className="table-scroll"><table><thead><tr><th>Modelo</th><th>Muestra</th><th>n</th><th>MAE</th></tr></thead>
          <tbody>{data.comparison_v1.map(row => <tr key={row.model + row.split}>
            <th scope="row">{modelNames[row.model]}</th><td>{row.split}</td><td>{row.n}</td><td>{amount(row.mae, data.unit)}</td>
          </tr>)}</tbody>
        </table></div>
      </details>
      <details className="panel"><summary>Evaluación de robustez V2</summary>
        <div className="table-scroll"><table><thead><tr><th>Candidato</th><th>n</th><th>MAE</th></tr></thead>
          <tbody>{data.comparison_v2.map(row => <tr key={row.model}><th scope="row">{row.model}</th>
            <td>{row.n}</td><td>{amount(row.mae, data.unit)}</td></tr>)}</tbody>
        </table></div>
      </details>
      <details className="panel"><summary>Metodología original V1</summary><pre className="report-text">{data.method_v1}</pre></details>
      <details className="panel"><summary>Metodología de robustez V2</summary><pre className="report-text">{data.method_v2}</pre></details>
    </>}
  </ForecastShell>;
}
