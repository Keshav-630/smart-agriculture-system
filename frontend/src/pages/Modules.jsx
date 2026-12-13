import React, { useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, Download, FileBarChart, Info, Layers3, Droplets, Sprout, FlaskConical, Cloud, CalendarDays, Bell, History, MessageCircle, Wind, XCircle } from 'lucide-react';
import { api } from '../services/api';
import { Chip, CropSelect, Hero, Panel } from './shared';
import { METRICS, Trend, useMetric } from './charts';
import { ChatPanel } from '../ChatPanel';

export function CropPage({ state, crops, crop, setCrop }) {
  const all = state.crops.all.slice(0, 10);
  const m = state.crops.model_metrics || {};
  return <div className="module-page">
    <Hero title="AI-based crop suitability" desc="22 crops ranked from the latest soil and climate values. The ranking updates with every reading." icon={Sprout}/>
    <div className="two-col">
      <Panel title="Ranked crops" icon={Sprout} action={<CropSelect crops={crops} value={crop} onChange={setCrop} best={state.crops.best.crop}/>}>
        {all.map((c, i) => <div className="bar-row" key={c.crop}><span>{c.icon} {c.crop}{i === 0 && <em className="best-tag">Best</em>}</span><div className="bar"><i style={{ width: `${c.score}%` }}/></div><b>{c.score}%</b></div>)}
        <p className="fine">Top 10 of 22. Suitability averages the AI model's probability and the fit to each crop's growing range. It compares crops; it is not a yield guarantee. The crop you select is used on the other pages.</p>
      </Panel>
      <Panel title={`Why ${state.crops.best.crop}?`} icon={CheckCircle2}>
        <ul className="plain-list">{state.crops.reasons.map((r) => <li key={r.key} className={r.ok ? '' : 'no'}>{r.ok ? <CheckCircle2 size={14}/> : <XCircle size={14}/>} {r.text}</li>)}</ul>
        {m.holdout_accuracy && <div className="note"><Info size={14}/> <span>Model accuracy: {(m.cv_accuracy_mean * 100).toFixed(1)}% in 5-fold cross-validation ({m.dataset} dataset, {m.rows} rows). {m.note}</span></div>}
      </Panel>
    </div></div>;
}

export function FertilizerPage({ state, crops, crop, setCrop }) {
  const f = state.fertilizer;
  return <div className="module-page">
    <Hero title="Nutrient planning" desc={`Fertilizer guidance for ${f.crop} based on current NPK status.`} icon={FlaskConical}/>
    <Panel title={`Suggested N:P:K for ${f.crop}: ${f.ratio} kg/ha`} icon={FlaskConical} action={<CropSelect crops={crops} value={crop} onChange={setCrop} best={state.crops.best.crop}/>}>
      <div className="table-wrap"><table className="data-table"><thead><tr><th>Nutrient</th><th>Soil value (kg/ha)</th><th>Status</th><th>Standard dose</th><th>Suggested dose</th></tr></thead>
        <tbody>{f.nutrients.map((n) => <tr key={n.key}><td>{n.nutrient}</td><td>{n.current}</td><td><Chip s={n.status}/></td><td>{n.standard_dose}</td><td><b>{n.dose_kg_ha}</b></td></tr>)}</tbody></table></div>
      <div className="products">{f.products.map((p) => <div key={p.name}><span>{p.name}</span><b>{p.kg_ha} <small>kg/ha</small></b><em>{p.when}</em></div>)}</div>
      <ul className="plain-list">{f.notes.map((n) => <li key={n}><Info size={14}/> {n}</li>)}</ul>
    </Panel></div>;
}

export function WeatherPage({ state }) {
  const w = state.weather, c = w.current;
  return <div className="module-page">
    <Hero title="Weather outlook" desc={`${w.location} · ${w.live ? 'Live data from Open-Meteo' : 'Offline sample (Open-Meteo unreachable)'}`} icon={Cloud}/>
    <div className="two-col">
      <Panel title="Now" icon={Cloud}><div className="weather-now"><div className="weather-symbol">{c.icon}</div><div className="weather-temp">{c.temperature}<span>°C</span><small>{c.label}</small></div>
        <div className="weather-details"><span><Droplets size={14}/> Humidity: <b>{c.humidity}%</b></span><span><Wind size={14}/> Wind: <b>{c.wind} km/h</b></span><span>Rain now: <b>{c.rain} mm</b></span></div></div></Panel>
      <Panel title="Farming suggestions" icon={CheckCircle2}><ul className="plain-list">{w.advice.map((a) => <li key={a}><CheckCircle2 size={14}/> {a}</li>)}</ul></Panel>
    </div>
    <Panel title="7-day forecast" icon={Cloud}><div className="forecast-row big">{w.daily.map((d) => <div className="forecast-day" key={d.date}><b>{d.date.slice(5)}</b><span>{d.icon}</span><small>{d.tmax}° / {d.tmin}°</small><small>{d.rain} mm</small></div>)}</div></Panel>
  </div>;
}

