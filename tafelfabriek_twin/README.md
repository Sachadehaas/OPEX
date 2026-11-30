# De Tafelfabriek (F1–F8) · Digital Twin (Streamlit)

Rustige, overzichtelijke Streamlit-applicatie voor **Operational Excellence · Week 3**, met één centrale data-invoer (`0 · Onze Ronde`) die zowel Opdracht 2 als Opdracht 3 voedt.

## Pagina's in de app
- **0 · Onze Ronde (Data)** — Kies jullie fabriek & ronde uit `orderlijsten_per_fabriek.xlsx` (of gebruik de complete F1-R1 voorbeeldronde) en vul één keer de 9 kloktijden van jullie orderpapiertjes in.
- **1 · Opdracht 1: Flowchart** — Rustige hoofdroute-weergave met één focus-kiezer voor Wat-als `A–H`, Terugwegen `T1–T4` en Huisregels `H1–H9` + A3 PDF-export.
- **2 · Opdracht 2: Swimlane & Route** — 10-banen Swimlane (met rustige hoofdroute-schakelaar), Rollentabel, Orderroute 2B (`F1-R1-04`), Tweede order & Huisregel-scenario 2C + 4-pagina A3 PDF-export.
- **3 · Opdracht 3: Replay** — Korte conclusietitel, klokstand-schuifbalk (`25 → 0`), Bord, Gantt (2D), Order-route, Wachttijd per stap (2D), Extra inzichten, schone Eventlog (zonder 0-min ruis) + 3-pagina A3 PDF en CSV-export.

## Starten van de Streamlit-app
```bash
streamlit run "/Users/sachadehaas/Downloads/Week 3/tafelfabriek_twin/app.py"
```
