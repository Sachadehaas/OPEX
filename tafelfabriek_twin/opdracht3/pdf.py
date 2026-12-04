"""Driepagina A3 liggende vector-PDF generator voor Opdracht 3 (Replay, 2D-Gantt, Extra's & Eventlog)."""

from __future__ import annotations

import io
import os
from typing import Dict, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A3, landscape
from reportlab.pdfgen import canvas

from opdracht1.pdf import _hex, _wrap_text
from opdracht3 import data as d3


def _draw_board_vector(
    c: canvas.Canvas,
    board_rows: List[Dict[str, object]],
    k: int,
    x: float,
    y_bot: float,
    w: float,
    h: float,
) -> None:
    """Teken 'Het bord bij klokstand k' als vector-staafdiagram."""
    c.saveState()
    c.setFillColor(colors.white)
    c.setStrokeColor(_hex("#CBD5E1"))
    c.setLineWidth(0.8)
    c.roundRect(x, y_bot, w, h, 5, stroke=1, fill=1)

    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(x + 14, y_bot + h - 20, f"Het bord bij klokstand {k}: waar staan de orders?")

    # Legenda
    c.setFillColor(_hex("#1E40AF"))
    c.rect(x + w - 125, y_bot + h - 21, 9, 8, stroke=0, fill=1)
    c.setFillColor(_hex("#334155"))
    c.setFont("Helvetica", 7.5)
    c.drawString(x + w - 113, y_bot + h - 20, "bezig")
    c.setFillColor(_hex("#BE185D"))
    c.rect(x + w - 74, y_bot + h - 21, 9, 8, stroke=0, fill=1)
    c.setFillColor(_hex("#334155"))
    c.drawString(x + w - 62, y_bot + h - 20, "wachten")

    px = x + 125
    pw = w - 145
    py_bot = y_bot + 34
    py_top = y_bot + h - 38
    ph = py_top - py_bot
    max_x = max(3, max((int(r["totaal"]) for r in board_rows), default=0) + 1)

    for tick in range(max_x + 1):
        tx = px + (tick / max_x) * pw
        c.setStrokeColor(_hex("#E2E8F0"))
        c.setLineWidth(0.5)
        c.line(tx, py_bot, tx, py_top)
        c.setFillColor(_hex("#475569"))
        c.setFont("Helvetica", 7.2)
        c.drawCentredString(tx, py_bot - 11, str(tick))
    c.setFont("Helvetica-Bold", 7.5)
    c.drawCentredString(px + pw / 2.0, py_bot - 22, "aantal orders")

    row_h = ph / max(1, len(board_rows))
    bar_h = min(22.0, row_h * 0.62)
    for idx, r in enumerate(board_rows):
        yc = py_top - (idx + 0.5) * row_h
        c.setStrokeColor(_hex("#F1F5F9"))
        c.line(px, yc, px + pw, yc)
        c.setFillColor(_hex("#1E293B"))
        c.setFont("Helvetica-Bold", 7.6)
        c.drawRightString(px - 6, yc - 2.5, str(r["Stap"]))

        b_cnt = int(r["bezig"])
        w_cnt = int(r["wachten"])
        bw = (b_cnt / max_x) * pw
        ww = (w_cnt / max_x) * pw
        if b_cnt > 0:
            c.setFillColor(_hex("#1E40AF"))
            c.rect(px, yc - bar_h / 2.0, bw, bar_h, stroke=0, fill=1)
            c.setFillColor(colors.white)
            c.setFont("Helvetica-Bold", 7.5)
            c.drawCentredString(px + bw / 2.0, yc - 2.5, str(b_cnt))
        if w_cnt > 0:
            c.setFillColor(_hex("#BE185D"))
            c.rect(px + bw, yc - bar_h / 2.0, ww, bar_h, stroke=0, fill=1)
            c.setFillColor(colors.white)
            c.setFont("Helvetica-Bold", 7.5)
            c.drawCentredString(px + bw + ww / 2.0, yc - 2.5, str(w_cnt))
    c.restoreState()


