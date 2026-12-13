// Keys are listed by physical position, so the on-screen keypad and the computer keyboard always type the same thing.
// [key code, normal, with Shift]. Kannada follows the standard InScript layout; digits stay 1 2 3 for easy number entry.
const row = (codes, normal, shift) => codes.map((c, i) => [c, normal[i], shift[i]]);
const D = ['Backquote', ...'1234567890'.split('').map((n) => `Digit${n}`), 'Minus', 'Equal'];
const Q = [...'QWERTYUIOP'.split('').map((c) => `Key${c}`), 'BracketLeft', 'BracketRight'];
const A = [...'ASDFGHJKL'.split('').map((c) => `Key${c}`), 'Semicolon', 'Quote'];
const Z = [...'ZXCVBNM'.split('').map((c) => `Key${c}`), 'Comma', 'Period', 'Slash'];
const w = (s) => s.split(' ');

export const LAYOUTS = {
  en: [
    row(D, w('` 1 2 3 4 5 6 7 8 9 0 - ='), w('~ ! @ # $ % ^ & * ( ) _ +')),
    row(Q, w('q w e r t y u i o p [ ]'), w('Q W E R T Y U I O P { }')),
    row(A, w("a s d f g h j k l ; '"), w('A S D F G H J K L : "')),
    row(Z, w('z x c v b n m , . /'), w('Z X C V B N M < > ?')),
  ],
  kn: [
    row(D, ['\u0CCA', ...w('1 2 3 4 5 6 7 8 9 0 -'), '\u0CC3'], ['ಒ', '!', '?', '್ರ', 'ರ್', 'ಜ್ಞ', 'ತ್ರ', 'ಕ್ಷ', 'ಶ್ರ', '(', ')', '\u0C83', 'ಋ']),
    row(Q, ['\u0CCC', '\u0CC8', '\u0CBE', '\u0CC0', '\u0CC2', 'ಬ', 'ಹ', 'ಗ', 'ದ', 'ಜ', 'ಡ', '\u0CBC'], w('ಔ ಐ ಆ ಈ ಊ ಭ ಙ ಘ ಧ ಝ ಢ ಞ')),
    row(A, ['\u0CCB', '\u0CC7', '\u0CCD', '\u0CBF', '\u0CC1', 'ಪ', 'ರ', 'ಕ', 'ತ', 'ಚ', 'ಟ'], w('ಓ ಏ ಅ ಇ ಉ ಫ ಱ ಖ ಥ ಛ ಠ')),
    row(Z, ['\u0CC6', '\u0C82', 'ಮ', 'ನ', 'ವ', 'ಲ', 'ಸ', ',', '.', 'ಯ'], ['ಎ', '\u0C82', 'ಣ', 'ನ', 'ವ', 'ಳ', 'ಶ', 'ಷ', '.', '?']),
  ],
};
const KN_BY_CODE = new Map(LAYOUTS.kn.flat().map(([code, normal, shift]) => [code, [normal, shift]]));

/** Kannada character for a physical key press, or null to leave the key alone (shortcuts, Enter, phones, a Kannada system keyboard). */
export function kannadaFor(e) {
  if (e.ctrlKey || e.altKey || e.metaKey || e.nativeEvent.isComposing || /[\u0C80-\u0CFF]/.test(e.key)) return null;
  const k = KN_BY_CODE.get(e.code);
  return k ? k[e.shiftKey ? 1 : 0] : null;
}
/** Vowel signs need something to sit on when shown alone on a key. */
export const keyLabel = (c) => (/^[\u0C82\u0C83\u0CBC\u0CBE-\u0CCD]/.test(c) ? `\u25CC${c}` : c);
