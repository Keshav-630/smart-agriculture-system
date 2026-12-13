import React from 'react';
import { ArrowBigUp, Delete, X } from 'lucide-react';
import { LAYOUTS, keyLabel } from './services/keyboards';

export function Keypad({ lang, text, shift, setShift, onKey, onBackspace, onClose }) {
  const hold = (e) => e.preventDefault(); // keep the cursor in the text box
  const press = (c) => { onKey(c); if (shift) setShift(false); };
  return <div className="keypad" lang={lang} role="group" aria-label={text.keypad} onMouseDown={hold}>
    <div className="keypad-head"><span>{text.keypad}</span><button type="button" onClick={onClose} aria-label={text.hideKeypad} title={text.hideKeypad}><X size={16}/></button></div>
    {LAYOUTS[lang].map((keys, r) => <div className="key-row" key={r}>
      {r === 3 && <button type="button" className={`key wide ${shift ? 'on' : ''}`} aria-pressed={shift} aria-label="Shift" onClick={() => setShift(!shift)}><ArrowBigUp size={17}/></button>}
      {keys.map(([code, normal, upper]) => { const c = shift ? upper : normal; return <button type="button" className="key" key={code} onClick={() => press(c)}>{keyLabel(c)}</button>; })}
      {r === 3 && <button type="button" className="key wide" aria-label={text.backspace} onClick={onBackspace}><Delete size={17}/></button>}
    </div>)}
    <div className="key-row"><button type="button" className="key space" onClick={() => press(' ')}>{text.space}</button></div>
  </div>;
}
