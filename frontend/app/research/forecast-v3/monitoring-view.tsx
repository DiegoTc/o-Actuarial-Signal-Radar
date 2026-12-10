'use client';

import {useState} from 'react';
import {CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis} from 'recharts';
import {amount, modelNames, pct, shortAmount, timingNames, units, useForecast, type Bands, type Scenario, type Series, type Unit} from '../../../lib/forecast';
import {LoadStatus} from '../forecast-shared';

type Evaluation = {
  date: string; code: string; name: string; point: number | null; observed: number | null; published: boolean;
  model: string | null; unit: Unit; status: string; timing: string; interval: Bands; signed_error: number | null;
  absolute_error: number | null; error_pct: number | null; inside_80: boolean | null; inside_95: boolean | null;
  simulated_availability: string; eligible_under_simulated_lag: boolean; quality_flags: string[];
  expected_roster: string[] | null; actual_roster: string[] | null;
};
type Version = {id: string; date: string; snapshot_sha256: string; last_official: string; revisions: number};
type Consultation = {
  date: string; last_official: string; status: string; new_periods: string[]; raw_changes: number;
  historical_revisions: number; new_usable_observations: number; snapshot_sha256: string; previous_snapshot_sha256: string;
};
type Revision = {
  date: string; code: string; name: string; previous_value: number | null; current_value: number | null;
  difference: number | null; amount_changed: boolean;
};
type RawRevision = {
  report_date: string; institution_code: string; currency_code: string; change_type: string;
  baseline_saldo: string | null; current_saldo: string | null; balance_delta: string | null;
};
type Monitoring = {schema_version: 1; status: 'NOT_INITIALIZED'} | {
  schema_version: 1; status: 'AVAILABLE'; unit: Unit; code: string; query: Consultation | null; selected: Version; versions: Version[];
  rows: Evaluation[]; peers: Evaluation[]; revisions: Revision[]; raw_revisions: RawRevision[];
  observations: {date: string; value: number | null; national: number | null; foreign: number | null; quality_flags: string[]}[];
};
const consultationLabels: Record<string, string> = {
  IDENTICAL_BYTES: 'Descarga idéntica al snapshot anterior',
  UPDATED_OBSERVATIONS: 'Observaciones nuevas o revisadas',
  DIFFERENT_BYTES_WITHOUT_FORECAST_CHANGES: 'Descarga diferente sin cambios en las series del forecast',
};
const statuses: Record<string, string> = {
  EVALUATED: 'Evaluado', PENDING_PUBLICATION: 'Pendiente de publicación',
  NO_FROZEN_FORECAST: 'Sin pronóstico congelado', OBSERVATION_MISSING_OR_BLOCKED: 'Observación ausente o bloqueada',
  NONCOMPARABLE_COHORT: 'Cohorte diferente · comparación excluida',
};
const rawLabels: Record<string, string> = {
  AMOUNT_REVISION: 'Revisión de saldo', ADDED_HISTORICAL_RECORD: 'Registro histórico añadido',
  REMOVED_HISTORICAL_RECORD: 'Registro histórico retirado', INSTITUTION_LABEL_CHANGE: 'Cambio de nombre',
  CURRENCY_LABEL_CHANGE: 'Cambio de etiqueta monetaria', AMBIGUOUS_KEY: 'Clave ambigua',
  INVALID_AMOUNT_CHANGE: 'Cambio de saldo inválido',
};
const hondurasDate = new Intl.DateTimeFormat('es-HN', {
  timeZone: 'America/Tegucigalpa', year: 'numeric', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit',
});
const at = (date: string) => hondurasDate.format(new Date(date));
const hit = (value: boolean | null) => value === null ? '—' : value ? 'Dentro' : 'Fuera';
const bounds = (band: Bands['80'], unit: Unit) => band === null ? '—' : amount(band[0], unit) + ' a ' + amount(band[1], unit);

function Evaluations({rows, unit}: {rows: Evaluation[]; unit: Unit}) {
  return <section className="panel">
    <h2>Pronósticos congelados y observaciones oficiales</h2>
    <p className="muted">{units[unit]} · El sesgo firmado se calcula como pronóstico menos observado.</p>
    <div className="table-scroll" tabIndex={0} role="region" aria-label="Evaluación mensual">
      <table className="forecast-table"><thead><tr>
        {['Mes', 'Pronóstico congelado', 'Observado oficial', 'Error absoluto', 'Error porcentual', 'Sesgo firmado',
          'Intervalo 80% / cobertura', 'Intervalo 95% / cobertura', 'Estado'].map(label => <th key={label} scope="col">{label}</th>)}
      </tr></thead><tbody>{rows.map(r => <tr key={r.date}>
        <th scope="row">{r.date}<small>{timingNames[r.timing]}</small></th>
        <td>{amount(r.point, unit)}{r.model && <small>{modelNames[r.model]}</small>}</td>
        <td>{r.published ? amount(r.observed, unit) : 'Pendiente de publicación'}</td>
        <td>{amount(r.absolute_error, unit)}</td>
        <td>{pct(r.error_pct === null ? null : r.error_pct / 100)}</td>
        <td>{amount(r.signed_error, unit)}</td>
        <td>{bounds(r.interval['80'], unit)}<small>{hit(r.inside_80)}</small></td>
        <td>{bounds(r.interval['95'], unit)}<small>{hit(r.inside_95)}</small></td>
        <td>{statuses[r.status]}
          {r.published && <small>Elegibilidad con rezago simulado · {r.eligible_under_simulated_lag ? 'Sí' : 'Aún no al recibir el snapshot'}</small>}
          {r.status === 'NONCOMPARABLE_COHORT' && <details><summary>Ver cohortes</summary>
            <small>Pronóstico · {r.expected_roster?.join(', ')}</small>
            <small>Observado · {r.actual_roster?.join(', ')}</small>
          </details>}
        </td>
      </tr>)}</tbody></table>
    </div>
  </section>;
}

