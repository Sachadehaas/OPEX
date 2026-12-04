"""Vector-PDF generator (A3 liggend) voor Opdracht 1 van De Tafelfabriek."""

from __future__ import annotations

import io
import math
import os
from typing import Optional, Tuple

from reportlab.lib import colors
from reportlab.lib.pagesizes import A3, landscape
from reportlab.pdfgen import canvas

from opdracht1 import data as fd
from opdracht1.svg import SPOED_EDGES, compute_highlight_sets


def _hex(h: str) -> colors.Color:
    return colors.HexColor(h)


def _draw_arrowhead(
    c: canvas.Canvas,
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    color: colors.Color,
    size: float = 5.5,
) -> None:
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    length = math.hypot(dx, dy)
    if length < 1e-6:
        return
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    tip = p2
    left = (p2[0] - ux * size + px * (size * 0.52), p2[1] - uy * size + py * (size * 0.52))
    right = (p2[0] - ux * size - px * (size * 0.52), p2[1] - uy * size - py * (size * 0.52))
    c.saveState()
    c.setFillColor(color)
    c.setStrokeColor(color)
    path = c.beginPath()
    path.moveTo(*tip)
    path.lineTo(*left)
    path.lineTo(*right)
    path.close()
    c.drawPath(path, stroke=0, fill=1)
    c.restoreState()


def _draw_shape_pdf(
    c: canvas.Canvas,
    node: fd.FlowNode,
    tx,
    ty,
    scale: float,
    fill_hex: str,
    stroke_hex: str,
    stroke_width: float,
) -> None:
    x = tx(node.x)
    y_top = ty(node.y)
    w = node.w * scale
    h = node.h * scale
    y_bot = y_top - h
    cx = x + w / 2.0
    cy = y_bot + h / 2.0

    c.saveState()
    c.setFillColor(_hex(fill_hex))
    c.setStrokeColor(_hex(stroke_hex))
    c.setLineWidth(stroke_width)

    if node.shape == "start_end":
        r = min(h / 2.0, 13.0)
        c.roundRect(x, y_bot, w, h, r, stroke=1, fill=1)

    elif node.shape == "activity":
        c.roundRect(x, y_bot, w, h, 3.5, stroke=1, fill=1)

    elif node.shape == "decision":
        path = c.beginPath()
        path.moveTo(cx, y_top)
        path.lineTo(x + w, cy)
        path.lineTo(cx, y_bot)
        path.lineTo(x, cy)
        path.close()
        c.drawPath(path, stroke=1, fill=1)

    elif node.shape == "queue":
        ry = 4.8
        path = c.beginPath()
        path.moveTo(x, y_top - ry)
        path.lineTo(x, y_bot + ry)
        path.arcTo(x, y_bot, x + w, y_bot + 2 * ry, 180, 180)
        path.lineTo(x + w, y_top - ry)
        path.close()
        c.drawPath(path, stroke=1, fill=1)
        c.ellipse(x, y_top - 2 * ry, x + w, y_top, stroke=1, fill=1)

    elif node.shape == "stock":
        path = c.beginPath()
        path.moveTo(cx, y_top)
        path.lineTo(x + w, y_bot)
        path.lineTo(x, y_bot)
        path.close()
        c.drawPath(path, stroke=1, fill=1)

    else:  # document
        wh = 4.0
        yb = y_bot + wh
        path = c.beginPath()
        path.moveTo(x, y_top)
        path.lineTo(x + w, y_top)
        path.lineTo(x + w, yb)
        path.curveTo(x + w * 0.72, y_bot - 2.5, x + w * 0.56, yb + 3.0, cx, yb)
        path.curveTo(x + w * 0.44, yb - 3.0, x + w * 0.25, y_bot + 0.5, x, yb - 1.5)
        path.close()
        c.drawPath(path, stroke=1, fill=1)

    c.restoreState()


