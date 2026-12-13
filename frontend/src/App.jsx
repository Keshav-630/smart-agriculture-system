import React, { useEffect, useState } from 'react';
import {
  Activity, Bell, CalendarDays, CheckCircle2, Cloud, CloudRain, CloudSun, Droplets, FileBarChart, FlaskConical,
  Home, Layers3, Lightbulb, MapPin, Menu, MessageCircle, RefreshCw, Sprout, Sun, Thermometer,
  Waves, Wind, X, XCircle, Zap, Beaker, WifiOff, Database
} from 'lucide-react';
import { api } from './services/api';
import { useFarm } from './services/useFarm';
import { useChat } from './services/useChat';
import { Panel } from './pages/shared';
import { METRICS, Trend, useMetric } from './pages/charts';
import { DataSourcePage } from './pages/DataSource';
import { ChatPanel } from './ChatPanel';
import { AlertsPage, CalendarPage, ChatPage, CropPage, FertilizerPage, IrrigationPage, ReportsPage, SoilPage, WeatherPage } from './pages/Modules';

const navItems = [
  { label: 'Dashboard', icon: Home },
  { label: 'Crop Recommendation', icon: Sprout },
  { label: 'Fertilizer Recommendation', icon: FlaskConical },
  { label: 'Weather Forecast', icon: Cloud },
  { label: 'Smart Irrigation', icon: Droplets },
  { label: 'Soil Health Analysis', icon: Layers3 },
  { label: 'Farming Calendar', icon: CalendarDays },
  { label: 'Reports & Analytics', icon: FileBarChart },
  { label: 'Alerts & Notifications', icon: Bell },
  { label: 'AI Farming Chatbot', icon: MessageCircle },
  { label: 'Data Source', icon: Database },
];

function Metric({ icon: Icon, label, value, unit, tone }) {
  return <div className={`metric ${tone}`}><div className="metric-icon"><Icon size={21}/></div><div><div className="metric-label">{label}</div><div className="metric-value">{value}<small>{unit}</small></div></div></div>;
}

function Sidebar({ active, setActive, open, close, state }) {
  return <><div className={`mobile-scrim ${open ? 'show' : ''}`} onClick={close}/><aside className={`sidebar ${open ? 'open' : ''}`}>
    <div className="brand"><div className="brand-mark"><Sprout size={30}/></div><div><b>Smart Agriculture</b><b>System</b></div><button className="mobile-close" onClick={close} aria-label="Close menu"><X size={19}/></button></div>
    <nav>{navItems.map(({ label, icon: Icon }) => <button key={label} className={`nav-link ${active === label ? 'active' : ''}`} onClick={() => { setActive(label); close(); }}><Icon size={19}/><span>{label}</span></button>)}</nav>
    <div className="sidebar-bottom"><button className="simulation-tag" onClick={() => { setActive('Data Source'); close(); }}><span className="pulse-dot"/> {!state ? 'Connecting…' : state.simulated ? 'Simulated field data' : 'Google Sheet data'}</button><div className="sidebar-foot"><span className="avatar">FM</span><div><b>Farm Manager</b><small>Demo workspace</small></div></div></div>
  </aside></>;
}

function WeatherPanel({ w }) {
  const c = w.current;
  return <Panel title="Weather Forecast" icon={CloudSun} action={<span className="location-mini"><MapPin size={13}/> {w.location} · {w.live ? 'live' : 'offline sample'}</span>}>
    <div className="weather-now"><div className="weather-symbol">{c.icon}</div><div className="weather-temp">{Math.round(c.temperature)}<span>°C</span><small>{c.label}</small></div><div className="weather-details"><span><Droplets size={14}/> Humidity: <b>{c.humidity}%</b></span><span><Wind size={14}/> Wind: <b>{c.wind} km/h</b></span><span><Waves size={14}/> Rain today: <b>{w.daily[0].rain} mm</b></span></div></div>
    <div className="forecast-title">7-day forecast</div>
    <div className="forecast-row">{w.daily.map((d) => <div className="forecast-day" key={d.date}><b>{d.date.length > 5 ? new Date(d.date).toLocaleDateString('en-IN', { weekday: 'short' }) : d.date}</b><span>{d.icon}</span><small>{d.tmax}°/{d.tmin}°</small></div>)}</div>
  </Panel>;
}