export function IrrigationPage({ state, history, crops, crop, setCrop, run }) {
  const [busy, setBusy] = useState(false), [err, setErr] = useState('');
  const apply = async () => { setBusy(true); setErr(''); try { await run(api.irrigate); } catch (e) { setErr(e.message); } setBusy(false); };
  const i = state.irrigation, [lo, hi] = i.target_range;
  return <div className="module-page">
    <Hero title="Irrigation decision support" desc="Recommendation uses soil moisture, the crop's target range and forecast rain." icon={Droplets}/>
    <div className="two-col">
      <Panel title={i.status} icon={Droplets} action={<CropSelect crops={crops} value={crop} onChange={setCrop} best={state.crops.best.crop}/>}>
        <div className="big-number">{state.reading.moisture}<small>% soil moisture</small></div>
        <p>{i.advice}</p>
        <p><b>{i.needed ? `Suggested application: about ${i.suggested_mm} mm` : 'No irrigation needed right now'}</b></p>
        <p className="fine">Forecast rain next 24 h: {i.rain_next_24h} mm. Target range for {state.crop}: {lo}–{hi}%.</p>
        {state.simulated && i.needed && <button className="btn" disabled={busy} onClick={apply}><Droplets size={15}/> Irrigate the simulated field</button>}
        {err && <p className="error-text">{err}</p>}
      </Panel>
      <Panel title="Moisture trend vs target" icon={Droplets}><Trend data={history} series={[['moisture', '#15945b']]} band={[lo, hi]} domain={[0, 100]} large/><p className="fine">The shaded band is the target range for {state.crop}.</p></Panel>
    </div></div>;
}

export function SoilPage({ state, crops, crop, setCrop }) {
  const h = state.soil;
  return <div className="module-page">
    <Hero title="Soil quality overview" desc={`Each parameter is scored against the ideal range for ${h.reference_crop}.`} icon={Layers3}/>
    <Panel title={`Soil health ${h.overall}/100 · ${h.grade}`} icon={Layers3} action={<CropSelect crops={crops} value={crop} onChange={setCrop} best={state.crops.best.crop}/>}>
      {h.items.map((x) => <div className="bar-row" key={x.key}><span>{x.label}: {x.value}{x.unit}</span><div className="bar"><i className={x.status !== 'optimal' ? 'warn' : ''} style={{ width: `${x.score}%` }}/></div><Chip s={x.status}/></div>)}
      <p className="fine">Ideal ranges are reference values, not a substitute for a laboratory soil test.</p>
    </Panel></div>;
}

export function CalendarPage({ state, crops, crop, setCrop }) {
  const [sowing, setSowing] = useState(new Date().toISOString().slice(0, 10));
  const [plan, setPlan] = useState(null), [err, setErr] = useState('');
  const chosen = crop || state.crop;
  useEffect(() => { api.calendar(chosen, sowing).then((p) => { setPlan(p); setErr(''); }).catch((e) => setErr(e.message)); }, [chosen, sowing, state.reading.ts]);
  return <div className="module-page">
    <Hero title="Seasonal farm planner" desc="A dated plan using the current fertilizer doses. Tasks in the next 7 days are checked against the forecast." icon={CalendarDays}/>
    <Panel title={`${chosen} plan`} icon={CalendarDays} action={<div className="inline-controls"><CropSelect crops={crops} value={crop} onChange={setCrop} best={state.crops.best.crop}/><label className="crop-select">{plan?.start_label || 'Sowing date'}<input type="date" value={sowing} onChange={(e) => e.target.value && setSowing(e.target.value)}/></label></div>}>
      {err && <p className="error-text">{err}</p>}
      <div className="timeline">{plan?.events.map((e) => <div key={e.title + e.date} className="tl-item"><time>{new Date(e.date).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })}</time><div><b>{e.title}</b><span>{e.detail}</span>{e.weather && <em><Cloud size={13}/> {e.weather}</em>}</div></div>)}</div>
      <p className="fine">Generic schedule – adjust to local season, variety and advisories.</p>
    </Panel></div>;
}