function Errors({rows, unit}: {rows: Evaluation[]; unit: Unit}) {
  const available = rows.filter(r => r.status === 'EVALUATED');
  return <section className="panel">
    <h2>Evolución de los errores</h2>
    {available.length ? <div className="chart" role="img" aria-label="Evolución mensual del error absoluto y firmado">
      <ResponsiveContainer width="100%" height={220} minWidth={0}>
        <LineChart data={rows}><CartesianGrid stroke="#e3e9ec" vertical={false}/><XAxis dataKey="date" tickFormatter={d => d.slice(0, 7)}/>
          <YAxis width={62} tickFormatter={shortAmount} domain={['auto', 'auto']}/>
          <Tooltip formatter={value => amount(typeof value === 'number' ? value : null, unit)}/>
          <Line dataKey="absolute_error" name="Error absoluto" stroke="#174f69" dot={{r:3}} connectNulls={false}/>
          <Line dataKey="signed_error" name="Sesgo firmado" stroke="#268f79" strokeDasharray="5 4" dot={{r:3}} connectNulls={false}/>
        </LineChart>
      </ResponsiveContainer>
    </div> : <p className="muted">Todavía no hay meses comparables para graficar.</p>}
  </section>;
}

function Insurers({peers, unit}: {peers: Evaluation[]; unit: Unit}) {
  const targets = [...new Set(peers.map(r => r.date))].sort();
  const [month, setMonth] = useState(targets.findLast(d => peers.some(r => r.date === d && r.status === 'EVALUATED')) ?? targets[0] ?? '');
  const rows = peers.filter(r => r.date === month && r.status === 'EVALUATED');
  return <section className="panel">
    <div className="section-top"><h2>Comparación por aseguradora</h2>
      <label>Mes de comparación <select value={month} onChange={e => setMonth(e.target.value)}>
        {targets.map(d => <option key={d}>{d}</option>)}
      </select></label>
    </div>
    {rows.length ? <div className="table-scroll" role="region" aria-label="Errores por aseguradora" tabIndex={0}>
      <table className="forecast-table"><thead><tr>
        {['Aseguradora', 'Pronóstico', 'Observado', 'Error absoluto', 'Error porcentual', 'Sesgo firmado'].map(h => <th key={h} scope="col">{h}</th>)}
      </tr></thead><tbody>{rows.map(row => <tr key={row.code}><th scope="row">{row.code} · {row.name}</th>
        <td>{amount(row.point, unit)}</td><td>{amount(row.observed, unit)}</td><td>{amount(row.absolute_error, unit)}</td>
        <td>{pct(row.error_pct === null ? null : row.error_pct / 100)}</td><td>{amount(row.signed_error, unit)}</td>
      </tr>)}</tbody></table>
    </div> : <p className="muted">Todavía no hay aseguradoras con pronóstico y observado comparable para este mes.</p>}
  </section>;
}

function Revisions({data}: {data: Extract<Monitoring, {status: 'AVAILABLE'}>}) {
  const rows = data.code === 'MERCADO' ? data.revisions : data.revisions.filter(r => r.code === data.code);
  const raw = data.code === 'MERCADO' ? data.raw_revisions : data.raw_revisions.filter(r => r.institution_code === data.code);
  return <section className="panel">
    <h2>Revisiones CNBS en la versión seleccionada</h2>
    {!rows.length && !raw.length && <p className="muted">Sin revisiones registradas para esta selección.</p>}
    {!!rows.length && <div className="table-scroll" tabIndex={0} role="region" aria-label="Observaciones mensuales revisadas">
      <table className="forecast-table"><thead><tr>
        {['Período', 'Código', 'Anterior', 'Actual', 'Diferencia'].map(h => <th key={h} scope="col">{h}</th>)}
      </tr></thead><tbody>{rows.map(r => <tr key={r.date + r.code}>
        <th scope="row">{r.date}</th><td>{r.code} · {r.name}</td><td>{amount(r.previous_value, data.unit)}</td>
        <td>{amount(r.current_value, data.unit)}</td><td>{r.amount_changed ? amount(r.difference, data.unit) : 'Cambió la cobertura o la calidad'}</td>
      </tr>)}</tbody></table>
    </div>}
    {!!raw.length && <details className="monthly-data"><summary>Ver revisiones de saldos de origen</summary>
      <div className="table-scroll" tabIndex={0} role="region" aria-label="Saldos de origen revisados"><table className="forecast-table">
        <thead><tr>{['Período', 'Código', 'Clasificación', 'Cambio', 'Anterior', 'Actual', 'Diferencia'].map(h => <th key={h} scope="col">{h}</th>)}</tr></thead>
        <tbody>{raw.map((r, index) => <tr key={index}><th scope="row">{r.report_date}</th><td>{r.institution_code}</td>
          <td>{r.currency_code === '1' ? 'Nacional' : 'Extranjera'}</td><td>{rawLabels[r.change_type] ?? r.change_type}</td>
          <td>{r.baseline_saldo ?? '—'}</td><td>{r.current_saldo ?? '—'}</td><td>{r.balance_delta ?? '—'}</td>
        </tr>)}</tbody>
      </table></div>
    </details>}
  </section>;
}

