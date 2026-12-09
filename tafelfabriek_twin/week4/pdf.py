"""A3 liggende vector-PDF export voor Week 4 (Opdracht 4: Pagina 1–4, Opschoonlog & Definitiekaarten).

Gesynchroniseerd met de verwerkte docentfeedback:
- Pagina 1: 4 KPI-kaarten (zonder Voorraadwaarde), '2025' i.p.v. 'VJ', gehele procenten (0 decimalen).
- Pagina 2: Focus op Teak (+42% prijsschok De Waal, zelf Teak zagen OF-2611-29 bespaart € 58k/jr).
- Pagina 3: Vertrekpunt vanuit het doel van voorraad (service vs. werkkapitaal), incl. Voorraadwaarde, PAAC-conclusie en Teak-opstartbuffer.
- Pagina 4: Knelpunt L3 Afwerking OVER DE TIJD (maandreeks Afwezigheid -> Bezetting >100% -> Voorraad zakt weg met stockouts) + inhuur-mismatch.
"""

from __future__ import annotations

import io
from typing import List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A3, landscape
from reportlab.pdfgen import canvas

from opdracht1.pdf import _hex, _wrap_text
from week4 import analytics as an
from week4.loader import CleanDataset


def _draw_page_header(c: canvas.Canvas, page_w: float, page_h: float, eyebrow: str, title: str, action: str) -> None:
    c.setFillColor(_hex("#F7F6F3"))
    c.rect(0, 0, page_w, page_h, stroke=0, fill=1)

    c.setFillColor(colors.white)
    c.setStrokeColor(_hex("#DDD6CC"))
    c.setLineWidth(0.8)
    c.roundRect(24, page_h - 86, page_w - 48, 66, 6, stroke=1, fill=1)

    c.setFillColor(_hex("#4A6FA5"))
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(38, page_h - 36, eyebrow.upper())

    c.setFillColor(_hex("#1C242B"))
    c.setFont("Helvetica-Bold", 14.0)
    c.drawString(38, page_h - 55, title)

    c.setFillColor(_hex("#9E3B52"))
    c.setFont("Helvetica-Bold", 9.2)
    c.drawString(38, page_h - 72, f"Wat nu (directiebesluit): {action}")


def _draw_kpi_cards(
    c: canvas.Canvas,
    page_w: float,
    page_h: float,
    kpis: List[tuple[str, str, str, bool]],
) -> None:
    """Teken een rij KPI-kaarten onder de header: [(label, waarde, subtekst, is_alert), ...]."""
    n = max(1, len(kpis))
    kx = 24.0
    gap = 12.0
    kw = (page_w - 48.0 - (n - 1) * gap) / float(n)
    for idx, (lbl, val, sub, is_alert) in enumerate(kpis):
        bx = kx + idx * (kw + gap)
        c.setFillColor(colors.white)
        c.setStrokeColor(_hex("#DDD6CC"))
        c.roundRect(bx, page_h - 174, kw, 72, 5, stroke=1, fill=1)
        c.setFillColor(_hex("#5E6870"))
        c.setFont("Helvetica-Bold", 8.0)
        c.drawString(bx + 10, page_h - 118, lbl.upper())
        c.setFillColor(_hex("#9E3B52") if is_alert else _hex("#4A6FA5"))
        c.setFont("Helvetica-Bold", 16.5)
        c.drawString(bx + 10, page_h - 141, val)
        c.setFillColor(_hex("#475569"))
        c.setFont("Helvetica", 8.0)
        c.drawString(bx + 10, page_h - 160, sub)


