# De Tafelfabriek (F1–F8) · Tekentafel & Digital Twin (Streamlit)

Overzichtelijke Streamlit-applicatie in Nederlandse werkplaats- & tekentafel-stijl voor **Operational Excellence · Week 3**, met top-masthead navigatie (zonder zijbalk) en één centrale data-invoer (`Ronde-data`) die Opdracht 2 en Opdracht 3 voedt.

## Views in de app
- **01 Flowchart** — Volledige flowchart met rustige hoofdroute-stand, directe `Wat-als A–H` pills, `Filters & lagen` popover en A3 PDF/SVG export.
- **02 Swimlane & Route** — 10-banen Swimlane (`2A`), te late order met CEO-zin (`2B`), tweede order + huisregel-wijziging (`2C`) en 4-pagina A3 PDF export.
- **03 Replay** — Fabrieksklok (`25 → 0`), Bord & Gantt 2D naast elkaar, en verdiepingskeuze voor Orderroute/Wachttijden, Extra inzichten en Eventlog + 3-pagina A3 PDF en CSV export.
- **Ronde-data** — Centrale ordertijden-invoer (F1-R1 voorbeeldronde of elke fabriek `F1`–`F8` uit `orderlijsten_per_fabriek.xlsx`).

## Starten van de Streamlit-app
```bash
streamlit run "/Users/sachadehaas/Downloads/Week 3/tafelfabriek_twin/app.py"
```