def _draw_gantt_vector(
    c: canvas.Canvas,
    order_rows: List[d3.RoundOrderRow],
    eventlog: List[d3.EventLogRow],
    k: int,
    x: float,
    y_bot: float,
    w: float,
    h: float,
) -> None:
    """Teken de volledige Gantt (opdracht 2D) met blauwe klokstand-lijn."""
    c.saveState()
    c.setFillColor(colors.white)
    c.setStrokeColor(_hex("#CBD5E1"))
    c.setLineWidth(0.8)
    c.roundRect(x, y_bot, w, h, 5, stroke=1, fill=1)

    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(x + 14, y_bot + h - 20, "De Gantt (2D): één rij per order, groen bezig, oranje wachten")

    px = x + 90
    pw = w - 108
    py_bot = y_bot + 34
    py_top = y_bot + h - 38
    ph = py_top - py_bot

    def kx(klok: float) -> float:
        return px + ((25.0 - klok) / 25.0) * pw

    for tick in [25, 20, 15, 10, 5, 0]:
        tx = kx(tick)
        c.setStrokeColor(_hex("#E2E8F0"))
        c.setLineWidth(0.5)
        c.line(tx, py_bot, tx, py_top)
        c.setFillColor(_hex("#475569"))
        c.setFont("Helvetica", 7.2)
        c.drawCentredString(tx, py_bot - 11, str(tick))
    c.setFont("Helvetica-Bold", 7.5)
    c.drawCentredString(px + pw / 2.0, py_bot - 22, "klokstand (telt af)")

    ev_by_order: Dict[str, List[d3.EventLogRow]] = {}
    for ev in eventlog:
        ev_by_order.setdefault(ev.Order, []).append(ev)

    row_h = ph / max(1, len(order_rows))
    bar_h = min(18.0, row_h * 0.64)
    for idx, r in enumerate(order_rows):
        yc = py_top - (idx + 0.5) * row_h
        c.setStrokeColor(_hex("#F1F5F9"))
        c.line(px, yc, px + pw, yc)
        c.setFillColor(_hex("#1E293B"))
        c.setFont("Helvetica-Bold", 7.2)
        c.drawRightString(px - 6, yc - 2.4, r.order_id)

        evs = ev_by_order.get(r.order_id, [])
        if not evs:
            mx = kx(r.vrijgave if r.vrijgave is not None else 10)
            c.setFillColor(_hex("#DC2626"))
            c.setFont("Helvetica-Bold", 6.8)
            c.drawString(mx + 4, yc - 2.2, "x geen papiertje")
            continue

        for ev in evs:
            if ev.Duur <= 0:
                continue
            bx0 = kx(ev.Begin_klok)
            bx1 = kx(ev.Eind_klok)
            col = _hex("#1E40AF" if ev.Soort == "bezig" else "#BE185D")
            c.setFillColor(col)
            c.rect(bx0, yc - bar_h / 2.0, max(1.5, bx1 - bx0), bar_h, stroke=0, fill=1)

    # Klokstand k lijn
    lkx = kx(k)
    c.setStrokeColor(_hex("#1D4ED8"))
    c.setLineWidth(1.8)
    c.line(lkx, py_bot, lkx, py_top + 4)
    c.setFillColor(_hex("#1D4ED8"))
    c.setFont("Helvetica-Bold", 7.8)
    c.drawString(min(px + pw - 56, lkx + 3), py_bot + 4, f"klokstand {k}")
    c.restoreState()