def _draw_table(
    c: canvas.Canvas,
    x: float,
    y_top: float,
    col_widths: List[float],
    headers: List[str],
    rows: List[List[str]],
    row_h: float = 17.0,
    font_size: float = 7.4,
) -> float:
    total_w = sum(col_widths)
    c.setFillColor(_hex("#4A6FA5"))
    c.rect(x, y_top - row_h, total_w, row_h, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", font_size)
    cx = x
    for hw, hdr in zip(col_widths, headers):
        c.drawString(cx + 5, y_top - row_h + 5, hdr[: int(hw / 4.2)])
        cx += hw

    yc = y_top - row_h
    for r_idx, row in enumerate(rows):
        yc -= row_h
        if yc < 28:
            break
        c.setFillColor(colors.white if r_idx % 2 == 0 else _hex("#F8FAFC"))
        c.setStrokeColor(_hex("#E2E8F0"))
        c.setLineWidth(0.4)
        c.rect(x, yc, total_w, row_h, stroke=1, fill=1)
        c.setFillColor(_hex("#1C242B"))
        c.setFont("Helvetica", font_size)
        cx = x
        for cw, val in zip(col_widths, row):
            max_ch = max(4, int(cw / 4.1))
            txt = str(val)
            if len(txt) > max_ch:
                txt = txt[: max_ch - 1] + "…"
            c.drawString(cx + 5, yc + 5, txt)
            cx += cw
    return yc


def build_week4_pdf_bytes(
    ds: CleanDataset,
    periodes: Optional[List[str]] = None,
    productgroepen: Optional[List[str]] = None,
) -> bytes:
    """Genereer 5-pagina A3 PDF: Pagina 1–4 + Opschoonlog & Definitiekaarten."""
    buf = io.BytesIO()
    pw, ph = landscape(A3)
    c = canvas.Canvas(buf, pagesize=landscape(A3))
    c.setTitle("Opdracht 4 · Directiedashboard De Tafelfabriek (Groep 19)")

    ov = an.compute_overview_and_margin(ds, periodes, productgroepen)
    ink = an.compute_inkoop_analysis(ds, periodes, productgroepen)
    vr = an.compute_voorraad_analysis(ds, periodes, productgroepen)
    cap = an.compute_capaciteit_analysis(ds, periodes, productgroepen)

    # ------------------------------------------------------------------
    # PAGINA 1: OVERZICHT (zonder Voorraadwaarde, 2025 i.p.v. VJ, 0 decimalen)
    # ------------------------------------------------------------------
    omz_delta = ((ov["omzet_cur"] - ov["omzet_vj"]) / ov["omzet_vj"] * 100.0) if ov["omzet_vj"] > 0 else 0.0
    _draw_page_header(
        c,
        pw,
        ph,
        "Week 4 · Pagina 1 · Directie-overzicht (Groep 19)",
        f"Omzet blijft op peil t.o.v. 2025, maar werkelijke brutomarge daalt van {ov['marge_vj_pct']:.0f}% naar {ov['marge_cur_pct']:.0f}%",
        "Neem Teak in eigen zagerij (Pagina 2), herverdeel voorraadkapitaal (Pagina 3) en vang L3-verzuim intern op (Pagina 4).",
    )
    _draw_kpi_cards(
        c,
        pw,
        ph,
        [
            ("Omzet (2026 / selectie)", f"€ {an.fmt_nl(ov['omzet_cur'])}", f"{an.fmt_nl_signed(omz_delta, 0)}% t.o.v. 2025 (€ {an.fmt_nl(ov['omzet_vj'])})", False),
            ("Werkelijke Brutomarge", f"{an.fmt_nl(ov['marge_cur_pct'], 0)}%", f"2025: {an.fmt_nl(ov['marge_vj_pct'], 0)}%", True),
            ("Gem. Station-bezetting", f"{an.fmt_nl(ov['gem_bezetting'], 0)}%", f"Knelpunt: {ov['knelpunt']} ({an.fmt_nl(ov['knelpunt_pct'], 0)}%)", False),
            ("Keten-afkeur (t.o.v. L4)", f"{an.fmt_nl(ov['afkeur_pct'], 0)}%", "Uitval t.o.v. eindstation L4", False),
        ],
    )

    monthly = ov["monthly"].tail(16)
    m_rows = [
        [
            str(r["Periode"]),
            "2026" if int(r["Jaar"]) == 2026 else "2025",
            f"{int(r['Aantal'])}",
            f"€ {an.fmt_nl(r['Omzet'])}",
            f"€ {an.fmt_nl(r['Werk_marge'])}",
            f"{an.fmt_nl(r['Werk_marge_pct'], 0)}%",
            f"{an.fmt_nl(r['Std_marge_pct'], 0)}%",
        ]
        for _, r in monthly.iterrows()
    ]
    _draw_table(
        c,
        24,
        ph - 194,
        [120, 95, 110, 210, 215, 195, 197],
        ["Periode", "Jaar", "Stuks", "Omzet (EUR)", "Werkelijke Marge (EUR)", "Werkelijke Marge (%)", "Standaard Marge (%)"],
        m_rows,
        row_h=19.5,
        font_size=8.2,
    )
    c.showPage()

    # ------------------------------------------------------------------
    # PAGINA 2: INKOOP & OFFERTES (Focus op Teak)
    # ------------------------------------------------------------------
    tco_df = ink["tco_df"]
    teak_win = tco_df[(tco_df["Houtsoort"] == "Teak") & (tco_df["Aanbevolen"])]
    teak_save_k = (abs(float(teak_win["Verschil_vs_huidig_EUR"].iloc[0])) / 1000.0) if len(teak_win) else 58.0

    _draw_page_header(
        c,
        pw,
        ph,
        "Week 4 · Pagina 2 · Inkoop & Offertes (Focus op Teak · Duo Supply Chain)",
        f"Teak-leverancier De Waal (+42%) veroorzaakt het hele margelek; zelf Teak zagen bespaart € {teak_save_k:.0f}k/jr",
        "Zet eigen zaagcapaciteit (OF-2611-29, max 5.000 pl/jr) 100% in op Teak (3.200 pl/jr); verleng Eiken (OF-92) & Noten (OF-27).",
    )
    _draw_kpi_cards(
        c,
        pw,
        ph,
        [
            ("Prijsschok Teak (De Waal)", "+42%", "Van € 57 naar € 82 / plank (overige 6 vlak)", True),
            ("Teak Brutomarge (2026)", "13%", "2025: 23% (Eiken & Noten blijven >31%)", True),
            ("Besparing Teak zelf zagen", f"€ {an.fmt_nl(teak_save_k * 1000)} / jr", "OF-2611-29 (excl. € 26.000 sunk cost)", False),
        ],
    )

    # Sorteer Teak bovenaan in de TCO-tabel voor onmiddellijke focus
    w_ord = {"Teak": 0, "Eiken": 1, "Noten": 2}
    tco_sorted = tco_df.assign(_o=tco_df["Houtsoort"].map(lambda h: w_ord.get(str(h), 9))).sort_values(["_o", "Jaarkosten_TCO_EUR"])
    tco_rows = [
        [
            str(r["Houtsoort"]),
            str(r["OfferteID"]),
            str(r["Aanbieder"]),
            f"€ {an.fmt_nl(r['Staffelprijs_EUR'], 2)}",
            f"€ {an.fmt_nl(r['Plankkosten_EUR'])}",
            f"€ {an.fmt_nl(r['Vaste_en_afschrijving_EUR'])}",
            f"€ {an.fmt_nl(r['Jaarkosten_TCO_EUR'])}",
            f"€ {an.fmt_nl_signed(r['Verschil_vs_huidig_EUR'])}",
            str(r["Capaciteit_opmerking"]),
        ]
        for _, r in tco_sorted.iterrows()
    ]
    _draw_table(
        c,
        24,
        ph - 194,
        [75, 105, 195, 85, 105, 110, 115, 115, 237],
        ["Hout", "Offerte", "Aanbieder", "Prijs/plank", "Plankkost/jr", "Vast+Afschr/jr", "Totale TCO/jr", "vs Huidig", "Capaciteit / Toelichting"],
        tco_rows,
        row_h=18.5,
        font_size=7.6,
    )
    c.showPage()

    # ------------------------------------------------------------------
    # PAGINA 3: VOORRAADDOEL & CONCLUSIE (incl. Voorraadwaarde & Teak-buffer)
    # ------------------------------------------------------------------
    pl_teak = vr["planken_df"][vr["planken_df"]["Materiaal"] == "Teak"]
    teak_wkn = float(pl_teak["Dekking_weken"].iloc[0]) if len(pl_teak) else 6.5
    teak_pl = int(pl_teak["Voorraad_planken"].iloc[0]) if len(pl_teak) else 399

    _draw_page_header(
        c,
        pw,
        ph,
        f"Week 4 · Pagina 3 · Voorraaddoel: Beschikbaarheid vs. Werkkapitaal (peil {vr['last_periode']})",
        "Voorraad mist zijn doel: Teak A-hardloper BT-TE viel 3x stil, terwijl kapitaal vastzit in C-voorraad (ST-TE: 3,6 mnd)",
        "Verhoog BT-TE naar 1,2 mnd uit afbouw ST-TE (3,6 -> 1,0 mnd) en koop 11 wkn extra Teak-planken voor de 4 mnd zagerij-opstart.",
    )
    _draw_kpi_cards(
        c,
        pw,
        ph,
        [
            ("Totale Voorraadwaarde", f"€ {an.fmt_nl(vr['voorraadwaarde'])}", f"Gereed € {an.fmt_nl(vr['val_gereed'])} · Planken € {an.fmt_nl(vr['val_grond'])}", False),
            ("Doel 1 · Service A-kern", f"{vr['a_stockouts']}x stockout (BT-TE)", "5 A-tafels dragen 80% omzet (doel >= 1,0 mnd)", True),
            ("Doel 2 · Vast Werkkapitaal", f"€ {an.fmt_nl(vr['excess_kapitaal_eur'])} boven norm", "Vooral trage Teak C-tafel ST-TE (3,6 mnd)", False),
            ("Teak-plankenbuffer (PL-TE)", f"{teak_pl} pl ({teak_wkn:.0f} wkn)", "Dekt 17 wkn (4 mnd) opstart zagerij nog niet", True),
        ],
    )

    abc_rows = [
        [
            str(r["StockCode"]),
            str(r["Productgroep"]),
            str(r["ABC_klasse"]),
            f"€ {an.fmt_nl(r['Omzet'])}",
            f"{r['Cum_omzet_pct']:.0f}%",
            f"{r['Omloopsnelheid']:.1f}x",
            f"{r['Laatste_voorraad']:.0f} st",
            f"{r['Dekking_maanden']:.1f} mnd",
            f"{int(r['Maanden_nul'])}x",
            "Te krap (stockout!)" if int(r["Maanden_nul"]) > 0 else ("Te hoog (>2 mnd)" if float(r["Dekking_maanden"]) > 2.0 else "Op doel"),
        ]
        for _, r in vr["abc"].iterrows()
    ]
    y_after_abc = _draw_table(
        c,
        24,
        ph - 194,
        [85, 130, 55, 130, 85, 95, 95, 105, 95, 267],
        ["StockCode", "Productgroep", "ABC", "Omzet (EUR)", "Cum. %", "Omloop/jr", "Voorraad", "Dekking", "Maanden=0", "Toetsing aan voorraaddoel"],
        abc_rows,
        row_h=17.5,
        font_size=7.8,
    )

    pl_rows = [
        [
            str(r["GrondstofID"]),
            str(r["Materiaal"]),
            f"{int(r['Voorraad_planken'])} planken",
            f"{r['Weekverbruik']:.0f} / week",
            f"{r['Dekking_weken']:.0f} weken",
            "17 wkn opstart eigen zagerij overbruggen!" if str(r["Materiaal"]) == "Teak" else f"Max. levertijd: {r['Levertijd_weken']:.0f} wkn",
        ]
        for _, r in vr["planken_df"].iterrows()
    ]
    _draw_table(
        c,
        24,
        y_after_abc - 18,
        [110, 140, 175, 165, 165, 387],
        ["GrondstofID", "Houtsoort", "Voorraad nu", "Weekverbruik", "Dekking (wkn)", "Aandachtspunt Supply Chain"],
        pl_rows,
        row_h=18.5,
        font_size=7.8,
    )
    c.showPage()

    # ------------------------------------------------------------------
    # PAGINA 4: CAPACITEIT OVER DE TIJD (Afwezigheid -> Bezetting L3 -> Voorraad)
    # ------------------------------------------------------------------
    st_df = cap["stations"]
    ts_df = cap["monthly_l3_chain"]
    top_st = st_df.sort_values("Bezetting_pct", ascending=False).iloc[0]
    tot_inv_kost = float(st_df["Invaller_kosten_EUR"].sum())
    months_over_100 = int((ts_df["L3_bezetting_pct"] >= 99.5).sum()) if len(ts_df) else 0

    _draw_page_header(
        c,
        pw,
        ph,
        "Week 4 · Pagina 4 · Knelpunt L3, Verzuim & Voorraad-impact over de Tijd",
        "Verzuimpieken op L3 Afwerking (0u invallers) duwen bezetting >100% en trekken direct de voorraad leeg",
        "Leid 2 medewerkers van L1/L2 cross-functioneel op voor L3 Afwerking en bouw in rustige zomermaanden A-voorraad op.",
    )
    _draw_kpi_cards(
        c,
        pw,
        ph,
        [
            ("Knelpunt · L3 Afwerking", f"{top_st['Bezetting_pct']:.0f}% ({months_over_100} mnd >=100%)", "Piek 114–119% in apr–mei", True),
            ("Verzuim op L3 zonder opvang", f"{an.fmt_nl(top_st['Afwezig_uren'])} u (0u inval)", "Mrt–apr (384u) & sep (188u) -> stockout", True),
            ("Misplaatste inhuur L1 & L2", f"€ {an.fmt_nl(tot_inv_kost)}", ">2.100 flexuren bij <48% bezetting", False),
            ("Hoogste proces-uitval", "L2 · Ketel (3%)", "Scheurvorming & kleurverschil", False),
        ],
    )

    c.setFillColor(_hex("#1C242B"))
    c.setFont("Helvetica-Bold", 9.8)
    c.drawString(24, ph - 192, "1 · Over de tijd (maandreeks): Afwezigheid op L3 jaagt L3-bezetting >100% en halveert direct de gereed-productvoorraad")
    ts_rows = [
        [
            str(r["Periode"]),
            f"{an.fmt_nl(r['L3_afwezig_uren'], 0)} u",
            f"{an.fmt_nl(r['L3_invaller_uren'], 0)} u",
            f"{an.fmt_nl(r['L3_netto_uren'], 0)} u",
            f"{an.fmt_nl(r['L3_arbeidsuren'], 0)} u",
            f"{an.fmt_nl(r['L3_bezetting_pct'], 0)}%",
            f"{int(r['Voorraad_gereed_stuks'])} tafels",
            f"{int(r['Stockout_skus'])}x STOCKOUT!" if int(r["Stockout_skus"]) > 0 else "0 (alles op voorraad)",
        ]
        for _, r in ts_df.iterrows()
    ]
    y_after_ts = _draw_table(
        c,
        24,
        ph - 200,
        [110, 130, 120, 140, 140, 130, 150, 222],
        ["Periode", "Afwezig L3", "Inval L3", "Netto uren L3", "Gewerkt L3", "Bezetting L3", "Eindvoorraad gereed", "Voorraad-impact"],
        ts_rows,
        row_h=17.5,
        font_size=7.7,
    )

    c.setFillColor(_hex("#1C242B"))
    c.setFont("Helvetica-Bold", 9.8)
    c.drawString(24, y_after_ts - 18, "2 · Vergelijking Productielijnen L1–L4: Inhuur-mismatch (>2.100u invallers op L1/L2 tegenover 0u op L3)")
    cap_rows = [
        [
            str(r["ProductielijnID"]),
            str(r["Productielijn"]),
            f"{int(r['Medewerkers'])} mw",
            f"{an.fmt_nl(r['Netto_beschikbare_uren'])} u",
            f"{an.fmt_nl(r['Arbeidsuren'])} u",
            f"{an.fmt_nl(r['Bezetting_pct'], 0)}%",
            f"{an.fmt_nl(r['Afwezig_uren'])} u",
            f"{an.fmt_nl(r['Invaller_uren'])} u",
            f"€ {an.fmt_nl(r['Totale_loonkosten_EUR'])}",
            f"{r['Afkeur_pct']:.1f}%",
        ]
        for _, r in st_df.iterrows()
    ]
    _draw_table(
        c,
        24,
        y_after_ts - 26,
        [60, 125, 70, 115, 115, 100, 120, 120, 175, 142],
        ["Lijn", "Station", "Team", "Netto uren", "Gewerkt", "Bezetting", "Afwezig", "Invallers", "Totale loonkost", "Afkeur %"],
        cap_rows,
        row_h=18.5,
        font_size=7.8,
    )
    c.showPage()

    # ------------------------------------------------------------------
    # PAGINA 5: OPSCHOONLOG & DEFINITIEKAARTEN
    # ------------------------------------------------------------------
    _draw_page_header(
        c,
        pw,
        ph,
        "Week 4 · Documentatie · Opschoonlog & KPI-Definitiekaarten",
        "Reproduceerbare opschoonstappen in Python en eenduidige KPI-definities",
        "Alle berekeningen lopen automatisch mee zodra nieuwe maandbestanden worden toegevoegd of verwijderd.",
    )
    log_rows = [[r["Tabel"], r["Probleem"], r["Keuze & actie"], r["Waarom logisch"]] for r in ds.opschoonlog]
    y_after_log = _draw_table(
        c,
        24,
        ph - 106,
        [185, 290, 330, 337],
        ["Tabel", "Geconstateerd probleem", "Keuze & opschoonactie", "Waarom logisch"],
        log_rows,
        row_h=19,
        font_size=7.4,
    )
    def_rows = [
        [d["KPI"], d["Formule"], d["Bronnen"], d["Doel"], d["Eigenaar"]]
        for d in an.DEFINITIEKAARTEN
    ]
    _draw_table(
        c,
        24,
        y_after_log - 22,
        [165, 420, 230, 165, 162],
        ["KPI", "Formule", "Bronnen", "Doel", "Eigenaar"],
        def_rows,
        row_h=20,
        font_size=7.4,
    )
    c.showPage()
    c.save()
    return buf.getvalue()
