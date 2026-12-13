/**
 * Makes your Google Sheet change by itself, so the website has live data without any hardware.
 * Setup: in the sheet open Extensions > Apps Script, paste this file, save, choose "start" and press Run (allow access once).
 * It adds one row every minute. Run "stop" to end it. Columns are found by the header names of the template.
 */
const LIMITS = {
  temperature: [10, 42, 1.2], humidity: [20, 98, 4], moisture: [15, 90, 4], ph: [4.5, 8.5, 0.15],
  n: [0, 130, 8], p: [5, 140, 8], k: [5, 200, 9], rainfall: [20, 290, 14], light: [10, 100, 8],
}; // [lowest, highest, biggest usual change per minute]
const KEEP_ROWS = 500;

function start() {
  stop();
  PropertiesService.getScriptProperties().setProperty('sheetId', String(SpreadsheetApp.getActiveSheet().getSheetId()));
  ScriptApp.newTrigger('addReading').timeBased().everyMinutes(1).create();
  addReading();
}

function stop() {
  ScriptApp.getProjectTriggers().forEach((t) => ScriptApp.deleteTrigger(t));
}

function addReading() {
  const id = PropertiesService.getScriptProperties().getProperty('sheetId');
  const sheet = SpreadsheetApp.getActive().getSheets().find((s) => String(s.getSheetId()) === id);
  const last = sheet.getLastRow(), width = sheet.getLastColumn();
  const headers = sheet.getRange(1, 1, 1, width).getValues()[0];
  const previous = last > 1 ? sheet.getRange(last, 1, 1, width).getValues()[0] : [];
  sheet.appendRow(nextRow(headers, previous));
  if (last > KEEP_ROWS) sheet.deleteRows(2, last - KEEP_ROWS);
}

function nextRow(headers, previous) {
  return headers.map((h, i) => {
    const limit = LIMITS[String(h).trim().toLowerCase()];
    if (!limit) return '';
    const [lo, hi, change] = limit, mid = (lo + hi) / 2;
    const now = previous[i] === '' || isNaN(Number(previous[i])) ? mid : Number(previous[i]);
    const next = now + (Math.random() * 2 - 1) * change + (mid - now) * 0.02;
    return Math.round(Math.min(hi, Math.max(lo, next)) * 100) / 100;
  });
}
