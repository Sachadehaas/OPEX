"""Vierpagina A3 liggende vector-PDF generator voor Opdracht 2 (2A, 2B en 2C)."""

from __future__ import annotations

import io
import os
from typing import List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A3, landscape
from reportlab.pdfgen import canvas

from opdracht1 import data as fd
from opdracht1.pdf import _draw_arrowhead, _draw_pill_pdf, _draw_shape_pdf, _hex, _wrap_text
from opdracht2 import data as d2
from opdracht2.views import SWIM_SPOED_EDGES


def _draw_timeline_vector(
    c: canvas.Canvas,
    order: d2.OrderRecord,
    x: float,
    y_bot: float,
    w: float,
    h: float,
    title: str,
) -> None:
    """Teken een vector-tijdlijn (klok 25 -> 0, groen=bezig, oranje=wachten, beloofd-lijn)."""
    c.saveState()
    c.setFillColor(colors.white)
    c.setStrokeColor(_hex("#CBD5E1"))
    c.setLineWidth(0.8)
    c.roundRect(x, y_bot, w, h, 5, stroke=1, fill=1)

    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(x + 12, y_bot + h - 18, title)

    # Legenda rechtsboven in grafiek
    c.setFillColor(_hex("#1E40AF"))
    c.rect(x + w - 122, y_bot + h - 19, 9, 7, stroke=0, fill=1)
    c.setFillColor(_hex("#334155"))
    c.setFont("Helvetica", 7.2)
    c.drawString(x + w - 110, y_bot + h - 18, "bezig")
    c.setFillColor(_hex("#BE185D"))
    c.rect(x + w - 72, y_bot + h - 19, 9, 7, stroke=0, fill=1)
    c.setFillColor(_hex("#334155"))
    c.drawString(x + w - 60, y_bot + h - 18, "wachten")

    steps = d2.build_timeline_steps(order)
    plot_x = x + 115
    plot_w = w - 135
    plot_y_bot = y_bot + 28
    plot_y_top = y_bot + h - 32
    plot_h = plot_y_top - plot_y_bot

    def kx(klok: float) -> float:
        # 25 links -> 0 rechts
        return plot_x + ((25.0 - klok) / 25.0) * plot_w

    # Verticale gridlines & x-as ticks
    c.setFont("Helvetica", 7.0)
    for tick in [25, 20, 15, 10, 5, 0]:
        tx = kx(tick)
        c.setStrokeColor(_hex("#E2E8F0"))
        c.setLineWidth(0.5)
        c.line(tx, plot_y_bot, tx, plot_y_top)
        c.setFillColor(_hex("#475569"))
        c.drawCentredString(tx, plot_y_bot - 10, str(tick))
    c.setFont("Helvetica-Bold", 7.2)
    c.drawCentredString(plot_x + plot_w / 2.0, plot_y_bot - 21, "klokstand (telt af)")

    # Balken van boven naar onder
    n = len(steps)
    row_h = plot_h / max(1, n)
    bar_h = min(16.0, row_h * 0.62)
    for idx, s in enumerate(steps):
        yc = plot_y_top - (idx + 0.5) * row_h
        c.setStrokeColor(_hex("#F1F5F9"))
        c.setLineWidth(0.4)
        c.line(plot_x, yc, plot_x + plot_w, yc)

        c.setFillColor(_hex("#1E293B"))
        c.setFont("Helvetica", 7.2)
        c.drawRightString(plot_x - 6, yc - 2.5, s.stap)

        bx0 = kx(s.begin_klok)
        bx1 = kx(s.eind_klok)
        bw = max(1.8, bx1 - bx0)
        col = _hex("#1E40AF" if s.soort == "bezig" else "#BE185D")
        c.setFillColor(col)
        c.rect(bx0, yc - bar_h / 2.0, bw, bar_h, stroke=0, fill=1)
        if s.duur > 0:
            c.setFont("Helvetica-Bold", 6.5)
            if bw >= 16:
                c.setFillColor(colors.white)
                c.drawCentredString(bx0 + bw / 2.0, yc - 2.2, f"{s.duur}m")
            else:
                c.setFillColor(_hex("#334155"))
                c.drawString(bx1 + 3, yc - 2.2, f"{s.duur}m")

    # Beloofde klokstand lijn
    bx_bel = kx(order.beloofd)
    c.setStrokeColor(_hex("#0F172A"))
    c.setLineWidth(1.2)
    c.setDash(3, 2)
    c.line(bx_bel, plot_y_bot, bx_bel, plot_y_top + 4)
    c.setDash()
    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 7.2)
    c.drawString(min(plot_x + plot_w - 70, bx_bel + 3), plot_y_top - 4, f"beloofd: klok {order.beloofd}")
    c.restoreState()