export function ReportsPage({ history, crop }) {
  const [metric, picker] = useMetric();
  const vals = history.map((r) => r[metric]);
  const stats = vals.length ? [['Latest', vals[vals.length - 1]], ['Average', +(vals.reduce((a, b) => a + b, 0) / vals.length).toFixed(1)], ['Lowest', Math.min(...vals)], ['Highest', Math.max(...vals)]] : [];
  return <div className="module-page">
    <Hero title="Farm performance reports" desc="Saved readings and the crop recommended for each one, with downloadable reports." icon={FileBarChart}/>
    <Panel title="Download" icon={Download}><div className="btn-row"><a className="btn" href={api.pdfUrl(crop)}><Download size={15}/> PDF report</a><a className="btn ghost" href={api.csvUrl()}><Download size={15}/> CSV history</a></div></Panel>
    <Panel title={`${METRICS[metric][0]} history${METRICS[metric][1] ? ` (${METRICS[metric][1]})` : ''}`} icon={FileBarChart} action={picker}>
      <div className="stat-row">{stats.map(([k, v]) => <div key={k}><small>{k}</small><b>{v}</b></div>)}</div>
      <Trend data={history} series={[[metric, '#15945b']]} large/></Panel>
    <Panel title="Nutrients over time (kg/ha)" icon={FlaskConical}><Trend data={history} series={[['n', '#15945b'], ['p', '#2f7fd0'], ['k', '#c9780a']]} large/></Panel>
    <Panel title="Saved readings (latest 20)" icon={History}><div className="table-wrap"><table className="data-table"><thead><tr><th>Time</th><th>Temp °C</th><th>Humidity %</th><th>Moisture %</th><th>pH</th><th>N</th><th>P</th><th>K</th><th>Rain mm</th><th>Best crop</th></tr></thead>
      <tbody>{history.slice(-20).reverse().map((r) => <tr key={r.id}><td>{r.time}</td><td>{r.temperature}</td><td>{r.humidity}</td><td>{r.moisture}</td><td>{r.ph}</td><td>{r.n}</td><td>{r.p}</td><td>{r.k}</td><td>{r.rainfall}</td><td className="nowrap"><b>{r.crop}</b> {r.score}%</td></tr>)}</tbody></table></div></Panel>
  </div>;
}

export function AlertsPage({ state }) {
  const [log, setLog] = useState([]);
  useEffect(() => { api.alertHistory().then(setLog).catch(() => {}); }, [state.reading.ts]);
  const icon = (l) => (l === 'ok' ? <CheckCircle2 size={18}/> : l === 'info' ? <Info size={18}/> : <AlertTriangle size={18}/>);
  return <div className="module-page">
    <Hero title="Farm alerts" desc="Conditions needing attention, evaluated on every new reading and forecast." icon={Bell}/>
    <Panel title={`${state.alerts.length} notification${state.alerts.length > 1 ? 's' : ''}`} icon={Bell}>
      {state.alerts.map((a) => <div key={a.title} className={`alert-item ${a.level}`}>{icon(a.level)}<div><b>{a.title}</b><span>{a.message}</span></div></div>)}</Panel>
    <Panel title="Alert history" icon={History}>{log.length === 0 ? <p className="fine">No alerts recorded yet.</p> : <div className="table-wrap"><table className="data-table"><thead><tr><th>Started</th><th>Alert</th><th>Details</th></tr></thead>
      <tbody>{log.map((a) => <tr key={a.id}><td className="nowrap">{a.ts.slice(5).replace('T', ' ')}</td><td><b>{a.title}</b></td><td>{a.message}</td></tr>)}</tbody></table></div>}</Panel></div>;
}

export function ChatPage({ state, chat }) {
  return <div className="module-page"><Hero title="Agricultural assistant" desc="Answers from the latest readings, forecast and recommendations. Try follow-ups such as “what about rice?”" icon={MessageCircle}/><div className="chat-page"><ChatPanel chat={chat} simulated={state.simulated}/></div></div>;
}