def _draw_wait_ranking_vector(
    c: canvas.Canvas,
    wait_rows: List[Dict[str, object]],
    x: float,
    y_bot: float,
    w: float,
    h: float,
) -> None:
    c.saveState()
    c.setFillColor(colors.white)
    c.setStrokeColor(_hex("#CBD5E1"))
    c.setLineWidth(0.8)
    c.roundRect(x, y_bot, w, h, 5, stroke=1, fill=1)
    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 10.0)
    c.drawString(x + 12, y_bot + h - 18, "Wachttijd per stap over alle orders samen (2D — grootste bovenaan)")

    px = x + 125
    pw = w - 205
    py_bot = y_bot + 26
    py_top = y_bot + h - 32
    ph = py_top - py_bot
    max_w = max(5, max((int(r["Wachttijd_min"]) for r in wait_rows), default=0))
    row_h = ph / max(1, len(wait_rows))
    bar_h = min(18.0, row_h * 0.62)
    for idx, r in enumerate(wait_rows):
        yc = py_top - (idx + 0.5) * row_h
        c.setFillColor(_hex("#1E293B"))
        c.setFont("Helvetica-Bold", 7.4)
        c.drawRightString(px - 6, yc - 2.3, str(r["Stap"]))
        val = int(r["Wachttijd_min"])
        bw = (val / max_w) * pw
        c.setFillColor(_hex("#BE185D"))
        c.rect(px, yc - bar_h / 2.0, bw, bar_h, stroke=0, fill=1)
        c.setFillColor(_hex("#334155"))
        c.setFont("Helvetica-Bold", 7.2)
        c.drawString(px + bw + 5, yc - 2.3, f"{val} min ({r['Aandeel_pct']}%)")
    c.restoreState()


def _draw_single_route_vector(
    c: canvas.Canvas,
    row: d3.RoundOrderRow,
    order_events: List[d3.EventLogRow],
    k: int,
    x: float,
    y_bot: float,
    w: float,
    h: float,
) -> None:
    c.saveState()
    c.setFillColor(colors.white)
    c.setStrokeColor(_hex("#CBD5E1"))
    c.setLineWidth(0.8)
    c.roundRect(x, y_bot, w, h, 5, stroke=1, fill=1)
    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 10.0)
    c.drawString(x + 12, y_bot + h - 18, f"Route van gekozen order: {row.order_id} · {row.aantal}x {row.artikel} {row.kleur} ({row.klant})")

    px = x + 120
    pw = w - 138
    py_bot = y_bot + 28
    py_top = y_bot + h - 34
    ph = py_top - py_bot

    def kx(klok: float) -> float:
        return px + ((25.0 - klok) / 25.0) * pw

    for tick in [25, 20, 15, 10, 5, 0]:
        tx = kx(tick)
        c.setStrokeColor(_hex("#E2E8F0"))
        c.setLineWidth(0.5)
        c.line(tx, py_bot, tx, py_top)
        c.setFillColor(_hex("#475569"))
        c.setFont("Helvetica", 7.0)
        c.drawCentredString(tx, py_bot - 10, str(tick))

    row_h = ph / max(1, len(order_events))
    bar_h = min(16.0, row_h * 0.62)
    for idx, ev in enumerate(order_events):
        yc = py_top - (idx + 0.5) * row_h
        c.setFillColor(_hex("#1E293B"))
        c.setFont("Helvetica", 7.2)
        c.drawRightString(px - 6, yc - 2.3, ev.Stap)
        bx0 = kx(ev.Begin_klok)
        bx1 = kx(ev.Eind_klok)
        bw = max(1.6, bx1 - bx0)
        col = _hex("#1E40AF" if ev.Soort == "bezig" else "#BE185D")
        c.setFillColor(col)
        c.rect(bx0, yc - bar_h / 2.0, bw, bar_h, stroke=0, fill=1)
        if ev.Duur > 0:
            c.setFont("Helvetica-Bold", 6.5)
            if bw >= 16:
                c.setFillColor(colors.white)
                c.drawCentredString(bx0 + bw / 2.0, yc - 2.2, f"{ev.Duur}m")
            else:
                c.setFillColor(_hex("#334155"))
                c.drawString(bx1 + 3, yc - 2.2, f"{ev.Duur}m")

    c.setStrokeColor(_hex("#1D4ED8"))
    c.setLineWidth(1.5)
    c.line(kx(k), py_bot, kx(k), py_top + 2)
    if row.beloofd is not None:
        c.setStrokeColor(_hex("#0F172A"))
        c.setDash(3, 2)
        c.setLineWidth(1.0)
        c.line(kx(row.beloofd), py_bot, kx(row.beloofd), py_top + 2)
        c.setDash()
    c.restoreState()