def _draw_mini_swimlane_pdf(
    c: canvas.Canvas,
    sc: d2.RuleChangeScenario,
    x: float,
    y_bot: float,
    w: float,
    h: float,
) -> None:
    """Teken Voor vs. Na Mini-Swimlane voor onderdeel 2C2 op pagina 4."""
    c.saveState()
    c.setFillColor(colors.white)
    c.setStrokeColor(_hex("#CBD5E1"))
    c.setLineWidth(0.8)
    c.roundRect(x, y_bot, w, h, 5, stroke=1, fill=1)

    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(x + 14, y_bot + h - 18, f"Swimlane-wijziging: {sc.titel}")

    panel_w = (w - 38) / 2.0
    panel_h = h - 38

    def _panel(steps, arrows, px: float, py: float, title: str, accent: str, bg: str) -> None:
        c.setFillColor(_hex(bg))
        c.setStrokeColor(_hex(accent))
        c.setLineWidth(1.0)
        c.roundRect(px, py, panel_w, panel_h, 4, stroke=1, fill=1)
        c.setFillColor(_hex(accent))
        c.setFont("Helvetica-Bold", 8.8)
        c.drawString(px + 10, py + panel_h - 15, title)

        roles: List[str] = []
        for r, _, _ in steps:
            if r not in roles:
                roles.append(r)
        lh = min(34.0, (panel_h - 30) / max(1, len(roles)))
        ry_top = {r: py + panel_h - 24 - idx * lh for idx, r in enumerate(roles)}
        for r, top in ry_top.items():
            rc = fd.ROLE_COLORS.get(r, fd.ROLE_COLORS["Systeem"])
            c.setFillColor(_hex(rc["fill"]))
            c.setStrokeColor(_hex("#CBD5E1"))
            c.setLineWidth(0.5)
            c.rect(px + 8, top - lh + 3, panel_w - 16, lh - 3, stroke=1, fill=1)
            c.setFillColor(_hex(rc["stroke"]))
            c.setFont("Helvetica-Bold", 7.2)
            c.drawString(px + 12, top - lh / 2.0 - 1, r)

        n_s = len(steps)
        ux0 = px + 84
        uw = panel_w - 98
        sw = min(84.0, (uw - (n_s - 1) * 24) / max(1, n_s))
        gap = (uw - n_s * sw) / max(1, n_s - 1) if n_s > 1 else 0.0
        boxes = []
        for idx, (r, lbl, shape) in enumerate(steps):
            sx = ux0 + idx * (sw + gap)
            top = ry_top[r] - 2
            sh = lh - 7
            sy = top - sh
            rc = fd.ROLE_COLORS.get(r, fd.ROLE_COLORS["Systeem"])
            c.setFillColor(colors.white)
            c.setStrokeColor(_hex(rc["stroke"]))
            c.setLineWidth(0.9)
            c.roundRect(sx, sy, sw, sh, 6 if shape == "queue" else 3, stroke=1, fill=1)
            lines = lbl.split("\n")
            c.setFillColor(_hex("#111827"))
            c.setFont("Helvetica-Bold", 6.2)
            l_h = 7.4
            ty0 = sy + sh / 2.0 + (len(lines) - 1) * l_h / 2.0 - 2.0
            for li, line in enumerate(lines):
                c.drawCentredString(sx + sw / 2.0, ty0 - li * l_h, line)
            boxes.append((sx, sy, sw, sh))

        for s_i, d_i, albl, ftype in arrows:
            sx, sy, bw, bh = boxes[s_i]
            dx, dy, _, dh = boxes[d_i]
            p1 = (sx + bw, sy + bh / 2.0)
            p2 = (dx, dy + dh / 2.0)
            mid_x = (p1[0] + p2[0]) / 2.0
            col = _hex("#1B4965" if ftype == "product" else "#6D28D9")
            c.setStrokeColor(col)
            c.setLineWidth(1.1)
            if ftype == "informatie":
                c.setDash(3, 2)
            p = c.beginPath()
            p.moveTo(*p1)
            p.lineTo(mid_x, p1[1])
            p.lineTo(mid_x, p2[1])
            p.lineTo(*p2)
            c.drawPath(p, stroke=1, fill=0)
            c.setDash()
            _draw_arrowhead(c, (mid_x, p2[1]), p2, col, size=4.0)
            c.setFont("Helvetica-Bold", 5.6)
            lw = max(24.0, c.stringWidth(albl, "Helvetica-Bold", 5.6) + 6)
            ly = max(p1[1], p2[1]) + 4
            c.setFillColor(colors.white)
            c.setStrokeColor(col)
            c.setLineWidth(0.5)
            c.roundRect(mid_x - lw / 2.0, ly - 4, lw, 9, 2, stroke=1, fill=1)
            c.setFillColor(col)
            c.drawCentredString(mid_x, ly - 1.5, albl)

    _panel(sc.before_steps, sc.before_arrows, x + 12, y_bot + 10, f"VOOR (huidige regel {sc.huisregel})", "#9D174D", "#FDF2F8")
    _panel(sc.after_steps, sc.after_arrows, x + 24 + panel_w, y_bot + 10, f"NA (gewijzigde regel {sc.huisregel})", "#1E40AF", "#EFF6FF")
    c.restoreState()


