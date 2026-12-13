import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from './api';

const REFRESH_MS = 5000;
const fmt = (ts) => new Date(ts).toLocaleString('en-IN', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit', second: '2-digit' });

/** Loads state + history from the backend and keeps both refreshed. */
export function useFarm(crop) {
  const [state, setState] = useState(null);
  const [history, setHistory] = useState([]);
  const [error, setError] = useState(null);
  const [auto, setAuto] = useState(true);
  const seq = useRef(0);

  /** action: a call that changes something on the server and returns the new state. Its errors go to the caller. */
  const load = useCallback(async (action) => {
    const id = ++seq.current;
    let s;
    if (action) s = await action(crop);
    try {
      s = s || await api.state(crop);
      const h = await api.history(60);
      if (id !== seq.current) return; // a newer request (e.g. after changing crop) has replaced this one
      setState(s); setHistory(h.map((r) => ({ ...r, time: r.ts.slice(11, 19) }))); setError(null);
    } catch (e) { if (id === seq.current) setError(e.message || 'Backend unreachable'); }
  }, [crop]);

  useEffect(() => { load(); }, [load]);
  useEffect(() => {
    if (!auto) return undefined;
    const id = setInterval(() => load(), REFRESH_MS);
    return () => clearInterval(id);
  }, [auto, load]);

  return { state, history, error, auto, setAuto, run: load, updated: state ? fmt(state.reading.ts) : '' };
}
