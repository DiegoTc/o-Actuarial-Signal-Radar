'use client';

import {Area, CartesianGrid, ComposedChart, Line, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis} from 'recharts';
import DashboardNav from '../dashboard-nav';
import {amount, shortAmount, timingNames, type ChartRow, type Estimate, type Unit} from '../../lib/forecast';

export function ForecastShell({view, children}: {view: string; children: React.ReactNode}) {
  return <div className="shell">
    <DashboardNav view={view} language="es"/>
    <main className="forecast-main">
      {children}
      <footer><span>ACTUARIAL SIGNAL RADAR</span><span>CNBS HONDURAS · Investigación actuarial</span></footer>
    </main>
  </div>;
}

export function LoadStatus({error, reload}: {error?: string; reload: () => void}) {
  return error ? <section className="panel error" role="alert">
    <h2>Forecast no disponible</h2>
    <p>El servicio no pudo entregar los resultados guardados. Intenta cargar la sección de nuevo.</p>
    <button className="primary" onClick={reload}>Reintentar</button>
  </section> : <p className="empty" role="status">Cargando resultados guardados…</p>;
}

function ValueTip({row, unit}: {row: ChartRow; unit: Unit}) {
  return <div className="chart-tip" data-testid="forecast-tooltip">
    <strong>{row.date}</strong>
    <p>Observado {amount(row.observed, unit)}</p>
    <p>Pronóstico {amount(row.point, unit)}</p>
    {(['80', '95'] as const).map(level => {
      const band = level === '80' ? row.band80 : row.band95;
      return band && <p key={level}>Intervalo {level}% · {amount(band[0], unit)} a {amount(band[1], unit)}</p>;
    })}
    {row.timing && <p>{timingNames[row.timing] ?? row.timing}</p>}
  </div>;
}

export function ForecastChart({rows, unit, cutoff}: {rows: ChartRow[]; unit: Unit; cutoff: string}) {
  const active = rows.some(r => r.observed !== null || r.point !== null);
  if (!active) return <p className="empty">No hay valores para graficar en esta selección.</p>;
  return <>
    <div className="chart forecast-chart" role="img" aria-label="Siniestros observados, pronóstico mensual e intervalos">
      <ResponsiveContainer width="100%" height={340} minWidth={0}>
        <ComposedChart data={rows} margin={{left: 0, right: 12, top: 14, bottom: 5}}>
          <CartesianGrid stroke="#e3e9ec" vertical={false}/>
          <XAxis dataKey="date" minTickGap={28} tickFormatter={d => d.slice(0, 7)}/>
          <YAxis width={55} tickFormatter={shortAmount} domain={['auto', 'auto']}/>
          <Tooltip filterNull={false} content={({active, payload}) =>
            active && payload?.[0] ? <ValueTip row={payload[0].payload as ChartRow} unit={unit}/> : null}/>
          {rows.some(r => r.date === cutoff) && <ReferenceLine x={cutoff} stroke="#93a7b0" strokeDasharray="4 4"/>}
          <Area dataKey="band95" stroke="none" fill="#bfddd8" fillOpacity={.55} connectNulls={false} isAnimationActive={false}/>
          <Area dataKey="band80" stroke="none" fill="#71bab1" fillOpacity={.42} connectNulls={false} isAnimationActive={false}/>
          {rows.flatMap((row, index) => (['band95', 'band80'] as const).map(key => {
            const band = row[key];
            // A single calibrated month has no area width. Preserve its limits as a bar.
            if (!band || rows[index - 1]?.[key] || rows[index + 1]?.[key]) return null;
            return <ReferenceLine key={row.date + key} segment={[{x: row.date, y: band[0]}, {x: row.date, y: band[1]}]}
              stroke={key === 'band95' ? '#b6d8d2' : '#36958b'} strokeWidth={key === 'band95' ? 6 : 3}/>;
          }))}
          <Line type="linear" dataKey="observed" stroke="#174f69" strokeWidth={2} connectNulls={false} dot={false} isAnimationActive={false}/>
          <Line type="linear" dataKey="point" stroke="#268f79" strokeWidth={2} strokeDasharray="5 4"
            connectNulls={false} dot={{r: 3, fill: '#268f79'}} isAnimationActive={false}/>
        </ComposedChart>
      </ResponsiveContainer>
    </div>
    <ul className="forecast-legend" aria-label="Leyenda del gráfico">
      <li><i className="forecast-key observed"/>Observado</li>
      <li><i className="forecast-key projected"/>Pronóstico</li>
      {rows.some(r => r.band80) && <li><i className="forecast-key band80"/>Intervalo 80%</li>}
      {rows.some(r => r.band95) && <li><i className="forecast-key band95"/>Intervalo 95%</li>}
    </ul>
  </>;
}

function Range({value, unit}: {value: [number, number] | null; unit: Unit}) {
  return value === null ? <>—</> : <>{amount(value[0], unit)} a {amount(value[1], unit)}</>;
}

export function ForecastTable({rows, unit, legacy = false}: {rows: Estimate[]; unit: Unit; legacy?: boolean}) {
  return <div className="table-scroll" tabIndex={0} role="region" aria-label="Pronósticos por mes">
    <table className="forecast-table">
      <thead><tr><th scope="col">Período</th><th scope="col">Pronóstico</th>{legacy && <th scope="col">Observado</th>}
        <th scope="col">Intervalo 80%</th><th scope="col">Intervalo 95%</th>
        {!legacy && <th scope="col">Disponibilidad simulada</th>}<th scope="col">Momento de ejecución</th></tr></thead>
      <tbody>{rows.map(r => <tr key={r.date}>
        <th scope="row">{r.date}</th><td>{amount(r.value, unit)}</td>{legacy && <td>{amount(r.observed ?? null, unit)}</td>}
        <td><Range value={r.interval['80']} unit={unit}/></td><td><Range value={r.interval['95']} unit={unit}/></td>
        {!legacy && <td>{r.simulated_availability}</td>}
        <td>{timingNames[r.timing] ?? r.timing}{r.value === null && <small>Sin pronóstico disponible</small>}</td>
      </tr>)}</tbody>
    </table>
  </div>;
}