function Dashboard({ state, history, updated, onRefresh }) {
  const [metric, picker] = useMetric();
  const m = state.reading, best = state.crops.best, f = state.fertilizer, irr = state.irrigation;
  const alerting = state.alerts.filter((a) => ['critical', 'warning'].includes(a.level)).length;
  return <>
    <div className="welcome-banner"><div className="welcome-copy"><div className="welcome-leaf"><Sprout size={35}/></div><div><h2>Welcome, Farmer!</h2><p>Monitor farm conditions, get AI recommendations<br className="desktop-only"/> and manage your farm smartly.</p></div></div><div className="banner-note">GROW SMARTER · FARM BETTER</div></div>
    <div className="section-title-row"><div className="section-title"><Activity size={18}/> Live Field Data <span className="simulated-label">{state.simulated ? 'SIMULATED READINGS' : 'GOOGLE SHEETS DATA'}</span></div><div className="updated">Last updated: {updated}<button onClick={onRefresh} title={state.simulated ? 'Create a new simulated reading' : 'Check the sheet now'} aria-label="Refresh"><RefreshCw size={15}/></button></div></div>
    <div className="metrics-grid">
      <Metric icon={Thermometer} label="Temperature" value={m.temperature} unit="°C" tone="peach"/>
      <Metric icon={Droplets} label="Humidity" value={Math.round(m.humidity)} unit="%" tone="blue"/>
      <Metric icon={Sprout} label="Soil Moisture" value={Math.round(m.moisture)} unit="%" tone="green"/>
      <Metric icon={FlaskConical} label="Soil pH" value={m.ph} unit="" tone="mint"/>
      <Metric icon={Beaker} label="NPK (kg/ha)" value={`${Math.round(m.n)}/${Math.round(m.p)}/${Math.round(m.k)}`} unit="" tone="lime"/>
      <Metric icon={Sun} label="Light Intensity" value={Math.round(m.light)} unit="%" tone="yellow"/>
      <Metric icon={CloudRain} label="Rain, 30 days" value={Math.round(m.rainfall)} unit=" mm" tone="sky"/>
    </div>
    <div className="dashboard-grid">
      <Panel title="AI Crop Recommendation" icon={Sprout} className="crop-panel"><div className="crop-content">
        <div className="crop-photo"><div className="crop-emoji">{best.icon}</div></div>
        <div className="crop-main"><span className="best-match">Best match</span><h2>{best.crop}</h2><span className="score-pill">Suitability index: {best.score}%</span>
          <ul className="check-list">{state.crops.reasons.slice(0, 4).map((r) => <li key={r.key} className={r.ok ? '' : 'no'}>{r.ok ? <CheckCircle2/> : <XCircle/>} {r.text}</li>)}</ul></div>
        <div className="other-crops"><b>Next closest crops</b>{state.crops.alternatives.slice(0, 3).map((a) => <span key={a.crop}>{a.icon} {a.crop} <strong>{a.score}%</strong></span>)}</div></div></Panel>
      <WeatherPanel w={state.weather}/>
      <Panel title={`Fertilizer Recommendation for ${f.crop}`} icon={FlaskConical} className="fert-panel">
        <div className="fert-values">{f.nutrients.map((n) => <div key={n.key}><i className={n.key}>{n.key.toUpperCase()}</i><span>{n.nutrient}</span><b>{n.dose_kg_ha} <small>kg/ha</small></b></div>)}</div>
        <div className="fert-tip"><CheckCircle2 size={17}/> Suggested N:P:K {f.ratio}. {f.notes[0]}</div></Panel>
      <Panel title="Smart Irrigation" icon={Droplets} className="irrigation-panel"><div className="irrigation-content">
        <div className="gauge-wrap"><div className="gauge" style={{ '--gauge': `${Math.min(100, m.moisture) * 1.8}deg` }}><div className="gauge-inner"><b>{Math.round(m.moisture)}%</b><small>Soil moisture</small></div></div></div>
        <div className="irrigation-advice"><b><Droplets size={16}/> {irr.status}</b><p>{irr.advice}</p><strong>{irr.needed ? `Suggested: ~${irr.suggested_mm} mm` : 'No immediate irrigation'}</strong></div></div></Panel>
    </div>
    <div className="bottom-grid">
      <Panel title={`${METRICS[metric][0]} trend`} icon={Activity} action={picker}><Trend data={history} series={[[metric, '#15945b']]}/></Panel>
      <Panel title="Quick Overview" icon={Zap}><div className="overview-list">
        <div><span><span className="status-dot green-dot"/> Crop recommendation ready</span><b>{best.crop} · {best.score}%</b></div>
        <div><span><span className={`status-dot ${irr.needed ? 'amber-dot' : 'green-dot'}`}/> Irrigation status</span><b>{irr.status}</b></div>
        <div><span><span className={`status-dot ${alerting ? 'amber-dot' : 'blue-dot'}`}/> Active alerts</span><b>{alerting ? `${alerting} need attention` : 'None'}</b></div>
        <div><span><span className="status-dot blue-dot"/> Soil health</span><b>{state.soil.overall}/100 · {state.soil.grade}</b></div></div></Panel>
    </div>
  </>;
}

