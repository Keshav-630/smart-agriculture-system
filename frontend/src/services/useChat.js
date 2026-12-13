import { useState } from 'react';
import { api } from './api';

export const TEXT = {
  en: {
    title: 'AI Farming Chatbot', live: (sim) => `Using live ${sim ? 'simulated' : 'Google Sheet'} data`, newChat: 'Start a new chat', thinking: 'Thinking…',
    placeholder: 'Ask about farming…', question: 'Your question', send: 'Send', keypad: 'English keypad', showKeypad: 'Show keypad', hideKeypad: 'Hide keypad', space: 'space', backspace: 'Delete',
    hello: 'Hello! 🌱 I answer from your latest field data. Ask about crops, fertilizer, irrigation, weather, soil, pests or harvest time.',
    failed: (e) => `I couldn't get an answer (${e}). Check that the backend is running, then ask again.`,
    suggestions: ['Suggest a crop', 'Fertilizer advice', 'Should I irrigate?', 'Any alerts?'],
  },
  kn: {
    title: 'AI ಕೃಷಿ ಸಹಾಯಕ', live: (sim) => (sim ? 'ಅನುಕರಣೆಯ ನೇರ ಮಾಹಿತಿ ಬಳಸುತ್ತಿದೆ' : 'Google Sheet ಮಾಹಿತಿ ಬಳಸುತ್ತಿದೆ'), newChat: 'ಹೊಸ ಸಂಭಾಷಣೆ', thinking: 'ಯೋಚಿಸುತ್ತಿದೆ…',
    placeholder: 'ಕೃಷಿಯ ಬಗ್ಗೆ ಕೇಳಿ…', question: 'ನಿಮ್ಮ ಪ್ರಶ್ನೆ', send: 'ಕಳುಹಿಸಿ', keypad: 'ಕನ್ನಡ ಕೀಪ್ಯಾಡ್', showKeypad: 'ಕೀಪ್ಯಾಡ್ ತೋರಿಸಿ', hideKeypad: 'ಕೀಪ್ಯಾಡ್ ಮುಚ್ಚಿ', space: 'ಖಾಲಿ ಜಾಗ', backspace: 'ಅಳಿಸಿ',
    hello: 'ನಮಸ್ಕಾರ! 🌱 ನಿಮ್ಮ ಹೊಲದ ಇತ್ತೀಚಿನ ಮಾಹಿತಿಯಿಂದ ನಾನು ಉತ್ತರಿಸುತ್ತೇನೆ. ಬೆಳೆ, ಗೊಬ್ಬರ, ನೀರಾವರಿ, ಹವಾಮಾನ, ಮಣ್ಣು, ಕೀಟ ಅಥವಾ ಕೊಯ್ಲಿನ ಬಗ್ಗೆ ಕೇಳಿ.',
    failed: (e) => `ಉತ್ತರ ಪಡೆಯಲು ಆಗಲಿಲ್ಲ (${e}). ಬ್ಯಾಕೆಂಡ್ ಚಾಲನೆಯಲ್ಲಿದೆಯೇ ನೋಡಿ, ಮತ್ತೆ ಕೇಳಿ.`,
    suggestions: ['ಬೆಳೆ ಸಲಹೆ', 'ಗೊಬ್ಬರ ಸಲಹೆ', 'ನೀರು ಹಾಕಬೇಕೇ?', 'ಎಚ್ಚರಿಕೆಗಳು ಇವೆಯೇ?'],
  },
};
const start = (lang) => ({ messages: [{ from: 'bot', lang, text: TEXT[lang].hello }], suggestions: TEXT[lang].suggestions, context: {} });
const savedLang = () => { try { return localStorage.getItem('chatLang') === 'kn' ? 'kn' : 'en'; } catch { return 'en'; } };

/** Lives in App, so the conversation and language survive switching pages. */
export function useChat(crop) {
  const [lang, setLangState] = useState(savedLang);
  const [chat, setChat] = useState(() => start(lang));
  const [keypad, setKeypad] = useState(false);
  const [busy, setBusy] = useState(false);
  const add = (message, rest = {}) => setChat((c) => ({ ...c, ...rest, messages: [...c.messages, message] }));

  const setLang = (next) => {
    if (next === lang) return;
    setLangState(next); setKeypad(true); // show that the keypad has changed too
    try { localStorage.setItem('chatLang', next); } catch { /* private window: just not remembered */ }
    setChat((c) => (c.messages.length === 1 ? start(next) : { ...c, suggestions: TEXT[next].suggestions }));
  };

  const send = async (text) => {
    const q = text.trim();
    if (!q || busy) return;
    setBusy(true); add({ from: 'user', lang, text: q });
    try {
      const r = await api.chat(q, chat.context, crop, lang);
      add({ from: 'bot', lang, text: r.answer }, { context: r.context, suggestions: r.suggestions });
    } catch (e) { add({ from: 'bot', lang, error: true, text: TEXT[lang].failed(e.message) }); }
    setBusy(false);
  };
  return { ...chat, lang, setLang, keypad, setKeypad, busy, send, clear: () => setChat(start(lang)) };
}