def _draw_cfd_vector(
    c: canvas.Canvas,
    cfd_rows: List[Dict[str, int]],
    k: int,
    x: float,
    y_bot: float,
    w: float,
    h: float,
) -> None:
    c.saveState()
    c.setFillColor(colors.white)
    c.setStrokeColor(_hex("#CBD5E1"))
    c.setLineWidth(0.8)
    c.roundRect(x, y_bot, w, h, 5, stroke=1, fill=1)
    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 9.2)
    c.drawString(x + 12, y_bot + h - 18, "Extra 1 · Cumulatieve stroom (binnen vs. geleverd)")

    px = x + 36
    pw = w - 52
    py_bot = y_bot + 26
    py_top = y_bot + h - 34
    ph = py_top - py_bot
    max_y = max(2, max((r["binnen"] for r in cfd_rows), default=0))

    def kx(klok: float) -> float:
        return px + ((25.0 - klok) / 25.0) * pw

    def ky(val: float) -> float:
        return py_bot + (val / max_y) * ph

    for tick in [25, 20, 15, 10, 5, 0]:
        c.setStrokeColor(_hex("#E2E8F0"))
        c.line(kx(tick), py_bot, kx(tick), py_top)
        c.setFillColor(_hex("#475569"))
        c.setFont("Helvetica", 6.8)
        c.drawCentredString(kx(tick), py_bot - 10, str(tick))

    # Lijn binnen
    c.setStrokeColor(_hex("#1D4ED8"))
    c.setLineWidth(1.6)
    p = c.beginPath()
    p.moveTo(kx(cfd_rows[0]["klok"]), ky(cfd_rows[0]["binnen"]))
    for r in cfd_rows[1:]:
        p.lineTo(kx(r["klok"]), ky(r["binnen"]))
    c.drawPath(p, stroke=1, fill=0)

    # Lijn geleverd
    c.setStrokeColor(_hex("#1E40AF"))
    c.setLineWidth(1.6)
    p2 = c.beginPath()
    p2.moveTo(kx(cfd_rows[0]["klok"]), ky(cfd_rows[0]["geleverd"]))
    for r in cfd_rows[1:]:
        p2.lineTo(kx(r["klok"]), ky(r["geleverd"]))
    c.drawPath(p2, stroke=1, fill=0)

    c.setStrokeColor(_hex("#0F172A"))
    c.setDash(3, 2)
    c.line(kx(k), py_bot, kx(k), py_top)
    c.setDash()
    c.setFont("Helvetica-Bold", 6.8)
    c.setFillColor(_hex("#1D4ED8"))
    c.drawString(px + 6, py_top - 8, "— Binnen")
    c.setFillColor(_hex("#1E40AF"))
    c.drawString(px + 54, py_top - 8, "— Geleverd")
    c.restoreState()