export function MonitoringView({series, scenario, code}: {series: Series; scenario: Scenario; code: string}) {
  const [version, setVersion] = useState('');
  const query = new URLSearchParams({series, scenario, code});
  if (version) query.set('version', version);
  const result = useForecast<Monitoring>('/api/forecast/v3/monitoring?' + query);
  if (!result.data) return <LoadStatus error={result.error} reload={result.reload}/>;
  if (result.data.status === 'NOT_INITIALIZED') return <section className="panel">
    <h2>Seguimiento de pronósticos</h2><p>El registro local aún no tiene una consulta CNBS.</p>
    <p>Ejecuta el comando de actualización local desde el repositorio para inicializarlo.</p>
  </section>;
  const data = result.data;
  const current = data.query;
  return <>
    <section className="panel">
      <div className="section-top"><h2>Seguimiento de pronósticos</h2>
        <label>Versión de evaluación <select value={version} onChange={e => setVersion(e.target.value)}>
          <option value="">Última evaluación</option>
          {data.versions.toReversed().map(v => <option key={v.id} value={v.id}>{v.last_official} · {v.snapshot_sha256.slice(0, 10)}</option>)}
        </select></label>
      </div>
      <dl className="facts forecast-facts">
        <div><dt>Última consulta CNBS · hora de Honduras</dt><dd>{current ? at(current.date) : '—'}</dd></div>
        <div><dt>Último mes oficial disponible</dt><dd>{current?.last_official ?? data.selected.last_official}</dd></div>
        <div><dt>Corte de la versión seleccionada</dt><dd>{data.selected.last_official}</dd></div>
        <div><dt>Fecha del snapshot evaluado · hora de Honduras</dt><dd>{at(data.selected.date)}</dd></div>
      </dl>
      {current && <p className="muted">{consultationLabels[current.status]} · {current.new_periods.length} períodos nuevos ·
        {' '}{current.new_usable_observations} observaciones utilizables nuevas · {current.historical_revisions} revisiones mensuales.</p>}
      <details className="forecast-source"><summary>Procedencia y comparación de snapshots</summary>
        <p>Versión seleccionada · <code>{data.selected.snapshot_sha256}</code>.</p>
        {current && <><p>Snapshot consultado · <code>{current.snapshot_sha256}</code>.</p>
          <p>Snapshot anterior a la consulta · <code>{current.previous_snapshot_sha256}</code>.</p></>}
      </details>
      <p className="muted">La fecha de consulta acredita la recepción del archivo. La fecha de primera publicación sigue sin verificarse.</p>
      {series !== 'Nacional' && <p className="forecast-warning">{units[data.unit]}. La valoración cambiaria puede influir en los saldos acumulados.</p>}
    </section>
    <Evaluations rows={data.rows} unit={data.unit}/>
    <details className="panel monthly-data">
      <summary>Ver observaciones oficiales de esta versión</summary>
      <div className="table-scroll" tabIndex={0} role="region" aria-label="Observaciones oficiales de la versión">
        <table className="forecast-table"><thead><tr><th scope="col">Mes</th><th scope="col">Observado</th>
          {series === 'Combinado' && <><th scope="col">Nacional</th><th scope="col">Extranjera</th></>}
          <th scope="col">Banderas de calidad</th></tr></thead>
          <tbody>{data.observations.toReversed().map(row => <tr key={row.date}>
            <th scope="row">{row.date}</th><td>{amount(row.value, data.unit)}</td>
            {series === 'Combinado' && <><td>{amount(row.national, 'HNL')}</td>
              <td>{amount(row.foreign, 'CNBS_PUBLISHED_UNIT_UNVERIFIED')}</td></>}
            <td>{row.quality_flags.join(' · ') || '—'}</td>
          </tr>)}</tbody>
        </table>
      </div>
    </details>
    <Errors rows={data.rows} unit={data.unit}/>
    <Insurers key={data.selected.id + series + scenario} peers={data.peers} unit={data.unit}/>
    <Revisions data={data}/>
  </>;
}