def build_opdracht2_pdf_bytes(
    order1: Optional[d2.OrderRecord] = None,
    order2: Optional[d2.OrderRecord] = None,
    scenario_id: str = "H3_direct",
    ceo_zin: Optional[str] = None,
    voorspelling_tekst: Optional[str] = None,
) -> bytes:
    """Genereer 4-pagina A3 liggende vector-PDF voor Opdracht 2 (2A, 2B, 2C)."""
    presets = list(d2.ORDER_PRESETS.values())
    o1 = order1 or presets[0]
    o2 = order2 or presets[2]
    sc = d2.RULE_SCENARIOS[scenario_id]
    a1 = d2.analyze_order(o1)
    a2 = d2.analyze_order(o2)
    cmp = d2.compare_orders_lanes(o1, o2)
    pred_o1 = sc.predict_order_fn(o1)
    ceo_txt = ceo_zin or str(a1["ceo_zin"])
    voorsp_txt = voorspelling_tekst or sc.voorspelling_fn(o1)

    buf = io.BytesIO()
    page_w, page_h = landscape(A3)  # 1190.55 x 841.89 pt
    c = canvas.Canvas(buf, pagesize=landscape(A3))
    c.setTitle("Opdracht 2 - Swimlane, Rollentabel en Route van een order (Fabriek F1)")
    c.setAuthor("Operational Excellence · Week 3")

    # ------------------------------------------------------------------
    # PAGINA 1: SWIMLANE-DIAGRAM (2A)
    # ------------------------------------------------------------------
    margin = 14.0
    scale = min((page_w - 2 * margin) / d2.SWIM_W, (page_h - 2 * margin) / d2.SWIM_H)
    off_x = (page_w - d2.SWIM_W * scale) / 2.0
    off_y = (page_h - d2.SWIM_H * scale) / 2.0

    def tx(vx: float) -> float:
        return off_x + vx * scale

    def ty(vy: float) -> float:
        return page_h - (off_y + vy * scale)

    c.setFillColor(_hex("#F8FAFC"))
    c.rect(0, 0, page_w, page_h, stroke=0, fill=1)

    # Header
    c.setFillColor(colors.white)
    c.setStrokeColor(_hex("#CBD5E1"))
    c.setLineWidth(0.8)
    c.roundRect(tx(16), ty(106), (d2.SWIM_W - 32) * scale, 96 * scale, 5, stroke=1, fill=1)
    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(tx(36), ty(38), "Opdracht 2A - Swimlane-diagram van De Tafelfabriek (10 rollen & 24 overdrachten)")
    c.setFillColor(_hex("#475569"))
    c.setFont("Helvetica", 6.0)
    c.drawString(tx(36), ty(58), "Paarse banen = Klant & Kantoor · Blauwe banen = Fabrieksvloer · Elke baanwissel is een gemarkeerde overdracht (O1 t/m O24)")
    c.setFillColor(_hex("#1E3A8A"))
    c.setFont("Helvetica-Bold", 5.5)
    c.drawString(tx(36), ty(80), "Overdrachttypen:  product  |  orderpapiertje  |  bon (herstelbon/bestelbon)  |  vraag  |  ROOD = spoedlijn [D: H2, H4, H6]")

    # Legend right in header
    c.setFillColor(_hex("#F8FAFC"))
    c.setStrokeColor(_hex("#CBD5E1"))
    c.roundRect(tx(1936), ty(96), 510 * scale, 78 * scale, 4, stroke=1, fill=1)
    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 5.2)
    c.drawString(tx(1952), ty(36), "OVERDRACHTEN PER TYPE:")
    c.setFont("Helvetica", 4.9)
    c.setFillColor(_hex("#334155"))
    c.drawString(tx(1952), ty(55), "9x Product (O6, O10-13, O15-17, O19) · 8x Orderpapiertje (O1, O3-5, O7-8, O18, O24)")
    c.drawString(tx(1952), ty(73), "1x Bon over baan (O14 Herstelbon) · 6x Vraag/belofte (O2, O9, O20-23)")

    # 10 Lanes
    for idx, lane in enumerate(d2.LANES):
        y0 = d2.LANE_Y0 + idx * d2.LANE_H
        c.setFillColor(_hex(str(lane["fill"])))
        c.setStrokeColor(_hex("#CBD5E1"))
        c.setLineWidth(0.6)
        c.rect(tx(d2.LANE_X), ty(y0 + d2.LANE_H), d2.LANE_W * scale, d2.LANE_H * scale, stroke=1, fill=1)
        c.setFillColor(_hex(str(lane["label_bg"])))
        c.rect(tx(d2.LANE_X), ty(y0 + d2.LANE_H), d2.LANE_LABEL_W * scale, d2.LANE_H * scale, stroke=1, fill=1)
        c.setFillColor(_hex("#0F172A"))
        c.setFont("Helvetica-Bold", 7.2)
        c.drawCentredString(tx(d2.LANE_X + d2.LANE_LABEL_W / 2), ty(y0 + d2.LANE_H / 2 - 4), str(lane["role"]))
        c.setFillColor(_hex(str(lane["stroke"])))
        c.setFont("Helvetica-Bold", 4.9)
        c.drawCentredString(tx(d2.LANE_X + d2.LANE_LABEL_W / 2), ty(y0 + d2.LANE_H / 2 + 16), str(lane["group"]))

    # Swimlane edges
    for e in d2.SWIM_EDGES:
        is_h = bool(e.handoff_id)
        if e.id in SWIM_SPOED_EDGES:
            col = _hex("#DC2626")
            lw = 1.45
        elif is_h and e.handoff_type:
            col = _hex(d2.HANDOFF_COLORS[e.handoff_type])
            lw = 1.35
        else:
            col = _hex("#475569" if e.flow_type == "product" else "#94A3B8")
            lw = 0.9
        c.saveState()
        c.setStrokeColor(col)
        c.setLineWidth(lw)
        if e.flow_type == "informatie":
            c.setDash(3.5, 2.2)
        pts_pdf = [(tx(px), ty(py)) for px, py in e.points]
        p = c.beginPath()
        p.moveTo(*pts_pdf[0])
        for px, py in pts_pdf[1:]:
            p.lineTo(px, py)
        c.drawPath(p, stroke=1, fill=0)
        c.setDash()
        _draw_arrowhead(c, pts_pdf[-2], pts_pdf[-1], col, size=4.2)
        c.restoreState()

    # Swimlane nodes
    for n in d2.SWIM_NODES:
        rc = fd.ROLE_COLORS.get(n.role, fd.ROLE_COLORS["Systeem"])
        adapter = fd.FlowNode(n.id, n.label, n.shape, n.role, n.x, n.y, n.w, n.h, n.decider, n.huisregels)
        _draw_shape_pdf(c, adapter, tx, ty, scale, rc["fill"], rc["stroke"], 0.85)
        lines = n.label.split("\n")
        fs = 4.7 if n.shape in ("decision", "stock") else 5.0
        lh = fs + 1.1
        cy_canv = n.y + n.h * (0.65 if n.shape == "stock" else (0.55 if n.shape == "queue" else 0.50))
        top_y = ty(cy_canv) + (len(lines) - 1) * lh / 2.0 - fs * 0.35
        c.setFillColor(_hex("#111827"))
        c.setFont("Helvetica-Bold", fs)
        for li, line in enumerate(lines):
            c.drawCentredString(tx(n.x + n.w / 2.0), top_y - li * lh, line)
        if n.huisregels:
            h_txt = ",".join(n.huisregels)
            c.setFont("Helvetica-Bold", 4.3)
            bw = max(12.0, c.stringWidth(h_txt, "Helvetica-Bold", 4.3) + 5.0)
            _draw_pill_pdf(c, tx(n.x + n.w - 3) - bw, ty(n.y - 7), h_txt, "#1E3A8A", font_size=4.3)
        if n.shape == "decision" and n.decider:
            dec_lbl = f"Beslist: {n.decider}"
            c.setFont("Helvetica-Bold", 4.0)
            dw = max(36.0, c.stringWidth(dec_lbl, "Helvetica-Bold", 4.0) + 5.0)
            c.setFillColor(_hex("#EDE9FE"))
            c.setStrokeColor(_hex("#7C3AED"))
            c.setLineWidth(0.45)
            c.roundRect(tx(n.x + n.w / 2.0) - dw / 2.0, ty(n.y + n.h + 10), dw, 6.8, 2, stroke=1, fill=1)
            c.setFillColor(_hex("#4C1D95"))
            c.drawCentredString(tx(n.x + n.w / 2.0), ty(n.y + n.h + 10) + 2.0, dec_lbl)

        if n.id == "s_zaag_stock":
            for ci, (kl_lbl, bg_c, fg_c, brd_c) in enumerate(
                [("W", "#FFFFFF", "#0F172A", "#475569"), ("B", "#2563EB", "#FFFFFF", "#1D4ED8"), ("G", "#334155", "#FFFFFF", "#1E293B")]
            ):
                kx = tx(n.x + n.w / 2 - 32 + ci * 22)
                ky_top = ty(n.y + n.h - 10)
                c.setFillColor(_hex(bg_c))
                c.setStrokeColor(_hex(brd_c))
                c.setLineWidth(0.55)
                c.roundRect(kx, ky_top - 7.2, 9.0, 7.2, 1.4, stroke=1, fill=1)
                c.setFillColor(_hex(fg_c))
                c.setFont("Helvetica-Bold", 4.3)
                c.drawCentredString(kx + 4.5, ky_top - 5.2, kl_lbl)

    # Edge labels
    for e in d2.SWIM_EDGES:
        lx, ly = e.label_pos
        is_h = bool(e.handoff_id)
        c.saveState()
        c.setFont("Helvetica-Bold", 4.4)
        lw = max(16.0, c.stringWidth(e.label, "Helvetica-Bold", 4.4) + 6.0)
        lh = 8.4
        if e.id in SWIM_SPOED_EDGES:
            bg, border, fg = "#FEF2F2", "#DC2626", "#B91C1C"
        else:
            bg = "#FFFFFF"
            border = d2.HANDOFF_COLORS[e.handoff_type] if (is_h and e.handoff_type) else "#CBD5E1"
            fg = border if (is_h and e.handoff_type) else "#334155"
        c.setFillColor(_hex(bg))
        c.setStrokeColor(_hex(border))
        c.setLineWidth(0.75 if is_h else 0.45)
        c.roundRect(tx(lx) - lw / 2.0, ty(ly) - lh / 2.0, lw, lh, 2.0, stroke=1, fill=1)
        c.setFillColor(_hex(fg))
        c.drawCentredString(tx(lx), ty(ly) - 1.5, e.label)
        c.restoreState()

    c.showPage()

    # ------------------------------------------------------------------
    # PAGINA 2: ROLLENTABEL (2A) + OVERDRACHT-OVERZICHT
    # ------------------------------------------------------------------
    c.setFillColor(_hex("#F8FAFC"))
    c.rect(0, 0, page_w, page_h, stroke=0, fill=1)
    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 15.5)
    c.drawString(28, page_h - 36, "Opdracht 2A · Rollentabel van De Tafelfabriek (10 rollen) & Overdrachtenoverzicht")
    c.setFillColor(_hex("#475569"))
    c.setFont("Helvetica", 9.0)
    c.drawString(28, page_h - 52, "Elke rol uit het swimlane-diagram met precies wat hij binnenkrijgt, doet, doorgeeft, welke huisregel stuurt en wat je meet.")

    cols = [
        ("Rol", 74),
        ("Krijgt binnen", 206),
        ("Doet", 272),
        ("Geeft door", 232),
        ("Welke huisregel stuurt het", 136),
        ("Wat meet je hier", 214),
    ]
    tbl_x = 28
    y_top = page_h - 72
    hdr_h = 24
    c.setFillColor(_hex("#1E293B"))
    c.rect(tbl_x, y_top - hdr_h, sum(cw for _, cw in cols), hdr_h, stroke=0, fill=1)
    cx_cur = tbl_x
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 8.2)
    for col_name, cw in cols:
        c.drawString(cx_cur + 6, y_top - 15.5, col_name)
        cx_cur += cw

    y_cur = y_top - hdr_h
    for r_idx, row in enumerate(d2.ROLLENTABEL):
        wrapped = [_wrap_text(row[col_name], "Helvetica", 7.6, cw - 12, c) for col_name, cw in cols]
        max_lines = max(len(wlines) for wlines in wrapped)
        row_h = max(36.0, 12 + max_lines * 9.5)
        bg = "#FFFFFF" if r_idx % 2 == 0 else "#F8FAFC"
        c.setFillColor(_hex(bg))
        c.setStrokeColor(_hex("#CBD5E1"))
        c.setLineWidth(0.6)
        c.rect(tbl_x, y_cur - row_h, sum(cw for _, cw in cols), row_h, stroke=1, fill=1)

        cx_cur = tbl_x
        for c_idx, ((col_name, cw), wlines) in enumerate(zip(cols, wrapped)):
            if c_idx == 0:
                rc = fd.ROLE_COLORS.get(row["Rol"], fd.ROLE_COLORS["Systeem"])
                c.setFillColor(_hex(rc["fill"]))
                c.rect(cx_cur + 1, y_cur - row_h + 1, cw - 2, row_h - 2, stroke=0, fill=1)
                c.setFillColor(_hex(rc["stroke"]))
                c.setFont("Helvetica-Bold", 8.4)
            else:
                c.setFillColor(_hex("#1E293B"))
                c.setFont("Helvetica", 7.6)
            for li, line in enumerate(wlines):
                c.drawString(cx_cur + 6, y_cur - 13 - li * 9.5, line)
            c.setStrokeColor(_hex("#E2E8F0"))
            c.line(cx_cur + cw, y_cur - row_h, cx_cur + cw, y_cur)
            cx_cur += cw
        y_cur -= row_h

    # Compact overdrachten-samenvatting onderaan pagina 2
    y_cur -= 14
    c.setFillColor(colors.white)
    c.setStrokeColor(_hex("#CBD5E1"))
    c.roundRect(tbl_x, 26, sum(cw for _, cw in cols), max(72, y_cur - 26), 5, stroke=1, fill=1)
    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 9.5)
    handoffs = [e for e in d2.SWIM_EDGES if e.handoff_id]
    c.drawString(tbl_x + 12, y_cur - 16, f"Alle {len(handoffs)} overdrachten (baanwissels) uit het swimlane-diagram, per type:")
    nmap = d2.get_swim_node_map()
    by_type = {t: [] for t in ("product", "orderpapiertje", "bon", "vraag")}
    for e in handoffs:
        if e.handoff_type:
            by_type[e.handoff_type].append(f"{e.handoff_id} ({nmap[e.src].role}->{nmap[e.dst].role})")
    c.setFont("Helvetica", 7.6)
    c.setFillColor(_hex("#334155"))
    c.drawString(tbl_x + 12, y_cur - 32, f"Product ({len(by_type['product'])}x): " + ", ".join(by_type["product"]))
    c.drawString(tbl_x + 12, y_cur - 46, f"Orderpapiertje ({len(by_type['orderpapiertje'])}x): " + ", ".join(by_type["orderpapiertje"]))
    c.drawString(tbl_x + 12, y_cur - 60, f"Bon ({len(by_type['bon'])}x): " + ", ".join(by_type["bon"]) + f"   |   Vraag/belofte ({len(by_type['vraag'])}x): " + ", ".join(by_type["vraag"]))

    c.showPage()

    # ------------------------------------------------------------------
    # PAGINA 3: ONDERDEEL 2B & 2C1 (TIJDLIJNEN + CEO-ZIN + VERGELIJKING)
    # ------------------------------------------------------------------
    c.setFillColor(_hex("#F8FAFC"))
    c.rect(0, 0, page_w, page_h, stroke=0, fill=1)
    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 15.5)
    c.drawString(28, page_h - 36, "Opdracht 2B & 2C · De route van één te late order (2B) vs. een tweede order (2C)")
    c.setFillColor(_hex("#475569"))
    c.setFont("Helvetica", 9.0)
    c.drawString(28, page_h - 52, "Klok telt af van 25 naar 0 · Duur = begin - eind · In de stap Zagerij zit ook de wachttijd in de zaagwachtrij verwerkt.")

    col_w = 556
    # Linkerkolom: 2B
    _draw_timeline_vector(
        c,
        o1,
        28,
        page_h - 372,
        col_w,
        304,
        f"2B · Order 1 (te laat): {o1.order_id} · {o1.aantal}x {o1.artikel} {o1.kleur} ({o1.klant})",
    )
    c.setFillColor(colors.white)
    c.setStrokeColor(_hex("#CBD5E1"))
    c.roundRect(28, 30, col_w, page_h - 418, 6, stroke=1, fill=1)
    c.setFillColor(_hex("#2B4C8C"))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(42, page_h - 404, "Analyse 2B (antwoorden op de vragen)")
    qa_lines = [
        f"• Totale doorlooptijd: {a1['doorlooptijd']} min (Vrijgave {o1.vrijgave} -> Geleverd {o1.geleverd}; beloofd {o1.beloofd}, dus {a1['te_laat_min']} min te laat).",
        f"• Deel bezig: {a1['bezig_min']} min ({a1['bezig_pct']}% van de stap-som) — incl. zaagwachtrij in stap Zagerij.",
        f"• Deel wachten: {a1['wachten_min']} min ({a1['wachten_pct']}% van de stap-som).",
        f"• Grootste tijdverlies / overdracht: '{a1['grootste_wachtstap']}' ({a1['grootste_wacht_min']} min).",
        f"• Toelichting: {o1.herstel_opmerking}",
    ]
    y_q = page_h - 426
    c.setFont("Helvetica", 8.6)
    c.setFillColor(_hex("#1E293B"))
    for item in qa_lines:
        for wl in _wrap_text(item, "Helvetica", 8.6, col_w - 30, c):
            c.drawString(42, y_q, wl)
            y_q -= 12.5
        y_q -= 4

    # CEO-zin callout
    c.setFillColor(_hex("#FDF2F8"))
    c.setStrokeColor(_hex("#BE185D"))
    c.setLineWidth(1.0)
    c.roundRect(42, 46, col_w - 28, 78, 5, stroke=1, fill=1)
    c.setFillColor(_hex("#831843"))
    c.setFont("Helvetica-Bold", 9.2)
    c.drawString(54, 108, "Eén zin aan de CEO:")
    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 8.8)
    y_ceo = 92
    for wl in _wrap_text(ceo_txt, "Helvetica-Bold", 8.8, col_w - 52, c):
        c.drawString(54, y_ceo, wl)
        y_ceo -= 12.5

    # Rechterkolom: 2C1
    rx = 606
    _draw_timeline_vector(
        c,
        o2,
        rx,
        page_h - 372,
        col_w,
        304,
        f"2C · Order 2 (ander scenario): {o2.order_id} · {o2.aantal}x {o2.artikel} {o2.kleur} ({o2.klant})",
    )
    c.setFillColor(colors.white)
    c.setStrokeColor(_hex("#CBD5E1"))
    c.roundRect(rx, 30, col_w, page_h - 418, 6, stroke=1, fill=1)
    c.setFillColor(_hex("#1E3A8A"))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(rx + 14, page_h - 404, "Vergelijking 2C (banen & overdrachten t.o.v. Order 1)")
    cmp_lines = [
        f"• Order 2 kenmerken: doorlooptijd {a2['doorlooptijd']} min (bezig {a2['bezig_min']} min / {a2['bezig_pct']}%, wachten {a2['wachten_min']} min / {a2['wachten_pct']}%).",
        f"• Actieve banen Order 1 ({len(cmp['order1_banen'])}): {', '.join(cmp['order1_banen'])}.",
        f"• Actieve banen Order 2 ({len(cmp['order2_banen'])}): {', '.join(cmp['order2_banen'])}.",
        f"• Geschat aantal overdrachten: Order 1 = {cmp['order1_overdrachten']} vs. Order 2 = {cmp['order2_overdrachten']}.",
        "• Wat komt erbij bij Order 2: " + "; ".join(cmp["komt_erbij"]) + ".",
        "• Wat valt weg bij Order 2: " + "; ".join(cmp["valt_weg"]) + ".",
        f"• Scenario-noot: {o2.herstel_opmerking}",
    ]
    y_c = page_h - 426
    c.setFont("Helvetica", 8.6)
    c.setFillColor(_hex("#1E293B"))
    for item in cmp_lines:
        for wl in _wrap_text(item, "Helvetica", 8.6, col_w - 30, c):
            c.drawString(rx + 14, y_c, wl)
            y_c -= 12.5
        y_c -= 4

    c.showPage()

    # ------------------------------------------------------------------
    # PAGINA 4: ONDERDEEL 2C2 (HUISREGEL WIJZIGEN + VOORSPELLING + NIEUWE TIJDLIJN)
    # ------------------------------------------------------------------
    c.setFillColor(_hex("#F8FAFC"))
    c.rect(0, 0, page_w, page_h, stroke=0, fill=1)
    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 15.5)
    c.drawString(28, page_h - 36, f"Opdracht 2C · Verander één huisregel ({sc.huisregel}) & voorspel het effect op Order 1")
    c.setFillColor(_hex("#475569"))
    c.setFont("Helvetica", 9.0)
    c.drawString(28, page_h - 52, f"Gekozen wijziging: {sc.titel} · Betrokken banen: {', '.join(sc.betrokken_banen)}")

    # Boven: Voor vs Na Mini-Swimlane
    _draw_mini_swimlane_pdf(c, sc, 28, page_h - 294, page_w - 56, 224)

    # Midden: Voorspelling (voordat je verder rekent)
    c.setFillColor(_hex("#EFF6FF"))
    c.setStrokeColor(_hex("#1D4ED8"))
    c.setLineWidth(1.0)
    c.roundRect(28, page_h - 392, page_w - 56, 84, 5, stroke=1, fill=1)
    c.setFillColor(_hex("#1E3A8A"))
    c.setFont("Helvetica-Bold", 10.0)
    c.drawString(42, page_h - 326, "Voorspelling (opgeschreven voordat we verder rekenden):")
    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica", 8.8)
    yv = page_h - 344
    for wl in _wrap_text(voorsp_txt, "Helvetica", 8.8, page_w - 88, c):
        c.drawString(42, yv, wl)
        yv -= 12.5
    c.setFillColor(_hex("#475569"))
    c.setFont("Helvetica-Bold", 8.0)
    c.drawString(42, page_h - 382, f"Effect op overdrachten: {sc.overdrachten_delta}")

    # Onder: Oud vs Voorspeld nieuw tijdlijnen naast elkaar
    half_w = (page_w - 70) / 2.0
    _draw_timeline_vector(
        c,
        o1,
        28,
        36,
        half_w,
        page_h - 442,
        f"Oud · {o1.order_id} (geleverd klok {o1.geleverd}, doorlooptijd {o1.vrijgave - o1.geleverd} min)",
    )
    _draw_timeline_vector(
        c,
        pred_o1,
        42 + half_w,
        36,
        half_w,
        page_h - 442,
        f"Voorspeld nieuw · {pred_o1.order_id} (geleverd klok {pred_o1.geleverd}, doorlooptijd {pred_o1.vrijgave - pred_o1.geleverd} min)",
    )

    c.showPage()
    c.save()
    return buf.getvalue()


def save_opdracht2_pdf(
    output_path: str,
    order1: Optional[d2.OrderRecord] = None,
    order2: Optional[d2.OrderRecord] = None,
    scenario_id: str = "H3_direct",
    ceo_zin: Optional[str] = None,
    voorspelling_tekst: Optional[str] = None,
) -> str:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    data = build_opdracht2_pdf_bytes(
        order1=order1,
        order2=order2,
        scenario_id=scenario_id,
        ceo_zin=ceo_zin,
        voorspelling_tekst=voorspelling_tekst,
    )
    with open(output_path, "wb") as f:
        f.write(data)
    return output_path


if __name__ == "__main__":
    default_out = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "exports",
        "opdracht2_swimlane_en_route.pdf",
    )
    out = save_opdracht2_pdf(default_out)
    print(f"Opdracht 2 PDF geschreven naar: {out}")