def _draw_perf_vector(
    c: canvas.Canvas,
    perf: Dict[str, object],
    x: float,
    y_bot: float,
    w: float,
    h: float,
) -> None:
    c.saveState()
    c.setFillColor(colors.white)
    c.setStrokeColor(_hex("#CBD5E1"))
    c.setLineWidth(0.8)
    c.roundRect(x, y_bot, w, h, 5, stroke=1, fill=1)
    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 9.2)
    c.drawString(x + 12, y_bot + h - 18, f"Extra 2 · Op tijd vs. te laat (Netto € {perf['netto']:.0f})")

    counts = perf["counts"]
    items = [
        ("Op tijd", int(counts["Op tijd"]), "#1E40AF"),
        ("Te laat", int(counts["Te laat"]), "#BE185D"),
        ("Niet gel.", int(counts["Niet geleverd (boete 25%)"]), "#DC2626"),
        ("Geen pap.", int(counts["Geen papiertje"]), "#94A3B8"),
    ]
    px = x + 32
    pw = w - 48
    py_bot = y_bot + 30
    py_top = y_bot + h - 38
    ph = py_top - py_bot
    max_v = max(2, max(v for _, v, _ in items))
    bw = pw / (len(items) * 1.65)
    gap = (pw - len(items) * bw) / max(1, len(items) - 1)
    for idx, (lbl, val, col) in enumerate(items):
        bx = px + idx * (bw + gap)
        bh = (val / max_v) * ph
        c.setFillColor(_hex(col))
        c.rect(bx, py_bot, bw, bh, stroke=0, fill=1)
        c.setFillColor(_hex("#0F172A"))
        c.setFont("Helvetica-Bold", 8.0)
        c.drawCentredString(bx + bw / 2.0, py_bot + bh + 4, str(val))
        c.setFont("Helvetica", 7.0)
        c.drawCentredString(bx + bw / 2.0, py_bot - 11, lbl)
    c.restoreState()


def _draw_breakdown_vector(
    c: canvas.Canvas,
    breakdown_rows: List[Dict[str, object]],
    x: float,
    y_bot: float,
    w: float,
    h: float,
) -> None:
    c.saveState()
    c.setFillColor(colors.white)
    c.setStrokeColor(_hex("#CBD5E1"))
    c.setLineWidth(0.8)
    c.roundRect(x, y_bot, w, h, 5, stroke=1, fill=1)
    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 9.2)
    c.drawString(x + 12, y_bot + h - 18, "Extra 3 · Spoed vs. Gewoon vs. Afkeur/Herstel")

    y = y_bot + h - 42
    c.setFont("Helvetica-Bold", 7.4)
    c.setFillColor(_hex("#334155"))
    c.drawString(x + 14, y, "Categorie")
    c.drawRightString(x + w - 165, y, "Orders")
    c.drawRightString(x + w - 95, y, "Gem. DLT")
    c.drawRightString(x + w - 20, y, "Gem. wachten")
    y -= 6
    c.setStrokeColor(_hex("#CBD5E1"))
    c.line(x + 12, y, x + w - 12, y)
    y -= 16
    for r in breakdown_rows:
        c.setFillColor(_hex("#0F172A"))
        c.setFont("Helvetica-Bold", 7.6)
        c.drawString(x + 14, y, str(r["Categorie"]))
        c.setFont("Helvetica", 7.6)
        c.drawRightString(x + w - 165, y, str(r["Aantal"]))
        c.drawRightString(x + w - 95, y, f"{r['Gem_doorlooptijd']} min")
        c.drawRightString(x + w - 20, y, f"{r['Gem_wachttijd']} min")
        y -= 20

    c.setFillColor(_hex("#475569"))
    c.setFont("Helvetica", 7.2)
    c.drawString(x + 14, y_bot + 16, "Orders met afkeur/herstel hebben de langste totale wachttijd (H3 + H7).")
    c.restoreState()


