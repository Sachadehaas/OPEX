# De Tafelfabriek (F1–F8) · Digital Twin (Streamlit)

Interactieve Streamlit-applicatie voor **Operational Excellence · Week 3**, gebaseerd op `brightspace_tafelfabriek_naslag.pdf`, `opdracht1_beschrijving.pdf`, `opdracht2_beschrijving.pdf`, `opdracht3_beschrijving.pdf`, `a3_werkbladen_week2.pdf` en `orderlijsten_per_fabriek.xlsx`.

## Inhoud van deze map
- `app.py` — Streamlit-app met **Opdracht 1** (Flowchart + A3 PDF), **Opdracht 2** (Swimlane, Rollentabel, Orderroute 2B & Scenario's 2C + 4-pagina A3 PDF) en **Opdracht 3** (Interactieve Replay / Digitale Schaduw, Eventlog, Gantt 2D, Extra analyses + CSV & 3-pagina A3 PDF).
- `flowchart_data.py`, `flowchart_svg.py`, `flowchart_pdf.py` — Opdracht 1 procesmodel, interactieve SVG en A3 PDF.
- `opdracht2_data.py`, `opdracht2_views.py`, `opdracht2_pdf.py` — Opdracht 2 swimlane-model, tijdlijnen en A3 PDF.
- `opdracht3_data.py`, `opdracht3_views.py`, `opdracht3_pdf.py` — Opdracht 3 eventlog-engine, replay-grafieken en A3 PDF/CSV.
- `orderlijst_loader.py` — Pure-Python xlsx-lader voor `orderlijsten_per_fabriek.xlsx` (`F1` t/m `F8`).
- `exports/opdracht1_flowchart_tafelfabriek.pdf` — A3 PDF voor Opdracht 1.
- `exports/opdracht2_swimlane_en_route.pdf` — 4-pagina A3 PDF voor Opdracht 2.
- `exports/opdracht3_replay_en_eventlog.pdf` — 3-pagina A3 PDF voor Opdracht 3.
- `exports/opdracht3_eventlog_F1_R1.csv` — Eventlog CSV (klaar voor Excel / Power BI in week 5).

## Starten van de Streamlit-app
```bash
streamlit run "/Users/sachadehaas/Downloads/Week 3/tafelfabriek_twin/app.py"
```
