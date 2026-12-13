import React, { useState } from 'react';
import { CartesianGrid, Legend, Line, LineChart, ReferenceArea, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

export const METRICS = {
  moisture: ['Soil moisture', '%'], temperature: ['Temperature', '°C'], humidity: ['Humidity', '%'], ph: ['Soil pH', ''],
  n: ['Nitrogen', 'kg/ha'], p: ['Phosphorus', 'kg/ha'], k: ['Potassium', 'kg/ha'], rainfall: ['Rainfall (30 days)', 'mm'], light: ['Light intensity', '%'],
};
const tick = { fontSize: 11, fill: '#66756b' };

/** series: [[key, color], …] – all in the same unit, so one axis is enough. */
export function Trend({ data, series, band, domain, large }) {
  const unit = METRICS[series[0][0]][1];
  return <div className={`chart-wrap ${large ? 'large' : ''}`}><ResponsiveContainer width="100%" height="100%"><LineChart data={data} margin={{ top: 6, right: 12, left: -12, bottom: 0 }}>
    <CartesianGrid vertical={false} stroke="#e8eee9"/>
    {band && <ReferenceArea y1={band[0]} y2={band[1]} fill="#15945b" fillOpacity={0.1} ifOverflow="extendDomain"/>}
    <XAxis dataKey="time" tick={tick} minTickGap={40} tickLine={false} axisLine={{ stroke: '#d5dfd7' }}/>
    <YAxis tick={tick} domain={domain || ['auto', 'auto']} tickLine={false} axisLine={false}/>
    <Tooltip formatter={(v, name) => [`${v} ${unit}`, name]}/>
    {series.length > 1 && <Legend wrapperStyle={{ fontSize: 12 }} formatter={(v) => <span style={{ color: '#44564b' }}>{v}</span>}/>}
    {series.map(([key, color]) => <Line key={key} type="monotone" dataKey={key} name={METRICS[key][0]} stroke={color} strokeWidth={2} dot={false} activeDot={{ r: 4 }} isAnimationActive={false}/>)}
  </LineChart></ResponsiveContainer></div>;
}

export function useMetric(initial = 'moisture') {
  const [metric, setMetric] = useState(initial);
  const picker = <label className="crop-select">Measurement<select value={metric} onChange={(e) => setMetric(e.target.value)}>{Object.entries(METRICS).map(([k, [n]]) => <option key={k} value={k}>{n}</option>)}</select></label>;
  return [metric, picker];
}
