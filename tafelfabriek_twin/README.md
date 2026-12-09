# De Tafelfabriek · Tekentafel, Directiedashboard & Digital Twin (Groep 19)

Gezamenlijke Streamlit-applicatie voor **Operational Excellence (Week 3, Week 4 & Week 5)** van **Groep 19** (`Hal-opzet 3: 88 × 33 m = 2.904 m²`), gebouwd in één consistente tekentafel- en consultant-huisstijl zonder zijbalk, met horizontale top-navigatie en directe A3-PDF-, SVG-, CSV- en JSON-exports.

---

## 1. Starten van de applicatie

Installeer de vereiste packages uit `requirements.txt` (`streamlit`, `pandas`, `plotly`, `reportlab`) en start de app vanuit `tafelfabriek_twin/`:

```bash
pip install -r tafelfabriek_twin/requirements.txt
streamlit run tafelfabriek_twin/app.py
```

---

## 2. Overzicht van wat er gebouwd is (Week 3 t/m Week 5)

### Week 3 · Spelronde & Procesmodel (`opdracht1/`, `opdracht2/`, `opdracht3/`)
- **`01 Flowchart`** — Volledige proces-flowchart met huisregels (`H1`–`H9`), `Wat-als A–H` situaties, 4 terugwegen en A3 PDF/SVG-export.
- **`02 Swimlane & Route`** — 10-banen swimlane + rollentabel (`2A`), analyse van een te late order + CEO-zin (`2B`), en ordervergelijking + huisregel-voorspelling (`2C`) incl. 4-pagina A3 PDF-export.
- **`03 Replay` & `Ronde-data`** — Centrale invoer van de 9 kloktijden (`25 → 0`) en digitale schaduw met replay-klok, live stationsbord, 2D-Gantt, CFD, wachttijdranking en eventlog-export.

### Week 4 · Directiedashboard Groep 19 (`week4/`)
- **`04 Directiedashboard (W4)`** — Reproduceerbare CSV-opschoonpijplijn (`week4/loader.py`) over 22 maanden verkoop-, inkoop-, voorraad- en productiedata t/m oktober 2026, aangescherpt op de docentfeedback in een **no-scroll één-scherm-indeling**:
  - **1 · Overzicht:** Vergelijking 2026 tegenover 2025 met helder kleurcontrast (grijs vs. leiblauw/dieproze), eerlijke brutomarge-as `0–40%` in gehele procenten (0 decimalen), expliciet jaartal `2025` i.p.v. `VJ`, en zonder afleidende `Voorraadwaarde`-tegel.
  - **2 · Inkoop:** 3 grafieken naast elkaar op één scherm met 100% focus op het **Teak-margelek** (+42% prijsschok De Waal, margeval van 23% naar 13%) en een gestapeld Teak-TCO staafdiagram (*variabele plankkost + vast/afschrijving*, zelf Teak zagen bespaart € 58k/jr).
  - **3 · Voorraad:** Ingericht vanuit **het dubbele doel van voorraad** (*leverbeschikbaarheid op de 5 A-kernartikelen vs. gezond werkkapitaal*), inclusief `Totale Voorraadwaarde`, streefband `1,0–1,5 mnd`, scherpe PAAC-conclusie (`BT-TE` 3× stockout vs. `ST-TE` 3,6 mnd overschot) en Teak-plankenbuffer voor de 4 maanden zagerij-opstart.
  - **4 · Capaciteit:** Toont **over de tijd** (maandreeks nov '25 – okt '26) hoe afwezigheidspieken op knelpunt `L3 Afwerking` (0u invallers) de bezetting `>100%` duwen en direct de gereed-productvoorraad halveren met stockouts, naast de `>2.100u` inhuur-mismatch op `L1/L2`.
  - Inclusief bijgewerkte 5-pagina A3 PDF-export (`week4/pdf.py`), opschoonlog en KPI-definitiekaarten.

