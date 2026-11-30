# De Tafelfabriek (F1–F8) · Digital Twin (Streamlit)

Interactieve Streamlit-applicatie voor **Operational Excellence · Week 3**, gebaseerd op `brightspace_tafelfabriek_naslag.pdf`, `opdracht1_beschrijving.pdf`, `opdracht2_beschrijving.pdf`, `a3_werkbladen_week2.pdf` en `orderlijsten_per_fabriek.xlsx`.

## Inhoud van deze map
- `app.py` — Streamlit-app met **Opdracht 1** (interactieve flowchart + A3 PDF) en **Opdracht 2** (2A Swimlane & Rollentabel, 2B Route van één te late order, 2C Tweede order & Huisregel-scenario + 4-pagina A3 PDF), voorbereid op Opdracht 3 en Week 5.
- `flowchart_data.py`, `flowchart_svg.py`, `flowchart_pdf.py` — Procesmodel, SVG-viewer en 2-pagina A3 PDF-export voor Opdracht 1.
- `opdracht2_data.py`, `opdracht2_views.py`, `opdracht2_pdf.py` — 10-banen Swimlane-model, Rollentabel, Order-tijdlijnen (Plotly 25→0), Voor/Na Mini-Swimlane en 4-pagina A3 PDF-export voor Opdracht 2.
- `orderlijst_loader.py` — Pure-Python xlsx-lader voor `orderlijsten_per_fabriek.xlsx` (F1 t/m F8).
- `exports/opdracht1_flowchart_tafelfabriek.pdf` — Kant-en-klare A3 PDF voor Opdracht 1.
- `exports/opdracht2_swimlane_en_route.pdf` — Kant-en-klare 4-pagina A3 PDF voor Opdracht 2.

## Starten van de Streamlit-app
```bash
streamlit run "/Users/sachadehaas/Downloads/Week 3/tafelfabriek_twin/app.py"
```
