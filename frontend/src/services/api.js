const withCrop = (path, crop) => (crop ? `${path}?crop=${encodeURIComponent(crop)}` : path);
const json = (method, data) => ({ method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });

async function request(path, opts) {
  const res = await fetch(`/api${path}`, opts);
  if (!res.ok) throw new Error((await res.json().catch(() => ({}))).error || `Request failed (${res.status})`);
  return res.json();
}

export const api = {
  state: (crop) => request(withCrop('/state', crop)),
  step: (crop) => request(withCrop('/simulate/step', crop), { method: 'POST' }),
  irrigate: (crop) => request(withCrop('/simulate/irrigate', crop), { method: 'POST' }),
  history: (limit) => request(`/history?limit=${limit}`),
  alertHistory: () => request('/alerts/history'),
  crops: () => request('/crops/list'),
  calendar: (crop, sowing) => request(`/calendar?crop=${encodeURIComponent(crop)}&sowing=${sowing}`),
  chat: (message, context, crop, lang) => request('/chat', json('POST', { message, context, crop, lang })),
  connectSheet: (link) => request('/source', json('POST', { link })),
  disconnectSheet: () => request('/source', { method: 'DELETE' }),
  templateUrl: () => '/api/source/template',
  pdfUrl: (crop) => `/api${withCrop('/report/pdf', crop)}`,
  csvUrl: () => '/api/report/csv',
};