### Week 5 · Data-gedreven Digital Twin (`week5/`)
- **`05 Digital Twin (W5)`** — Volledig gekoppeld aan zowel de 6 nieuwe MES-bestanden van **Groep 19** (`eventlog.csv`, `klantorders.csv`, `ketelladingen.csv`, `vloer_einde_dag.csv`, `vrachtwagens.csv`, `transport_parameters.csv`) als de Week 4-stamdata en logboeken:
  1. **Automatische MES-opschoning & kalenderrooster (`week5/loader.py`):**
     - Verwijdert 6 exacte duplicaten uit `eventlog.csv` (`1.052 → 1.046` unieke events).
     - Normaliseert 6 afwijkende zaagmachine-namen (`'CNC frees'`, `'cnc-frees'`, `'formaatzaag'`).
     - Markeert 2 nog lopende partijen op vrijdag 30-10-2026 (`P00097` op `Afwerking`, `P00106` op `CNC-frees`) als onderhanden werk zodat stukstijden niet vertekend raken.
     - Splitst netto werkuren binnen diensttijd (`07:00–15:30` / `08:00–16:30` excl. `30 min` pauze) van onbemande 24/7 klokuren (`Lijm uitharden 12u`, `Droogkamer 48u`, `Droogvak lak 6u`) en de 4-uurs ketelcyclus.
     - Berekent exacte kalender-roosteruren per medewerker incl. feestdagen, vaste vrije dagen (`ma`, `vr-middag`) en indiensttreding (`MW09` per `2025-12-01` → exact `652,0` roosteruren op `L3` in okt 2026).
  2. **Onderdeel 1 · `1 · Flowchart (op data)` (`week5/views.py`):**
     - Interactieve SVG-flowchart met twee stromen (*Productiepartijen P-nrs → Voorraad → Klantorders KO-nrs*), zagerij uitgesplitst naar `Afkortzaag`, `Formaatzaag` en `CNC-frees` per productgroep, bronbestand bij élk getal, en alle 6 beslisruiten (`◇`: *wat, door wie, op basis waarvan*).
  3. **Onderdeel 2 · `2 · In cijfers` (`week5/twin_model.py`):**
     - Maandelijkse capaciteit (`ingeroosterd − ziek − vakantie + inval`), bezetting, niet-lineaire Kingman- & ketel-batchwachttijden en doorlooptijd (bemande uren `/8u` + onbemande uren `/24u`) voor alle stations incl. de 3 losse zaagmachines + 12-maanden jaarkaart.
  4. **Onderdeel 3 · `3 · In de ruimte (Opzet 3)` (`week5/layout.py`):**
     - Interactieve, verschuifbare plattegrond op de exacte geometrie van `werkblad_opzet3.pdf` (`88 × 33 m`, laaddock links `y = 4..28`, vast kantoor `10 × 10 m` op `x = 40..50, y = 23..33`, alle 8 machines op ware grootte + verplicht `6 m` vrij laadspoor vóór de ketel).
     - Live berekening van Little's Law & piekdag-vulling per vak, partijmeters (`UIT → IN`), rollerbaan-detectie (`≤ 3 m`), heftruckuren en botsingscontrole.
  5. **Onderdeel 4 · `4 · Klopt het?` (`week5/twin_model.py`):**
     - Validatie van de Twin naast de MES-eventlog (`2026-09`, `2026-10` en `Sep–Okt totaal`) op bezetting, wachten, spreidingsfactor `c`, pallets/m² in de rij en doorlooptijd, inclusief verklaring van de 3 grootste afwijkingen.
  6. **Onderdeel 5 · `5 · Eén knop & Ideaalpunt` (`week5/twin_model.py`, `week5/page.py`):**
     - Één centrale Groeiknop bovenaan het scherm waarmee de hele twin live meerekent, inclusief kantelpunt-detectie (vloervak vol vs. station `100%`), economisch ideaalpunt-model en bewerkbare AI-verantwoording.
  7. **Twee vector-PDF exports (`week5/pdf.py`):**
     - **`Inlever-PDF (5 pag. A3)`** voor Brightspace (`opdracht5_digital_twin_groep19.pdf`).
     - **`LEGO 2x A3 (100% · 1m=8mm)`** (`opdracht5_plattegrond_opzet3_ware_grootte_2xA3.pdf`) — twee naadloos aansluitende A3-vellen (`0–44 m` en `44–88 m`) op exacte `100%` ware grootte voor de LEGO-feedbackles.

---

## 3. Geleverde Input & Ontwerpkeuzes (Groep 19)

De volgende specifieke input en keuzes zijn als uitgangspunt verwerkt in de Week 5-implementatie:

1. **Groep & Hal-opzet:** Bevestigd dat het project draait op de datasets van **Groep 19** (`Tafelfabriek_groep19` uit Week 4 + `Tafelfabriek_MES_groep19` uit Week 5) en **Werkblad Opzet 3** (`88 × 33 m`).
2. **Verschuifbare plattegrond met bewust verbeterbare Startopstelling v1:**
   - Er was nog geen handgetekende plattegrond; daarom is de plattegrond volledig interactief en verschuifbaar gebouwd in Streamlit (met `1 m` pijlknoppen, `90°` rotatie, `X/Y/Breedte/Hoogte`-invoer, een bulk-tabel en JSON-opslag).
   - **Startopstelling v1** is opzettelijk *geldig maar niet optimaal* ingericht (`262 m` per partij, `0` rollerbanen benut doordat machines `> 3 m` uit elkaar staan, en krappe groeimarge op `Rij afwerking 24 m²` en `Verzendzone 35 m²`), zodat de groep zelf met schuiven de fabriek aantoonbaar kan verbeteren.
