# De Tafelfabriek (F1) · Digital Twin (Streamlit)

Interactieve Streamlit-applicatie voor **Operational Excellence · Week 3**, gebaseerd op `brightspace_tafelfabriek_naslag.pdf` en `opdracht1_beschrijving.pdf`.

## Inhoud van deze map
- `app.py` — Streamlit-applicatie met interactieve flowchart (pan/zoom, tooltips, highlights voor Wat-als A–H, Terugwegen T1–T4 en Huisregels H1–H9) en directe A3 PDF/SVG-download, voorbereid op uitbreiding naar Opdracht 2, Opdracht 3 en Week 5.
- `flowchart_data.py` — Canoniek procesmodel van Fabriek F1 (59 nodes, 71 edges, alle 16 beslisruiten met beslisser, H1–H9, R1–R11, T1–T4, A–H en `validate_layout()`).
- `flowchart_svg.py` — Vector SVG-renderer + interactieve pan/zoom & tooltip HTML-viewer.
- `flowchart_pdf.py` — ReportLab A3 liggende vector-PDF generator (Pagina 1: volledige flowchart, Pagina 2: leeswijzer voor docent & LEGO-simulatie).
- `exports/opdracht1_flowchart_tafelfabriek.pdf` — Kant-en-klare A3 PDF om in te leveren op Brightspace.

## Starten van de Streamlit-app
```bash
streamlit run "/Users/sachadehaas/Downloads/Week 3/tafelfabriek_twin/app.py"
```
