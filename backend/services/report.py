import io
from datetime import datetime
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import KeepTogether, SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

def _table(rows, widths=None):
    t = Table(rows, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#075b3c")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                           ("GRID", (0, 0), (-1, -1), .25, colors.HexColor("#c9d6cc")), ("FONTSIZE", (0, 0), (-1, -1), 8),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f8f3")])]))
    return t

def _chart(history, key, color):
    d = Drawing(520, 95); lp = LinePlot(); lp.x, lp.y, lp.width, lp.height = 30, 12, 480, 75
    lp.data = [[(i, x[key]) for i, x in enumerate(history)]]
    lp.lines[0].strokeColor = colors.HexColor(color); lp.lines[0].strokeWidth = 1.5
    lp.xValueAxis.visibleLabels = 0; lp.yValueAxis.labels.fontSize = 7
    vals = [x[key] for x in history]; pad = max(1, (max(vals) - min(vals)) * .15)
    lp.yValueAxis.valueMin, lp.yValueAxis.valueMax = max(0, min(vals) - pad), max(vals) + pad
    d.add(lp); return d

def build_pdf(state, history):
    buf = io.BytesIO(); doc = SimpleDocTemplate(buf, pagesize=A4, title="Smart Agriculture Report", leftMargin=36, rightMargin=36)
    st = getSampleStyleSheet(); r = state["reading"]; f = state["fertilizer"]; i = state["irrigation"]; h = state["soil"]; c = state["crops"]
    e = [Paragraph("AI-Based Smart Agriculture System - Field Report", st["Title"]),
         Paragraph(f"Generated {datetime.now():%d %b %Y %H:%M} | Location: {state['weather']['location']} | Data source: {r['source']}", st["Normal"]), Spacer(1, 10),
         Paragraph("Latest readings", st["Heading2"]),
         _table([["Temp C", "Humidity %", "Moisture %", "pH", "N", "P", "K", "Rain mm (30 d)", "Light %"],
                 [r["temperature"], r["humidity"], r["moisture"], r["ph"], r["n"], r["p"], r["k"], r["rainfall"], r["light"]]]),
         Paragraph("Crop recommendation", st["Heading2"]),
         _table([["Crop", "Suitability index"], [c["best"]["crop"] + " (best)", f"{c['best']['score']}%"]] + [[a["crop"], f"{a['score']}%"] for a in c["alternatives"]]),
         Paragraph(f"Fertilizer plan for {f['crop']} (N:P:K = {f['ratio']} kg/ha)", st["Heading2"]),
         _table([["Nutrient", "Current", "Status", "Suggested kg/ha"]] + [[n["nutrient"], n["current"], n["status"], n["dose_kg_ha"]] for n in f["nutrients"]]),
         Paragraph("As products: " + "; ".join(f"{p['name']} {p['kg_ha']} kg/ha" for p in f["products"]), st["Normal"]),
         Paragraph("Irrigation", st["Heading2"]), Paragraph(f"{i['status']}: {i['advice']} Suggested: {i['suggested_mm']} mm.", st["Normal"]),
         Paragraph(f"Soil health: {h['overall']}/100 ({h['grade']})", st["Heading2"]),
         _table([["Parameter", "Value", "Status", "Range"]] + [[x["label"], f"{x['value']}{x['unit']}", x["status"], f"{x['range'][0]}-{x['range'][1]}"] for x in h["items"]]),
         Paragraph("Alerts", st["Heading2"])] + [Paragraph(f"[{a['level'].upper()}] {a['title']} - {a['message']}", st["Normal"]) for a in state["alerts"]]
    if len(history) > 1:
        span = f"{history[0]['ts'][5:16].replace('T', ' ')} to {history[-1]['ts'][5:16].replace('T', ' ')}"
        for key, name, col in [("moisture", "Soil moisture (%)", "#15945b"), ("temperature", "Temperature (°C)", "#c27a12")]:
            e.append(KeepTogether([Paragraph(f"{name}, {span}", st["Heading3"]), _chart(history, key, col)]))
    e += [Paragraph("Recent history (latest 15)", st["Heading2"]),
          _table([["Time", "Temp", "Hum", "Moist", "pH", "N", "P", "K", "Best crop"]] + [[x["ts"][5:16].replace("T", " "), x["temperature"], x["humidity"], x["moisture"], x["ph"], x["n"], x["p"], x["k"], x["crop"]] for x in history[-15:]]),
          Spacer(1, 12), Paragraph("Disclaimer: educational decision-support tool; see the data source above. Suitability percentages are relative indices, not proven prediction accuracy. "
                                   "Confirm decisions with laboratory soil tests, local climate and qualified agricultural experts.", st["Italic"])]
    doc.build(e); buf.seek(0); return buf