export default function App() {
  const [active, setActive] = useState('Dashboard');
  const [crop, setCrop] = useState('');
  const [crops, setCrops] = useState([]);
  const [mobileOpen, setMobileOpen] = useState(false);
  const { state, history, error, auto, setAuto, run, updated } = useFarm(crop);
  const chat = useChat(crop);
  const refresh = () => run(api.step).catch(() => run());
  const online = Boolean(state) && !error;
  useEffect(() => { if (!crops.length) api.crops().then(setCrops).catch(() => {}); }, [online, crops.length]); // retried once the backend answers
  const alerting = state ? state.alerts.filter((a) => ['critical', 'warning'].includes(a.level)).length : 0;

  const props = { state, history, crops, crop, setCrop, run, chat };
  const pages = {
    'Crop Recommendation': <CropPage {...props}/>, 'Fertilizer Recommendation': <FertilizerPage {...props}/>, 'Weather Forecast': <WeatherPage {...props}/>,
    'Smart Irrigation': <IrrigationPage {...props}/>, 'Soil Health Analysis': <SoilPage {...props}/>, 'Farming Calendar': <CalendarPage {...props}/>,
    'Reports & Analytics': <ReportsPage {...props}/>, 'Alerts & Notifications': <AlertsPage {...props}/>, 'AI Farming Chatbot': <ChatPage {...props}/>, 'Data Source': <DataSourcePage {...props}/>,
  };

  return <div className="app-shell"><Sidebar active={active} setActive={setActive} open={mobileOpen} close={() => setMobileOpen(false)} state={state}/>
    <main className="main-area"><header className="topbar"><button className="menu-button" onClick={() => setMobileOpen(true)} aria-label="Open menu"><Menu/></button>
      <div className="top-title"><div className="top-logo"><Sprout size={27}/></div><div><h1>Smart Agriculture System</h1><p>AI-Based Crop and Fertilizer Recommendation</p></div></div>
      <div className="top-actions"><span className="location-pill"><MapPin size={15}/> {state?.farm || 'Loading…'}</span>
        <button className="icon-button" title="Notifications" onClick={() => setActive('Alerts & Notifications')}><Bell size={20}/>{alerting > 0 && <i>{alerting}</i>}</button></div></header>
      <div className="page-content">
        {error && <div className="offline-banner"><WifiOff size={16}/> Can't reach the backend ({error}). Start it with <code>python app.py</code> in <code>backend/</code>.</div>}
        {!state ? <div className="loading">{error ? '' : 'Loading field data…'}</div>
          : active === 'Dashboard' ? <Dashboard state={state} history={history} updated={updated} onRefresh={refresh}/> : pages[active]}
      </div>
      <footer className="page-footer"><span>© 2026 Smart Agriculture System</span><span><span className="pulse-dot"/> Auto refresh {auto ? 'ON' : 'OFF'} <button onClick={() => setAuto((v) => !v)}>{auto ? 'Pause' : 'Resume'}</button></span></footer></main>
    {active === 'Dashboard' && state && <aside className="right-rail"><ChatPanel chat={chat} simulated={state.simulated}/><div className="rail-tip"><Lightbulb size={17}/><div><b>Weather tip</b><p>{state.weather.advice[0]}</p></div></div></aside>}
  </div>;
}