def _draw_pill_pdf(
    c: canvas.Canvas,
    x: float,
    y_top: float,
    text: str,
    bg_hex: str,
    fg_hex: str = "#FFFFFF",
    font_size: float = 4.6,
) -> float:
    c.saveState()
    c.setFont("Helvetica-Bold", font_size)
    tw = c.stringWidth(text, "Helvetica-Bold", font_size)
    pw = max(11.0, tw + 5.5)
    ph = 8.2
    c.setFillColor(_hex(bg_hex))
    c.setStrokeColor(colors.white)
    c.setLineWidth(0.6)
    c.roundRect(x, y_top - ph, pw, ph, ph / 2.0, stroke=1, fill=1)
    c.setFillColor(_hex(fg_hex))
    c.drawCentredString(x + pw / 2.0, y_top - ph + 2.3, text)
    c.restoreState()
    return pw


def _wrap_text(text: str, font_name: str, font_size: float, max_width: float, c: canvas.Canvas) -> list[str]:
    words = text.split()
    lines = []
    cur = ""
    for word in words:
        test = f"{cur} {word}".strip()
        if c.stringWidth(test, font_name, font_size) <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def build_pdf_bytes(
    highlight_wat_als: Optional[str] = None,
    highlight_terugweg: Optional[str] = None,
    highlight_huisregel: Optional[str] = None,
    show_role_colors: bool = True,
    show_randvoorwaarden: bool = False,
) -> bytes:
    """Genereer de 2-pagina A3 liggende vector-PDF en retourneer bytes."""
    buf = io.BytesIO()
    page_w, page_h = landscape(A3)  # 1190.55 x 841.89 pt
    margin = 14.0
    usable_w = page_w - 2 * margin
    usable_h = page_h - 2 * margin
    scale = min(usable_w / fd.CANVAS_W, usable_h / fd.CANVAS_H)
    off_x = (page_w - fd.CANVAS_W * scale) / 2.0
    off_y = (page_h - fd.CANVAS_H * scale) / 2.0

    def tx(x: float) -> float:
        return off_x + x * scale

    def ty(y: float) -> float:
        return page_h - (off_y + y * scale)

    c = canvas.Canvas(buf, pagesize=landscape(A3))
    c.setTitle("Opdracht 1 - Flowchart De Tafelfabriek (Fabriek F1)")
    c.setAuthor("Operational Excellence · Week 3")

    is_hl, hl_nodes, hl_edges = compute_highlight_sets(
        highlight_wat_als=highlight_wat_als,
        highlight_terugweg=highlight_terugweg,
        highlight_huisregel=highlight_huisregel,
    )

    # Achtergrond
    c.setFillColor(_hex("#F8FAFC"))
    c.rect(0, 0, page_w, page_h, stroke=0, fill=1)

    # Headerkaart
    c.setFillColor(colors.white)
    c.setStrokeColor(_hex("#CBD5E1"))
    c.setLineWidth(0.8)
    c.roundRect(tx(16), ty(110), (fd.CANVAS_W - 32) * scale, 100 * scale, 5, stroke=1, fill=1)

    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(tx(36), ty(40), "De Tafelfabriek (Fabriek F1) - Volledige Flowchart (Opdracht 1)")
    c.setFillColor(_hex("#475569"))
    c.setFont("Helvetica", 6.2)
    c.drawString(
        tx(36),
        ty(62),
        "Van klantorder bij verkoop tot getekend orderpapiertje in vak Geleverd/Facturatie · "
        "16 beslisruiten (met beslisser), H1-H9, 4 terugwegen en wat-als A-H",
    )

    # Vormen-legenda in header
    lx, ly = 980, 24
    c.setFillColor(_hex("#334155"))
    c.setFont("Helvetica-Bold", 5.5)
    c.drawString(tx(lx), ty(38), "VORMEN & PIJLEN:")

    # 1. Start/Eind
    c.setFillColor(_hex("#E0E7FF"))
    c.setStrokeColor(_hex("#3730A3"))
    c.roundRect(tx(lx + 120), ty(ly + 24), 64 * scale, 22 * scale, 5, stroke=1, fill=1)
    c.setFillColor(_hex("#1F2A33"))
    c.setFont("Helvetica-Bold", 4.6)
    c.drawCentredString(tx(lx + 152), ty(ly + 16), "Start/Eind")

    # 2. Activiteit
    c.setFillColor(colors.white)
    c.setStrokeColor(_hex("#1F2A33"))
    c.roundRect(tx(lx + 196), ty(ly + 24), 68 * scale, 22 * scale, 2, stroke=1, fill=1)
    c.setFillColor(_hex("#1F2A33"))
    c.drawCentredString(tx(lx + 230), ty(ly + 16), "Activiteit")

    # 3. Beslissing
    c.setFillColor(_hex("#F5F3FF"))
    c.setStrokeColor(_hex("#6D28D9"))
    p = c.beginPath()
    p.moveTo(tx(lx + 314), ty(ly))
    p.lineTo(tx(lx + 354), ty(ly + 13))
    p.lineTo(tx(lx + 314), ty(ly + 26))
    p.lineTo(tx(lx + 274), ty(ly + 13))
    p.close()
    c.drawPath(p, stroke=1, fill=1)
    c.setFillColor(_hex("#1F2A33"))
    c.drawCentredString(tx(lx + 314), ty(ly + 16), "Beslissing")

    # 4. Wachtrij
    c.setFillColor(_hex("#EFF6FF"))
    c.setStrokeColor(_hex("#1D4ED8"))
    c.roundRect(tx(lx + 368), ty(ly + 23), 64 * scale, 20 * scale, 3, stroke=1, fill=1)
    c.ellipse(tx(lx + 368), ty(ly + 7), tx(lx + 432), ty(ly + 1), stroke=1, fill=1)
    c.setFillColor(_hex("#1F2A33"))
    c.drawCentredString(tx(lx + 400), ty(ly + 17), "Wachtrij")

    # 5. Voorraad
    c.setFillColor(_hex("#E0F2FE"))
    c.setStrokeColor(_hex("#0369A1"))
    p = c.beginPath()
    p.moveTo(tx(lx + 478), ty(ly))
    p.lineTo(tx(lx + 510), ty(ly + 25))
    p.lineTo(tx(lx + 446), ty(ly + 25))
    p.close()
    c.drawPath(p, stroke=1, fill=1)
    c.setFillColor(_hex("#1F2A33"))
    c.drawCentredString(tx(lx + 478), ty(ly + 21), "Voorr.")

    # 6. Papier
    c.setFillColor(_hex("#F8FAFC"))
    c.setStrokeColor(_hex("#475569"))
    c.rect(tx(lx + 524), ty(ly + 23), 62 * scale, 21 * scale, stroke=1, fill=1)
    c.setFillColor(_hex("#1F2A33"))
    c.drawCentredString(tx(lx + 555), ty(ly + 16), "Papier")

    # Tweede rij legenda: pijlen + spoedlijn
    ly2 = 66
    c.setStrokeColor(_hex("#1B4965"))
    c.setLineWidth(1.3)
    c.line(tx(lx), ty(ly2 + 10), tx(lx + 48), ty(ly2 + 10))
    _draw_arrowhead(c, (tx(lx), ty(ly2 + 10)), (tx(lx + 52), ty(ly2 + 10)), _hex("#1B4965"), size=4.2)
    c.setFillColor(_hex("#1B4965"))
    c.setFont("Helvetica-Bold", 5.0)
    c.drawString(tx(lx + 59), ty(ly2 + 13), "Productstroom")

    c.setStrokeColor(_hex("#6D28D9"))
    c.setDash(4, 2.5)
    c.setLineWidth(1.1)
    c.line(tx(lx + 165), ty(ly2 + 10), tx(lx + 213), ty(ly2 + 10))
    c.setDash()
    _draw_arrowhead(c, (tx(lx + 165), ty(ly2 + 10)), (tx(lx + 217), ty(ly2 + 10)), _hex("#6D28D9"), size=4.2)
    c.setFillColor(_hex("#6D28D9"))
    c.drawString(tx(lx + 224), ty(ly2 + 13), "Informatiestroom")

    c.setStrokeColor(_hex("#DC2626"))
    c.setLineWidth(1.45)
    c.line(tx(lx + 345), ty(ly2 + 10), tx(lx + 393), ty(ly2 + 10))
    _draw_arrowhead(c, (tx(lx + 345), ty(ly2 + 10)), (tx(lx + 397), ty(ly2 + 10)), _hex("#DC2626"), size=4.4)
    c.setFillColor(_hex("#DC2626"))
    c.drawString(tx(lx + 404), ty(ly2 + 13), "Spoedlijn [D]")

    _draw_pill_pdf(c, tx(lx + 510), ty(ly2 + 1), "H1-H9", "#1E3A8A")
    c.setFillColor(_hex("#334155"))
    c.setFont("Helvetica", 5.0)
    c.drawString(tx(lx + 562), ty(ly2 + 13), "Huisregel")
    _draw_pill_pdf(c, tx(lx + 635), ty(ly2 + 1), "A-H", "#BE185D")
    c.setFillColor(_hex("#334155"))
    c.drawString(tx(lx + 676), ty(ly2 + 13), "Wat-als")

    # Samenvattingskader rechtsboven
    c.setFillColor(_hex("#F8FAFC"))
    c.setStrokeColor(_hex("#CBD5E1"))
    c.setLineWidth(0.6)
    c.roundRect(tx(1860), ty(98), 585 * scale, 78 * scale, 4, stroke=1, fill=1)
    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 5.2)
    c.drawString(tx(1874), ty(39), "4 TERUGWEGEN & EXPRESS-STROOK:")
    c.setFont("Helvetica", 4.9)
    c.setFillColor(_hex("#334155"))
    c.drawString(tx(1874), ty(56), "T1 Product -> Klant (+ stenen retour R11)  ·  T2 Getekend papier -> Vak Geleverd/Facturatie")
    c.drawString(tx(1874), ty(73), "T3 Statusvraag via Verkoop & Planning (H9)  ·  T4 Herstelbon na afkeur -> Vak In (H3)")
    c.setFillColor(_hex("#3730A3"))
    c.setFont("Helvetica-Bold", 4.8)
    c.drawString(tx(1874), ty(89), "Rechts: Express-route [G] witte bijzettafels uit voorraad -> direct Verzendvak")

    # Zones
    for z in fd.ZONES:
        c.saveState()
        c.setFillColor(_hex(str(z["fill"])))
        c.setStrokeColor(_hex(str(z["stroke"])))
        c.setLineWidth(0.8)
        c.roundRect(tx(float(z["x"])), ty(float(z["y"]) + float(z["h"])), float(z["w"]) * scale, float(z["h"]) * scale, 6, stroke=1, fill=1)
        c.setFillColor(_hex(str(z["title_color"])))
        c.setFont("Helvetica-Bold", 5.8)
        c.drawString(tx(float(z["x"]) + 16), ty(float(z["y"]) + 18), str(z["title"]))
        c.restoreState()

    # Express-strook rechts
    c.saveState()
    c.setFillColor(_hex("#EEF2FF"))
    c.setStrokeColor(_hex("#818CF8"))
    c.setDash(3, 2)
    c.setLineWidth(0.8)
    c.roundRect(tx(2352), ty(1462), 112 * scale, 1338 * scale, 6, stroke=1, fill=1)
    c.setDash()
    c.setFillColor(_hex("#3730A3"))
    c.setFont("Helvetica-Bold", 5.2)
    c.drawCentredString(tx(2408), ty(152), "EXPRESS")
    c.drawCentredString(tx(2408), ty(167), "VOORRAAD [G]")
    c.restoreState()

    # Wat-als leeswijzer rechtsonder
    c.saveState()
    c.setFillColor(colors.white)
    c.setStrokeColor(_hex("#CBD5E1"))
    c.setLineWidth(0.8)
    c.roundRect(tx(1784), ty(1712), 680 * scale, 220 * scale, 6, stroke=1, fill=1)
    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 6.2)
    c.drawString(tx(1804), ty(1520), "WAT-ALS UITZONDERINGEN (A t/m H) - SNELWIJZER VOOR LEGO-SIMULATIE")
    wat_als_items = [
        ("A", "Klant accepteert levertijd niet -> 'W', kaart terug (H1, R9)"),
        ("B", "1 van 3 tafels afgekeurd -> Afvalvak + Herstelbon Vak In + wacht in Verzendvak (H3, H7)"),
        ("C", "Hout raakt op -> Zagerij wacht; Inkoop bestelt 20 bij <=4 en haalt bij klok-2 (H8, R6)"),
        ("D", "Spoedorder -> klok-5, direct Planning, vooraan Zaagrij, ketel mag <3 (H1, H2, H4, H6)"),
        ("E", "Maar 2 orders zelfde kleur -> probeer andere kleur of wacht 3 min in ketelrij (H6)"),
        ("F", "Einde ronde, 2 orders op stapel -> blijven liggen bij klok 0 -> 25% boete (H2, R9)"),
        ("G", "Witte bijzettafels uit voorraad -> 'V'+klok, sla fabriek over -> Verzendvak (H5)"),
        ("H", "Klant vraagt status -> 1x via Verkoop naar Planning op de vloer (H9, R9)"),
    ]
    for idx, (code, desc) in enumerate(wat_als_items):
        ry = 1544 + idx * 20
        is_sel = highlight_wat_als == code
        c.setFillColor(_hex("#BE185D" if is_sel else "#1E293B"))
        c.roundRect(tx(1804), ty(ry + 4), 20 * scale, 15 * scale, 2, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 5.0)
        c.drawCentredString(tx(1814), ty(ry), code)
        c.setFillColor(_hex("#831843" if is_sel else "#334155"))
        c.setFont("Helvetica-Bold" if is_sel else "Helvetica", 5.0)
        c.drawString(tx(1832), ty(ry), desc)
    c.restoreState()

    # Edges (inactieve eerst, actieve erboven)
    ordered_edges = sorted(fd.EDGES, key=lambda e: 1 if ((not is_hl) or (e.id in hl_edges)) else 0)
    for e in ordered_edges:
        active = (not is_hl) or (e.id in hl_edges)
        alpha = 1.0 if active else 0.38
        if is_hl and active:
            col = _hex("#BE185D")
            lw = 1.7
        elif e.id in SPOED_EDGES:
            col = _hex("#DC2626")
            lw = 1.45
        elif e.flow_type == "product":
            col = _hex("#1B4965")
            lw = 1.25
        else:
            col = _hex("#6D28D9")
            lw = 1.05

        c.saveState()
        c.setStrokeColor(col)
        c.setStrokeAlpha(alpha)
        c.setFillAlpha(alpha)
        c.setLineWidth(lw)
        if e.flow_type == "informatie":
            c.setDash(4.0, 2.5)
        path = c.beginPath()
        pts_pdf = [(tx(px), ty(py)) for px, py in e.points]
        path.moveTo(*pts_pdf[0])
        for px, py in pts_pdf[1:]:
            path.lineTo(px, py)
        c.drawPath(path, stroke=1, fill=0)
        c.setDash()
        _draw_arrowhead(c, pts_pdf[-2], pts_pdf[-1], col, size=4.6 if active else 3.8)
        c.restoreState()

    # Nodes (inactieve eerst, actieve erboven)
    ordered_nodes = sorted(fd.NODES, key=lambda n: 1 if ((not is_hl) or (n.id in hl_nodes)) else 0)
    for n in ordered_nodes:
        active = (not is_hl) or (n.id in hl_nodes)
        alpha = 1.0 if active else 0.60
        if show_role_colors:
            rc = fd.ROLE_COLORS.get(n.role, fd.ROLE_COLORS["Systeem"])
            fill_hex, stroke_hex = rc["fill"], rc["stroke"]
        else:
            fill_hex, stroke_hex = "#FFFFFF", "#1F2A33"
        if is_hl and active:
            stroke_hex = "#BE185D"
        sw = 1.8 if (is_hl and active) else 0.9

        c.saveState()
        c.setFillAlpha(alpha)
        c.setStrokeAlpha(alpha)
        _draw_shape_pdf(c, n, tx, ty, scale, fill_hex, stroke_hex, sw)

        # Tekst in node
        lines = n.label.split("\n")
        fs = 4.9 if n.shape in ("decision", "stock") else 5.2
        lh = fs + 1.2
        center_y_canvas = n.y + n.h * (0.66 if n.shape == "stock" else (0.55 if n.shape == "queue" else 0.50))
        total_h = (len(lines) - 1) * lh
        top_pt_y = ty(center_y_canvas) + total_h / 2.0 - fs * 0.35
        c.setFillColor(_hex("#111827"))
        c.setFont("Helvetica-Bold", fs)
        for idx, line in enumerate(lines):
            c.drawCentredString(tx(n.x + n.w / 2.0), top_pt_y - idx * lh, line)

        # Rol-tag
        if n.shape != "decision":
            rc = fd.ROLE_COLORS.get(n.role, fd.ROLE_COLORS["Systeem"])
            c.setFont("Helvetica-Bold", 4.2)
            rw = max(21.0, c.stringWidth(n.role, "Helvetica-Bold", 4.2) + 5.0)
            c.setFillColor(_hex(rc["badge"]))
            c.setStrokeColor(colors.white)
            c.setLineWidth(0.5)
            c.roundRect(tx(n.x + 6), ty(n.y + 8), rw, 7.2, 2, stroke=1, fill=1)
            c.setFillColor(colors.white)
            c.drawCentredString(tx(n.x + 6) + rw / 2.0, ty(n.y + 8) + 2.1, n.role)

        # Beslisser onderaan beslisruit
        if n.shape == "decision" and n.decider:
            dec_lbl = f"Beslist: {n.decider}"
            c.setFont("Helvetica-Bold", 4.2)
            dw = max(40.0, c.stringWidth(dec_lbl, "Helvetica-Bold", 4.2) + 6.0)
            c.setFillColor(_hex("#EDE9FE"))
            c.setStrokeColor(_hex("#7C3AED"))
            c.setLineWidth(0.5)
            c.roundRect(tx(n.x + n.w / 2.0) - dw / 2.0, ty(n.y + n.h + 11), dw, 7.2, 2, stroke=1, fill=1)
            c.setFillColor(_hex("#4C1D95"))
            c.drawCentredString(tx(n.x + n.w / 2.0), ty(n.y + n.h + 11) + 2.1, dec_lbl)

        # Huisregel + Randvoorwaarde + Wat-als badges
        bx_pt = tx(n.x + n.w - 4)
        if n.huisregels:
            h_txt = ",".join(n.huisregels)
            c.setFont("Helvetica-Bold", 4.5)
            bw = max(12.0, c.stringWidth(h_txt, "Helvetica-Bold", 4.5) + 5.5)
            _draw_pill_pdf(c, bx_pt - bw, ty(n.y - 8), h_txt, "#1E3A8A", font_size=4.5)
            bx_pt -= bw + 2.0
        if show_randvoorwaarden and n.randvoorwaarden:
            r_txt = ",".join(n.randvoorwaarden)
            c.setFont("Helvetica-Bold", 4.4)
            rw = max(12.0, c.stringWidth(r_txt, "Helvetica-Bold", 4.4) + 5.5)
            _draw_pill_pdf(c, bx_pt - rw, ty(n.y - 8), r_txt, "#475569", font_size=4.4)

        if n.wat_als:
            wa_txt = ",".join(n.wat_als)
            _draw_pill_pdf(c, tx(n.x + 4), ty(n.y + n.h - 10), wa_txt, "#BE185D", font_size=4.5)

        if n.id == "stock_grondstof":
            for ci, (kl_lbl, bg_c, fg_c, brd_c) in enumerate(
                [("W", "#FFFFFF", "#0F172A", "#475569"), ("B", "#2563EB", "#FFFFFF", "#1D4ED8"), ("G", "#334155", "#FFFFFF", "#1E293B")]
            ):
                kx = tx(n.x + n.w / 2 - 32 + ci * 22)
                ky_top = ty(n.y + n.h - 10)
                c.setFillColor(_hex(bg_c))
                c.setStrokeColor(_hex(brd_c))
                c.setLineWidth(0.6)
                c.roundRect(kx, ky_top - 7.5, 9.2, 7.5, 1.5, stroke=1, fill=1)
                c.setFillColor(_hex(fg_c))
                c.setFont("Helvetica-Bold", 4.4)
                c.drawCentredString(kx + 4.6, ky_top - 5.4, kl_lbl)

        c.restoreState()

    # Edge labels bovenop (inactieve eerst, actieve erboven)
    for e in ordered_edges:
        active = (not is_hl) or (e.id in hl_edges)
        alpha = 1.0 if active else 0.55
        lx, ly = e.label_pos
        c.saveState()
        c.setFillAlpha(alpha)
        c.setStrokeAlpha(alpha)
        c.setFont("Helvetica-Bold", 4.5)
        lw = max(16.0, c.stringWidth(e.label, "Helvetica-Bold", 4.5) + 6.0)
        lh = 8.4
        if is_hl and active:
            bg, st, fg = "#FDF2F8", "#BE185D", "#831843"
        elif e.id in SPOED_EDGES:
            bg, st, fg = "#FEF2F2", "#DC2626", "#B91C1C"
        elif e.flow_type == "product":
            bg, st, fg = "#FFFFFF", "#CBD5E1", "#0F172A"
        else:
            bg, st, fg = "#FFFFFF", "#DDD6FE", "#5B21B6"
        c.setFillColor(_hex(bg))
        c.setStrokeColor(_hex(st))
        c.setLineWidth(0.5)
        c.roundRect(tx(lx) - lw / 2.0, ty(ly) - lh / 2.0, lw, lh, 2.0, stroke=1, fill=1)
        c.setFillColor(_hex(fg))
        c.drawCentredString(tx(lx), ty(ly) - 1.5, e.label)
        c.restoreState()

    c.showPage()

    # ------------------------------------------------------------------
    # PAGINA 2: LEESWIJZER VOOR DOCENT & LEGO-SIMULATIE (A-H, H1-H9, T1-T4)
    # ------------------------------------------------------------------
    c.setFillColor(_hex("#F8FAFC"))
    c.rect(0, 0, page_w, page_h, stroke=0, fill=1)

    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 16)
    c.drawString(30, page_h - 38, "Opdracht 1 · Leeswijzer: Wat-als (A-H), Huisregels (H1-H9) & Vier Terugwegen")
    c.setFillColor(_hex("#475569"))
    c.setFont("Helvetica", 9.5)
    c.drawString(30, page_h - 54, "Gebaseerd op brightspace_tafelfabriek_naslag.pdf (Fabriek F1) · Gebruik deze pagina bij de wat-als vragen tijdens de LEGO-simulatie.")

    # Linkerkolom: Wat-als A-H
    col1_x = 30
    col1_w = 555
    y_cur = page_h - 80
    c.setFillColor(_hex("#2B4C8C"))
    c.setFont("Helvetica-Bold", 11.5)
    c.drawString(col1_x, y_cur, "1. Wat-als uitzonderingen (A t/m H)")
    y_cur -= 14

    for code, info in fd.WAT_ALS.items():
        lines = _wrap_text(str(info["samenvatting"]), "Helvetica", 8.2, col1_w - 46, c)
        box_h = 22 + len(lines) * 10.5
        c.setFillColor(colors.white)
        c.setStrokeColor(_hex("#CBD5E1"))
        c.setLineWidth(0.7)
        c.roundRect(col1_x, y_cur - box_h, col1_w, box_h, 5, stroke=1, fill=1)

        c.setFillColor(_hex("#BE185D"))
        c.roundRect(col1_x + 8, y_cur - 22, 22, 15, 3, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 9.5)
        c.drawCentredString(col1_x + 19, y_cur - 18, code)

        c.setFillColor(_hex("#0F172A"))
        c.setFont("Helvetica-Bold", 9.0)
        reg_str = ", ".join(info["regels"])
        clean_title = str(info["titel"]).split(" · ", 1)[-1]
        c.drawString(col1_x + 36, y_cur - 17, f"{clean_title}  [{reg_str}]")

        c.setFillColor(_hex("#334155"))
        c.setFont("Helvetica", 8.2)
        for li, line in enumerate(lines):
            c.drawString(col1_x + 36, y_cur - 30 - li * 10.5, line)

        y_cur -= box_h + 7

    # Rechterkolom: Huisregels H1-H9 + 4 Terugwegen
    col2_x = 605
    col2_w = 555
    y_cur = page_h - 80
    c.setFillColor(_hex("#1E3A8A"))
    c.setFont("Helvetica-Bold", 11.5)
    c.drawString(col2_x, y_cur, "2. Huisregels (H1 t/m H9)")
    y_cur -= 14

    for code, info in fd.HUISREGELS.items():
        lines = _wrap_text(info["tekst"], "Helvetica", 7.8, col2_w - 48, c)
        box_h = 20 + len(lines) * 9.8
        c.setFillColor(colors.white)
        c.setStrokeColor(_hex("#CBD5E1"))
        c.setLineWidth(0.7)
        c.roundRect(col2_x, y_cur - box_h, col2_w, box_h, 5, stroke=1, fill=1)

        c.setFillColor(_hex("#1E3A8A"))
        c.roundRect(col2_x + 8, y_cur - 20, 24, 14, 3, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 8.5)
        c.drawCentredString(col2_x + 20, y_cur - 16, code)

        c.setFillColor(_hex("#0F172A"))
        c.setFont("Helvetica-Bold", 8.6)
        c.drawString(col2_x + 38, y_cur - 16, f"{info['titel']} ({info['rol']})")

        c.setFillColor(_hex("#334155"))
        c.setFont("Helvetica", 7.8)
        for li, line in enumerate(lines):
            c.drawString(col2_x + 38, y_cur - 27 - li * 9.8, line)

        y_cur -= box_h + 5

    # 4 Terugwegen rechtsonder
    y_cur -= 8
    c.setFillColor(_hex("#3730A3"))
    c.setFont("Helvetica-Bold", 11.5)
    c.drawString(col2_x, y_cur, "3. De vier terugwegen")
    y_cur -= 14

    for code, info in fd.TERUGWEGEN.items():
        lines = _wrap_text(str(info["beschrijving"]), "Helvetica", 7.8, col2_w - 48, c)
        box_h = 19 + len(lines) * 9.8
        c.setFillColor(colors.white)
        c.setStrokeColor(_hex("#C7D2FE"))
        c.setLineWidth(0.8)
        c.roundRect(col2_x, y_cur - box_h, col2_w, box_h, 5, stroke=1, fill=1)

        c.setFillColor(_hex("#3730A3"))
        c.roundRect(col2_x + 8, y_cur - 19, 24, 13, 3, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 8.2)
        c.drawCentredString(col2_x + 20, y_cur - 15.5, code)

        c.setFillColor(_hex("#0F172A"))
        c.setFont("Helvetica-Bold", 8.4)
        c.drawString(col2_x + 38, y_cur - 15.5, str(info["titel"]))

        c.setFillColor(_hex("#334155"))
        c.setFont("Helvetica", 7.8)
        for li, line in enumerate(lines):
            c.drawString(col2_x + 38, y_cur - 26 - li * 9.8, line)

        y_cur -= box_h + 5

    c.showPage()
    c.save()
    return buf.getvalue()


def save_pdf(
    output_path: str,
    highlight_wat_als: Optional[str] = None,
    highlight_terugweg: Optional[str] = None,
    highlight_huisregel: Optional[str] = None,
    show_role_colors: bool = True,
    show_randvoorwaarden: bool = False,
) -> str:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    pdf_bytes = build_pdf_bytes(
        highlight_wat_als=highlight_wat_als,
        highlight_terugweg=highlight_terugweg,
        highlight_huisregel=highlight_huisregel,
        show_role_colors=show_role_colors,
        show_randvoorwaarden=show_randvoorwaarden,
    )
    with open(output_path, "wb") as f:
        f.write(pdf_bytes)
    return output_path


if __name__ == "__main__":
    default_out = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "exports",
        "opdracht1_flowchart_tafelfabriek.pdf",
    )
    out = save_pdf(default_out)
    print(f"PDF geschreven naar: {out}")
