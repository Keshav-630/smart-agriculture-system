import React from 'react';

export function Panel({ title, icon: Icon, action, children, className = '' }) {
  return <section className={`panel ${className}`}><div className="panel-head"><h3>{Icon && <Icon size={18}/>} {title}</h3>{action}</div>{children}</section>;
}

export function Hero({ eyebrow = 'SMART AGRICULTURE / MODULE', title, desc, icon: Icon }) {
  return <div className="module-hero"><div><span className="eyebrow">{eyebrow}</span><h2>{title}</h2><p>{desc}</p></div><div className="module-hero-icon"><Icon size={38}/></div></div>;
}

export const Chip = ({ s }) => <span className={`chip chip-${s}`}>{s}</span>;

export function CropSelect({ crops, value, onChange, best }) {
  return <label className="crop-select">Crop for analysis
    <select value={value} onChange={(e) => onChange(e.target.value)}>
      <option value="">Auto – best match{best ? ` (${best})` : ''}</option>
      {crops.map((c) => <option key={c.crop} value={c.crop}>{c.icon} {c.crop}</option>)}
    </select></label>;
}
