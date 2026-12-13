import React, { useState } from 'react';
import { AlertTriangle, CheckCircle2, Database, Download, Link2, Table2 } from 'lucide-react';
import { api } from '../services/api';
import { Hero, Panel } from './shared';

export function DataSourcePage({ state, run }) {
  const [link, setLink] = useState(''), [busy, setBusy] = useState(false), [msg, setMsg] = useState(null);
  const src = state.source, sheet = src.mode === 'google_sheets';
  const act = async (fn, done) => {
    setBusy(true); setMsg(null);
    try { await run(fn); setMsg({ ok: true, text: done }); setLink(''); } catch (e) { setMsg({ text: e.message }); }
    setBusy(false);
  };
  return <div className="module-page">
    <Hero title="Data source" desc="Choose where the field readings come from. Every page updates from this source." icon={Database}/>
    <div className="two-col">
      <Panel title={sheet ? 'Google Sheet connected' : 'Simulation running'} icon={Database}>
        <p className="body-text">{sheet ? `The sheet is checked every ${src.interval} seconds. A new reading is saved whenever its newest row changes.`
          : `A new simulated reading is created every ${src.interval} seconds. Values drift between real rows of the crop dataset, so the recommendations change too.`}</p>
        {sheet && src.checked && <p className="fine">Last checked: {src.checked.slice(11)}</p>}
        {src.error && <div className="alert-item critical"><AlertTriangle size={18}/><div><b>The sheet can't be read</b><span>{src.error} The last values received are still shown.</span></div></div>}
        {sheet && <button className="btn ghost" disabled={busy} onClick={() => act(() => api.disconnectSheet(), 'Back to simulated readings.')}>Use simulation instead</button>}
      </Panel>
      <Panel title={sheet ? 'Connect a different sheet' : 'Connect a Google Sheet'} icon={Link2}>
        <form className="source-form" onSubmit={(e) => { e.preventDefault(); act(() => api.connectSheet(link), 'Connected. The website now uses your sheet.'); }}>
          <label htmlFor="sheet-link">Google Sheets link</label>
          <input id="sheet-link" value={link} onChange={(e) => setLink(e.target.value)} placeholder="https://docs.google.com/spreadsheets/d/…"/>
          <button className="btn" disabled={busy || !link.trim()}>{busy ? 'Checking…' : 'Connect'}</button>
        </form>
        {msg && <p className={msg.ok ? 'ok-text' : 'error-text'} role="status">{msg.ok ? <CheckCircle2 size={15}/> : <AlertTriangle size={15}/>} {msg.text}</p>}
      </Panel>
    </div>
    <Panel title="Set up the sheet" icon={Table2} action={<a className="btn ghost" href={api.templateUrl()}><Download size={15}/> Template CSV</a>}>
      <ol className="steps">
        <li>Create a Google Sheet, then choose File → Import and upload the template.</li>
        <li>Choose Share → General access → Anyone with the link (Viewer).</li>
        <li>Copy the link from the address bar and paste it above.</li>
        <li>Add a new row at the bottom, or edit the last one. The website always uses the last complete row.</li>
      </ol>
      <p className="fine">Columns: temperature (°C), humidity (%), moisture (%), ph, n, p, k (kg/ha), rainfall (mm, 30-day total), light (%). To make the sheet change by itself, use the script in google_sheets/auto_update.gs.</p>
    </Panel></div>;
}
