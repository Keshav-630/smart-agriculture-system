import React, { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Keyboard, RotateCcw, Send, Sprout } from 'lucide-react';
import { Keypad } from './Keypad';
import { kannadaFor } from './services/keyboards';
import { TEXT } from './services/useChat';

const MAX = 500;

export function ChatPanel({ chat, simulated }) {
  const { lang, keypad } = chat, t = TEXT[lang];
  const [input, setInput] = useState(''), [shift, setShift] = useState(false);
  const box = useRef(null), field = useRef(null), caret = useRef(null);
  // Scroll only the message list. scrollIntoView would drag the whole page down to the chat.
  useEffect(() => { if (box.current) box.current.scrollTop = box.current.scrollHeight; }, [chat.messages, chat.busy, keypad]);
  // After inserting a character in the middle of the text, put the cursor back behind it.
  useLayoutEffect(() => { if (caret.current !== null) { field.current.setSelectionRange(caret.current, caret.current); caret.current = null; } }, [input]);

  const replace = (from, to, text) => {
    const v = field.current.value, next = v.slice(0, from) + text + v.slice(to);
    if (next.length > MAX) return;
    caret.current = from + text.length; setInput(next); field.current.focus({ preventScroll: true });
  };
  const type = (c) => replace(field.current.selectionStart, field.current.selectionEnd, c);
  const backspace = () => {
    const { selectionStart: a, selectionEnd: b, value } = field.current;
    if (a !== b) replace(a, b, ''); else if (a > 0) replace(a - [...value.slice(0, a)].pop().length, a, '');
  };
  const onKeyDown = (e) => {
    if (e.key === 'Shift') setShift(true);
    const c = lang === 'kn' ? kannadaFor(e) : null;
    if (c) { e.preventDefault(); type(c); }
  };
  const choose = (next) => { chat.setLang(next); setShift(false); field.current.focus({ preventScroll: true }); };
  const submit = (e) => { e.preventDefault(); if (chat.busy || !input.trim()) return; chat.send(input); setInput(''); };

  return <section className={`chat-panel ${keypad ? 'with-keypad' : ''}`} lang={lang}>
    <div className="chat-head"><div className="bot-icon"><Sprout size={19}/></div><div><h3>{t.title}</h3><small><span className="online-dot"/> {t.live(simulated)}</small></div>
      <button className="chat-clear" onClick={chat.clear} disabled={chat.busy} title={t.newChat} aria-label={t.newChat}><RotateCcw size={15}/></button></div>
    <div className="lang-switch" role="group" aria-label="Language / ಭಾಷೆ">
      {[['en', 'English'], ['kn', 'ಕನ್ನಡ']].map(([id, label]) => <button key={id} type="button" lang={id} aria-pressed={lang === id} className={lang === id ? 'on' : ''} disabled={chat.busy} onClick={() => choose(id)}>{label}</button>)}</div>
    <div className="chat-messages" ref={box} role="log" aria-live="polite">{chat.messages.map((m, i) => <div key={i} lang={m.lang} className={`chat-message ${m.from} ${m.error ? 'failed' : ''}`}>{m.text}</div>)}
      {chat.busy && <div className="chat-message bot">{t.thinking}</div>}</div>
    <div className="quick-prompts">{chat.suggestions.map((s) => <button key={s} disabled={chat.busy} onClick={() => chat.send(s)}>{s}</button>)}</div>
    <form className="chat-input" onSubmit={submit}>
      <button type="button" className={`keypad-toggle ${keypad ? 'on' : ''}`} aria-pressed={keypad} title={keypad ? t.hideKeypad : t.showKeypad} aria-label={keypad ? t.hideKeypad : t.showKeypad} onClick={() => chat.setKeypad(!keypad)}><Keyboard size={18}/></button>
      <input ref={field} lang={lang} inputMode={keypad ? 'none' : 'text'} value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={onKeyDown} onKeyUp={(e) => e.key === 'Shift' && setShift(false)} placeholder={t.placeholder} aria-label={t.question} maxLength={MAX}/>
      <button aria-label={t.send} disabled={chat.busy || !input.trim()}><Send size={18}/></button></form>
    {keypad && <Keypad lang={lang} text={t} shift={shift} setShift={setShift} onKey={type} onBackspace={backspace} onClose={() => chat.setKeypad(false)}/>}
  </section>;
}