def build_opdracht3_pdf_bytes(
    order_rows: Optional[List[d3.RoundOrderRow]] = None,
    k: int = 15,
    selected_order_id: str = "F1-R1-02",
    dataset_label: str = "Fabriek F1 · Ronde 1",
    conclusie_titel: Optional[str] = None,
) -> bytes:
    """Genereer de 3-pagina A3 liggende vector-PDF voor Opdracht 3."""
    rows = order_rows or d3.build_f1_ronde1_default_rows()
    evs = d3.generate_eventlog(rows)
    title = conclusie_titel or d3.generate_conclusion_title(rows, evs)
    board_rows = d3.board_at_clock(evs, k)
    wait_rows = d3.wait_time_by_step(evs)
    cfd_rows = d3.cumulative_flow(rows)
    perf = d3.delivery_performance(rows)
    breakdown = d3.scenario_breakdown(rows, evs)

    sel_row = next((r for r in rows if r.order_id == selected_order_id), rows[0])
    sel_evs = [ev for ev in evs if ev.Order == sel_row.order_id]

    buf = io.BytesIO()
    page_w, page_h = landscape(A3)  # 1190.55 x 841.89 pt
    c = canvas.Canvas(buf, pagesize=landscape(A3))
    c.setTitle(f"Opdracht 3 - Replay {dataset_label}")
    c.setAuthor("Operational Excellence · Week 3")

    # ------------------------------------------------------------------
    # PAGINA 1: CONCLUSIETITEL + BORD (LINKS) + GANTT 2D (RECHTS)
    # ------------------------------------------------------------------
    c.setFillColor(_hex("#F8FAFC"))
    c.rect(0, 0, page_w, page_h, stroke=0, fill=1)

    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 15.0)
    title_lines = _wrap_text(title, "Helvetica-Bold", 15.0, page_w - 56, c)
    y_t = page_h - 32
    for tl in title_lines[:2]:
        c.drawString(28, y_t, tl)
        y_t -= 18
    c.setFillColor(_hex("#475569"))
    c.setFont("Helvetica", 9.0)
    c.drawString(28, y_t - 2, f"Opdracht 3 · Interactieve Replay ({dataset_label}) · Gekozen momentopname: klokstand {k}")

    # Links: Bord, Rechts: Gantt
    top_y = y_t - 18
    left_w = 450
    right_w = page_w - 70 - left_w
    _draw_board_vector(c, board_rows, k, 28, 30, left_w, top_y - 30)
    _draw_gantt_vector(c, rows, evs, k, 42 + left_w, 30, right_w, top_y - 30)
    c.showPage()

    # ------------------------------------------------------------------
    # PAGINA 2: WACHTTIJD-RANKING (2D) + ORDER-ROUTE + EXTRA ANALYSES
    # ------------------------------------------------------------------
    c.setFillColor(_hex("#F8FAFC"))
    c.rect(0, 0, page_w, page_h, stroke=0, fill=1)
    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 15.0)
    c.drawString(28, page_h - 36, f"Opdracht 3 · Wachttijd per stap (2D), Orderroute ({sel_row.order_id}) & Extra analyses")
    c.setFillColor(_hex("#475569"))
    c.setFont("Helvetica", 9.0)
    c.drawString(28, page_h - 52, f"{dataset_label} · Klokstand {k} · Inclusief cumulatieve stroom, op tijd/te laat (€) en spoed vs. gewoon")

    half_w = (page_w - 70) / 2.0
    _draw_wait_ranking_vector(c, wait_rows, 28, page_h - 420, half_w, 350)
    _draw_single_route_vector(c, sel_row, sel_evs, k, 42 + half_w, page_h - 420, half_w, 350)

    third_w = (page_w - 84) / 3.0
    _draw_cfd_vector(c, cfd_rows, k, 28, 30, third_w, page_h - 468)
    _draw_perf_vector(c, perf, 42 + third_w, 30, third_w, page_h - 468)
    _draw_breakdown_vector(c, breakdown, 56 + 2 * third_w, 30, third_w, page_h - 468)
    c.showPage()

    # ------------------------------------------------------------------
    # PAGINA 3: EVENTLOG TABEL (TWEE KOLOMMEN NAAST ELKAAR)
    # ------------------------------------------------------------------
    c.setFillColor(_hex("#F8FAFC"))
    c.rect(0, 0, page_w, page_h, stroke=0, fill=1)
    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 15.0)
    c.drawString(28, page_h - 36, f"Opdracht 3 · De Eventlog ({dataset_label} · {len(evs)} regels)")
    c.setFillColor(_hex("#475569"))
    c.setFont("Helvetica", 9.0)
    c.drawString(28, page_h - 52, "Één regel per actieve orderstap (0-min overgangen weggelaten) · Duur = Begin_klok - Eind_klok · Actief als Begin_klok >= k > Eind_klok")

    cols = [
        ("Order", 62),
        ("Nr", 20),
        ("Stap", 96),
        ("Rol", 84),
        ("Beg", 26),
        ("Eind", 26),
        ("Duur", 28),
        ("Soort", 42),
        ("Opmerking", 172),
    ]
    block_w = sum(cw for _, cw in cols)  # 556 pt
    mid_idx = (len(evs) + 1) // 2
    halves = [(28, evs[:mid_idx]), (28 + block_w + 22, evs[mid_idx:])]

    for bx, chunk in halves:
        yt = page_h - 70
        c.setFillColor(_hex("#1E293B"))
        c.rect(bx, yt - 18, block_w, 18, stroke=0, fill=1)
        cx_cur = bx
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 6.8)
        for cname, cw in cols:
            c.drawString(cx_cur + 4, yt - 12.5, cname)
            cx_cur += cw

        yc = yt - 18
        rh = min(14.5, (yt - 46) / max(1, len(chunk)))
        for r_i, ev in enumerate(chunk):
            bg = "#FFFFFF" if r_i % 2 == 0 else "#F8FAFC"
            c.setFillColor(_hex(bg))
            c.setStrokeColor(_hex("#E2E8F0"))
            c.setLineWidth(0.4)
            c.rect(bx, yc - rh, block_w, rh, stroke=1, fill=1)
            vals = [
                ev.Order,
                str(ev.Stap_nr),
                ev.Stap,
                ev.Rol,
                str(ev.Begin_klok),
                str(ev.Eind_klok),
                str(ev.Duur),
                ev.Soort,
                ev.Opmerking[:38] + ("…" if len(ev.Opmerking) > 38 else ""),
            ]
            cx_cur = bx
            for idx_c, ((_, cw), val) in enumerate(zip(cols, vals)):
                if idx_c == 7:
                    c.setFillColor(_hex("#1E40AF" if val == "bezig" else "#BE185D"))
                    c.setFont("Helvetica-Bold", 6.4)
                else:
                    c.setFillColor(_hex("#1E293B"))
                    c.setFont("Helvetica", 6.4)
                c.drawString(cx_cur + 3.5, yc - rh + 4.0, val)
                cx_cur += cw
            yc -= rh

    c.showPage()
    c.save()
    return buf.getvalue()


