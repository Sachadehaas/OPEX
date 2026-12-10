"""A3 liggende vector-PDF export voor Week 4 (Opdracht 4: Pagina 1–4, Opschoonlog & Definitiekaarten)."""

from __future__ import annotations

import io
from typing import Dict, List, Optional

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

    c.setFillColor(_hex("#5B7FA6"))
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(38, page_h - 36, eyebrow.upper())

    c.setFillColor(_hex("#1C242B"))
    c.setFont("Helvetica-Bold", 14.5)
    c.drawString(38, page_h - 55, title)

    c.setFillColor(_hex("#8E4152"))
    c.setFont("Helvetica-Bold", 9.2)
    c.drawString(38, page_h - 72, f"Wat nu (directiebesluit): {action}")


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
    c.setFillColor(_hex("#5B7FA6"))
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
    # PAGINA 1: OVERZICHT
    # ------------------------------------------------------------------
    _draw_page_header(
        c,
        pw,
        ph,
        "Week 4 · Pagina 1 · Directie-overzicht (Groep 19)",
        f"Werkelijke brutomarge daalt naar {ov['marge_cur_pct']:.1f}% door duurdere inkoop",
        "Inkoopcontracten herzien (Pagina 2) en voorraad/knelpunt bijsturen (Operations & Inkoop).",
    )
    kpis = [
        ("Omzet (2026 / selectie)", f"€ {an.fmt_nl(ov['omzet_cur'])}", f"VJ zelfde mnd: € {an.fmt_nl(ov['omzet_vj'])}"),
        ("Werkelijke Brutomarge", f"{an.fmt_nl(ov['marge_cur_pct'], 1)}%", f"VJ: {an.fmt_nl(ov['marge_vj_pct'], 1)}%"),
        ("Gem. Station-bezetting", f"{an.fmt_nl(ov['gem_bezetting'], 1)}%", f"Knelpunt: {ov['knelpunt']} ({an.fmt_nl(ov['knelpunt_pct'], 1)}%)"),
        ("Afkeurpercentage", f"{an.fmt_nl(ov['afkeur_pct'], 2)}%", "Uitval t.o.v. L4"),
        ("Voorraadwaarde", f"€ {an.fmt_nl(ov['voorraadwaarde'])}", f"Peil: {ov['last_voorraad_periode']}"),
    ]
    kx = 24
    kw = (pw - 48 - 4 * 12) / 5.0
    for idx, (lbl, val, sub) in enumerate(kpis):
        bx = kx + idx * (kw + 12)
        c.setFillColor(colors.white)
        c.setStrokeColor(_hex("#DDD6CC"))
        c.roundRect(bx, ph - 178, kw, 76, 5, stroke=1, fill=1)
        c.setFillColor(_hex("#5E6870"))
        c.setFont("Helvetica-Bold", 8.0)
        c.drawString(bx + 10, ph - 120, lbl.upper())
        c.setFillColor(_hex("#5B7FA6") if idx != 1 else _hex("#B56576"))
        c.setFont("Helvetica-Bold", 17.0)
        c.drawString(bx + 10, ph - 144, val)
        c.setFillColor(_hex("#475569"))
        c.setFont("Helvetica", 8.0)
        c.drawString(bx + 10, ph - 164, sub)

    monthly = ov["monthly"].tail(14)
    m_rows = [
        [
            str(r["Periode"]),
            f"{int(r['Aantal'])}",
            f"€ {an.fmt_nl(r['Omzet'])}",
            f"€ {an.fmt_nl(r['Werk_marge'])}",
            f"{an.fmt_nl(r['Werk_marge_pct'], 1)}%",
            f"{an.fmt_nl(r['Std_marge_pct'], 1)}%",
        ]
        for _, r in monthly.iterrows()
    ]
    _draw_table(
        c,
        24,
        ph - 200,
        [130, 120, 210, 220, 230, 232],
        ["Periode", "Stuks", "Omzet (EUR)", "Werkelijke Marge (EUR)", "Werkelijke Marge (%)", "Standaard Marge (%)"],
        m_rows,
        row_h=20,
        font_size=8.2,
    )
    c.showPage()

    # ------------------------------------------------------------------
    # PAGINA 2: INKOOP & OFFERTES
    # ------------------------------------------------------------------
    besp_k = ink["totale_besparing_eur"] / 1000.0
    _draw_page_header(
        c,
        pw,
        ph,
        "Week 4 · Pagina 2 · Inkoop & Offertes (PAAC · Duo Supply Chain)",
        f"Eén Teak-leverancier (+42%) veroorzaakt het margelek; aanbevolen pakket bespaart € {besp_k:.0f}k/jr",
        "Kies OF-2611-29 (zelf zagen) voor Teak, OF-2611-92 voor Eiken en OF-2611-27 voor Noten (excl. € 26k sunk cost).",
    )
    tco_rows = [
        [
            str(r["Houtsoort"]),
            str(r["OfferteID"]),
            str(r["Aanbieder"]),
            f"€ {an.fmt_nl(r['Staffelprijs_EUR'], 2)}",
            f"€ {an.fmt_nl(r['Vaste_en_afschrijving_EUR'])}",
            f"€ {an.fmt_nl(r['Jaarkosten_TCO_EUR'])}",
            f"€ {an.fmt_nl_signed(r['Verschil_vs_huidig_EUR'])}",
            str(r["Capaciteit_opmerking"]),
        ]
        for _, r in ink["tco_df"].iterrows()
    ]
    _draw_table(
        c,
        24,
        ph - 106,
        [85, 110, 210, 95, 115, 125, 125, 277],
        ["Hout", "Offerte", "Aanbieder", "Prijs/plank", "Vast+Afschr/jr", "Jaarkosten TCO", "vs Huidig", "Capaciteit / Toelichting"],
        tco_rows,
        row_h=19,
        font_size=7.6,
    )
    c.showPage()

    # ------------------------------------------------------------------
    # PAGINA 3: VOORRAAD & ABC
    # ------------------------------------------------------------------
    _draw_page_header(
        c,
        pw,
        ph,
        "Week 4 · Pagina 3 · Voorraad & ABC-analyse (Duo Voorraad)",
        "A-artikelen dragen ~80% van de omzet, terwijl meerdere SKU's voorraad 0 raken",
        "Verhoog veiligheidsvoorraad op snellopende A-artikelen en verlaag buffer op trage C-artikelen.",
    )
    abc_rows = [
        [
            str(r["StockCode"]),
            str(r["Productgroep"]),
            str(r["ABC_klasse"]),
            f"€ {an.fmt_nl(r['Omzet'])}",
            f"{r['Cum_omzet_pct']:.1f}%",
            f"{r['Omloopsnelheid']:.1f}x",
            f"{r['Laatste_voorraad']:.0f}",
            f"{r['Dekking_maanden']:.2f} mnd",
            f"{int(r['Maanden_nul'])}x",
        ]
        for _, r in vr["abc"].iterrows()
    ]
    y_after_abc = _draw_table(
        c,
        24,
        ph - 106,
        [95, 145, 75, 155, 115, 125, 125, 155, 152],
        ["StockCode", "Productgroep", "ABC", "Omzet (EUR)", "Cum. %", "Omloop/jr", "Voorraad (st)", "Dekking", "Maanden = 0"],
        abc_rows,
        row_h=19,
        font_size=8.0,
    )
    pl_rows = [
        [
            str(r["GrondstofID"]),
            str(r["Materiaal"]),
            f"{int(r['Voorraad_planken'])} planken",
            f"{r['Weekverbruik']:.1f} / week",
            f"{r['Dekking_weken']:.1f} weken",
        ]
        for _, r in vr["planken_df"].iterrows()
    ]
    _draw_table(
        c,
        24,
        y_after_abc - 24,
        [140, 200, 240, 240, 322],
        ["GrondstofID", "Houtsoort", "Voorraad planken", "Gem. weekverbruik", "Dekking in weken"],
        pl_rows,
        row_h=20,
        font_size=8.2,
    )
    c.showPage()

    # ------------------------------------------------------------------
    # PAGINA 4: CAPACITEIT & KNELPUNT
    # ------------------------------------------------------------------
    _draw_page_header(
        c,
        pw,
        ph,
        "Week 4 · Pagina 4 · Capaciteit, Personeel & Meetvoorstel",
        "Bezetting, invallers, loonkosten en afkeur per productiestation",
        "Meet gerichte cyclustijden, omsteltijden en stilstandsoorzaken op het knelpuntstation.",
    )
    cap_rows = [
        [
            str(r["ProductielijnID"]),
            str(r["Productielijn"]),
            f"{int(r['Medewerkers'])} FTE",
            f"{an.fmt_nl(r['Netto_beschikbare_uren'])} u",
            f"{an.fmt_nl(r['Arbeidsuren'])} u",
            f"{an.fmt_nl(r['Bezetting_pct'], 1)}%",
            f"{an.fmt_nl(r['Aantal_goed'])} / {an.fmt_nl(r['Max_output_tafels'])}",
            f"{an.fmt_nl(r['Afwezig_uren'])}u / {an.fmt_nl(r['Invaller_uren'])}u",
            f"€ {an.fmt_nl(r['Totale_loonkosten_EUR'])}",
            f"{r['Afkeur_pct']:.2f}%",
        ]
        for _, r in cap["stations"].iterrows()
    ]
    _draw_table(
        c,
        24,
        ph - 106,
        [55, 110, 65, 105, 100, 95, 165, 145, 160, 142],
        ["Lijn", "Station", "Team", "Netto uren", "Gewerkte u", "Bezetting", "Output / Max", "Afw. / Invallers", "Loonkosten", "Afkeur %"],
        cap_rows,
        row_h=22,
        font_size=8.0,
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