3. **Groeiknop, Kantelpunten & Model voor Ideaal Punt:**
   - Standaard ingesteld op een vaste stap van **`+10,0%`**, maar zowel met de slider als het getalveld vrij aan te passen (bijv. naar **`+20,0%`**).
   - Voorzien van directe snelknoppen voor zowel het **exacte kantelpunt** (waar het eerste vloervak overstroomt én waar `Afwerking L3` bij **`+9,9%`** in oktober `100%` bezetting raakt) als een **wiskundig optimalisatiemodel** dat het economisch ideale punt uitzoekt (minimum van capaciteits-/stilstandskosten + wacht-/overloopkosten per tafel).
4. **Fasering aanpassingen eerdere dashboards:** Eerst is Opdracht 5 zelfstandig en compleet opgeleverd zonder bestaande Week 3/4-functionaliteit te breken; openstaande verfijningspunten voor de vorige dashboards worden hierna doorgevoerd.

---

## 4. Wat moet er hierna gebeuren? (Vervolgstappen)

### A. Voor Vrijdag in de les (13:30–15:00 · LEGO-feedbacksessie Groep 10–20)
1. **Zelf de plattegrond optimaliseren in `05 Digital Twin (W5) -> 3 · In de ruimte (Opzet 3)`:**
   - Schuif gekoppelde machines binnen `≤ 3 m` van elkaar (bijv. `Afkortzaag → Formaatzaag` en `Schuurstraat → Lakstraat`) om **rollerbanen** te activeren en heftruckritten te schrappen.
   - Verkort de zig-zag route (`262 m` in v1) tot een vloeiende U-lus van en naar het laaddock, en verruim krappe wachtrijvakken (`Rij afwerking`, `Droogvak lak`, `Verzendzone`).
   - Klik in het rechterpaneel op **`Sla op in week5/layouts/`** (standaard onder `groep19_opstelling.json`). De app slaat jullie verschoven plattegrond dan rechtstreeks op in de projectmap `tafelfabriek_twin/week5/layouts/`, laadt hem bij volgende keren automatisch in én neemt hem mee via Git.
2. **2× A3 Plattegrond op 100% ware grootte printen:**
   - Download onder `Exporteren` het bestand **`LEGO 2x A3 (100% · 1m=8mm)`**.
   - Print beide pagina's op **A3 liggend** met printerinstelling **`100% / Werkelijke grootte`** *(niet 'Passend maken / Fit to page')* en leg de rechterrand van Vel 1 (`44 m`) precies tegen de linkerrand van Vel 2 (`44 m`). Controleer met een liniaal dat `10 hokjes = 80 mm`.
3. **De 3 docentvragen voorbereiden (zie spiekbriefje onderaan Tab `5 · Eén knop & Ideaalpunt`):**
   - *Klopt hij?* — Toon Tab `4 · Klopt het?` (Twin vs. MES-eventlog + verklaring ketel-batches en september-ziekte op `L3`).
   - *Waar zit het vast?* — Wijs op jullie A3-plattegrond `Afwerking (L3)` (`91,0%` in okt) en `Rij afwerking` / `Verzendzone` aan.
   - *Draai de groeiknop* — Schuif live de knop bovenaan naar het vloer-kantelpunt, `+9,9%` (`100%` op `L3`) en `+20%`.

### B. Voor Vrijdagavond 11 december, 23:59 (Brightspace-inlevering)
4. **Feedback uit de les verwerken & AI-verantwoording nalopen:**
   - Verwerk eventuele opmerkingen van de docent op jullie plattegrond of aannames.
   - Controleer met de groep de tekst onder **Verplichte AI- & Dataverantwoording** op Tab `5` en vul zo nodig aan met jullie eigen groepscontrole op de CSV-cijfers.
5. **Definitieve bestanden uploaden op Brightspace:**
   - Download onder `Exporteren` de **`Inlever-PDF (5 pag. A3)`** (`opdracht5_digital_twin_groep19.pdf`, met jullie actuele plattegrond en groeiknop) en lever deze samen met het Python/Streamlit-projectbestand in.

### C. Directe vervolgstappen in onze samenwerking
6. **Aanpassingen op eerdere dashboards (Week 3 / Week 4):** Geef jouw lijst met aanpassingspunten voor de vorige pagina's door, dan voeren we die direct door.
7. **Voorbereiding Week 6 (Versie 1 CEO-advies · 30% van het eindcijfer):** Volgende week breiden we deze Twin uit met verbeterknoppen (*extra capaciteit / cross-training van L1/L2 naar L3, vooruitwerken op voorraad in rustige maanden, ketelvulling en vakgrootte*) inclusief euro-onderbouwing (kosten vs. opbrengst) voor de CEO.