def save_opdracht3_pdf(
    output_path: str,
    order_rows: Optional[List[d3.RoundOrderRow]] = None,
    k: int = 15,
    selected_order_id: str = "F1-R1-02",
    dataset_label: str = "Fabriek F1 · Ronde 1",
    conclusie_titel: Optional[str] = None,
) -> str:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    data = build_opdracht3_pdf_bytes(
        order_rows=order_rows,
        k=k,
        selected_order_id=selected_order_id,
        dataset_label=dataset_label,
        conclusie_titel=conclusie_titel,
    )
    with open(output_path, "wb") as f:
        f.write(data)
    return output_path


if __name__ == "__main__":
    base = os.path.dirname(os.path.dirname(__file__))
    pdf_out = os.path.join(base, "exports", "opdracht3_replay_en_eventlog.pdf")
    csv_out = os.path.join(base, "exports", "opdracht3_eventlog_F1_R1.csv")
    rows = d3.build_f1_ronde1_default_rows()
    evs = d3.generate_eventlog(rows)
    save_opdracht3_pdf(pdf_out, order_rows=rows)
    os.makedirs(os.path.dirname(csv_out), exist_ok=True)
    with open(csv_out, "wb") as f:
        f.write(d3.eventlog_to_csv_bytes(evs))
    print(f"PDF geschreven naar: {pdf_out}")
    print(f"CSV geschreven naar: {csv_out}")
