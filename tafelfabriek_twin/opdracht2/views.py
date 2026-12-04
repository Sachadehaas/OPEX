"""SVG-renderers (Swimlane 2A & Voor/Na Mini-Swimlane 2C2) en Plotly-tijdlijnen (2B & 2C) voor Opdracht 2."""

from __future__ import annotations

import html
import json
from typing import Dict, List, Optional

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from opdracht1 import data as fd, svg as fs
from opdracht2 import data as d2


def _esc(text: str) -> str:
    return html.escape(text, quote=True)


def _render_swim_header() -> str:
    parts = [
        f'<rect x="16" y="10" width="{d2.SWIM_W - 32}" height="96" rx="10" '
        f'fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.5"/>',
        '<text x="36" y="40" font-family="Inter, Helvetica, Arial, sans-serif" '
        'font-size="22" font-weight="800" fill="#0F172A">'
        "Opdracht 2A · Swimlane-diagram van De Tafelfabriek (10 rollen &amp; 24 overdrachten)</text>",
        '<text x="36" y="62" font-family="Inter, Helvetica, Arial, sans-serif" '
        'font-size="12.5" font-weight="500" fill="#475569">'
        "Paarse banen = Klant &amp; Kantoor · Blauwe banen = Fabrieksvloer · "
        "Elke pijl die van baan wisselt is een gemarkeerde overdracht (O1 t/m O24) met wat er overgaat</text>",
        '<text x="36" y="84" font-family="Inter, Helvetica, Arial, sans-serif" '
        'font-size="11.5" font-weight="700" fill="#1E3A8A">'
        "Legenda overdrachten:  product  |  orderpapiertje  |  bon (bestelbon / herstelbon)  |  vraag  |  "
        '<tspan fill="#DC2626">spoedlijn [D: H2, H4, H6]</tspan></text>',
    ]

    # Overdracht-type legenda rechts
    lx = 1360
    ly = 24
    types = [
        ("product", "Product (stenen / tafels)", "#1B4965", False),
        ("orderpapiertje", "Orderpapiertje / kaart", "#6D28D9", True),
        ("bon", "Herstelbon / bestelbon", "#DC2626", True),
        ("vraag", "Vraag / belofte / status", "#0369A1", True),
    ]
    for idx, (htype, label, col, dashed) in enumerate(types):
        rx = lx + (idx % 2) * 280
        ry = ly + (idx // 2) * 34
        dash_attr = ' stroke-dasharray="7,4"' if dashed else ""
        parts.append(
            f'<line x1="{rx}" y1="{ry + 12}" x2="{rx + 52}" y2="{ry + 12}" '
            f'stroke="{col}" stroke-width="2.6"{dash_attr}/>'
            f'<rect x="{rx + 58}" y="{ry + 3}" width="24" height="17" rx="8" fill="{col}"/>'
            f'<text x="{rx + 70}" y="{ry + 14.5}" text-anchor="middle" font-family="sans-serif" '
            f'font-size="9" font-weight="800" fill="#FFFFFF">O#</text>'
            f'<text x="{rx + 88}" y="{ry + 15.5}" font-family="sans-serif" font-size="11" '
            f'font-weight="600" fill="#1E293B">{_esc(label)}</text>'
        )

    # Samenvatting rechtsboven
    parts.append(
        '<rect x="1936" y="18" width="510" height="78" rx="8" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1"/>'
        '<text x="1952" y="38" font-family="sans-serif" font-size="11" font-weight="800" fill="#0F172A">'
        'OVERDRACHTEN PER TYPE:</text>'
        '<text x="1952" y="57" font-family="sans-serif" font-size="10.5" fill="#334155">'
        '9x Product (O6, O10-13, O15-17, O19) · 8x Orderpapiertje (O1, O3-5, O7-8, O18, O24)</text>'
        '<text x="1952" y="75" font-family="sans-serif" font-size="10.5" fill="#334155">'
        '1x Bon over baan (O14 Herstelbon) · 6x Vraag/belofte (O2, O9, O20-23)</text>'
    )
    return "\n".join(parts)


SWIM_SPOED_EDGES = {
    "se_ob_spoed_ja",
    "se_spoed_zaag",
    "se_spoed_ketel",
}


_CALM_DIM_EDGES = {
    "se_klant_klopt_nee",
    "se_klant_retour",
    "se_klant_vraag_verkoop",
    "se_verkoop_vraag_plan",
    "se_plan_antw_verkoop",
    "se_verkoop_antw_klant",
}

_CALM_DIM_NODES = {
    "s_klant_vraag",
    "s_verkoop_status",
    "s_plan_zoek",
}


def build_swimlane_svg(
    highlight_handoffs_only: bool = False,
    filter_handoff_type: Optional[str] = None,
    highlight_rule: Optional[str] = None,
    calm_mode: bool = False,
) -> str:
    """Genereer de volledige A3 Swimlane SVG voor Opdracht 2A."""
    is_filter = highlight_handoffs_only or bool(filter_handoff_type) or bool(highlight_rule)
    use_calm = (not is_filter) and calm_mode

    svg_parts = [
        f'<svg id="swimlane-svg" xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {d2.SWIM_W} {d2.SWIM_H}" width="100%" height="100%" '
        f'style="background:#FFFDF9;">',
        """
        <defs>
          <marker id="sw-arrow-product" viewBox="0 0 10 10" refX="8.8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="#1B4965"/>
          </marker>
          <marker id="sw-arrow-orderpapiertje" viewBox="0 0 10 10" refX="8.8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="#6D28D9"/>
          </marker>
          <marker id="sw-arrow-bon" viewBox="0 0 10 10" refX="8.8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="#DC2626"/>
          </marker>
          <marker id="sw-arrow-vraag" viewBox="0 0 10 10" refX="8.8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="#0369A1"/>
          </marker>
          <marker id="sw-arrow-internal" viewBox="0 0 10 10" refX="8.8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
            <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="#475569"/>
          </marker>
          <marker id="sw-arrow-spoed" viewBox="0 0 10 10" refX="8.8" refY="5" markerWidth="7.5" markerHeight="7.5" orient="auto-start-reverse">
            <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="#DC2626"/>
          </marker>
        </defs>
        """,
        _render_swim_header(),
    ]

    # 10 horizontal lanes
    for idx, lane in enumerate(d2.LANES):
        y0 = d2.LANE_Y0 + idx * d2.LANE_H
        svg_parts.append(
            f'<rect x="{d2.LANE_X}" y="{y0}" width="{d2.LANE_W}" height="{d2.LANE_H}" '
            f'fill="{lane["fill"]}" stroke="#CBD5E1" stroke-width="1.2"/>'
            f'<rect x="{d2.LANE_X}" y="{y0}" width="{d2.LANE_LABEL_W}" height="{d2.LANE_H}" '
            f'fill="{lane["label_bg"]}" stroke="#CBD5E1" stroke-width="1.2"/>'
            f'<text x="{d2.LANE_X + d2.LANE_LABEL_W / 2}" y="{y0 + d2.LANE_H / 2 - 4}" '
            f'text-anchor="middle" font-family="Inter, Helvetica, Arial, sans-serif" '
            f'font-size="15" font-weight="800" fill="#0F172A">{_esc(str(lane["role"]))}</text>'
            f'<text x="{d2.LANE_X + d2.LANE_LABEL_W / 2}" y="{y0 + d2.LANE_H / 2 + 16}" '
            f'text-anchor="middle" font-family="sans-serif" font-size="10.5" font-weight="600" '
            f'fill="{lane["stroke"]}">{_esc(str(lane["group"]))}</text>'
        )

    # Edges & bepaal actieve nodes bij filter
    active_edge_ids = set()
    active_node_ids = set()
    for e in d2.SWIM_EDGES:
        match = True
        if highlight_handoffs_only and not e.handoff_id:
            match = False
        if filter_handoff_type and e.handoff_type != filter_handoff_type:
            match = False
        if highlight_rule and (highlight_rule not in e.huisregels):
            match = False
        if match:
            active_edge_ids.add(e.id)
            active_node_ids.add(e.src)
            active_node_ids.add(e.dst)

    if highlight_rule:
        for n in d2.SWIM_NODES:
            if highlight_rule in n.huisregels:
                active_node_ids.add(n.id)

    inactive_edges: List[str] = []
    active_edges: List[str] = []
    inactive_labels: List[str] = []
    active_labels: List[str] = []
    for e in d2.SWIM_EDGES:
        if is_filter:
            active = e.id in active_edge_ids
            edge_opacity = "1.0" if active else "0.38"
            lbl_opacity = "1.0" if active else "0.55"
        elif use_calm and e.id in _CALM_DIM_EDGES:
            active = False
            edge_opacity = "0.38"
            lbl_opacity = "0.55"
        else:
            active = True
            edge_opacity = "1.0"
            lbl_opacity = "1.0"
        is_handoff = bool(e.handoff_id)

        if e.id in SWIM_SPOED_EDGES:
            color = "#DC2626"
            marker = "url(#sw-arrow-spoed)"
            sw = 3.0
        elif is_handoff and e.handoff_type:
            color = d2.HANDOFF_COLORS[e.handoff_type]
            marker = f"url(#sw-arrow-{e.handoff_type})"
            sw = 2.8
        else:
            color = "#475569" if e.flow_type == "product" else "#94A3B8"
            marker = "url(#sw-arrow-internal)"
            sw = 2.0

        dash = ' stroke-dasharray="7,4"' if e.flow_type == "informatie" else ""
        pts_str = " ".join(f"{px},{py}" for px, py in e.points)
        edge_svg = (
            f'<polyline points="{pts_str}" fill="none" stroke="{color}" stroke-width="{sw}"'
            f'{dash} stroke-linejoin="round" marker-end="{marker}" opacity="{edge_opacity}"/>'
        )
        if active:
            active_edges.append(edge_svg)
        else:
            inactive_edges.append(edge_svg)

        lx, ly = e.label_pos
        est_w = max(36.0, len(e.label) * 5.8 + 14.0)
        if e.id in SWIM_SPOED_EDGES:
            bg, border, fg, bw_border = "#FEF2F2", "#DC2626", "#B91C1C", "1.6"
        elif is_handoff and e.handoff_type:
            bg = "#FFFFFF"
            border = d2.HANDOFF_COLORS[e.handoff_type]
            fg = border
            bw_border = "1.6"
        else:
            bg = "#FFFFFF"
            border = "#CBD5E1"
            fg = "#334155"
            bw_border = "0.9"
        lbl_svg = (
            f'<g opacity="{lbl_opacity}">'
            f'<rect x="{lx - est_w / 2:.1f}" y="{ly - 9:.1f}" width="{est_w:.1f}" height="18" '
            f'rx="5" fill="{bg}" stroke="{border}" stroke-width="{bw_border}"/>'
            f'<text x="{lx:.1f}" y="{ly + 3.2:.1f}" text-anchor="middle" '
            f'font-family="Inter, Helvetica, Arial, sans-serif" font-size="9.6" font-weight="700" '
            f'fill="{fg}">{_esc(e.label)}</text>'
            f"</g>"
        )
        if active:
            active_labels.append(lbl_svg)
        else:
            inactive_labels.append(lbl_svg)

    svg_parts.extend(inactive_edges)
    svg_parts.extend(active_edges)

    # Nodes (hergebruik shape renderer van flowchart_svg via adapter-object)
    inactive_nodes: List[str] = []
    active_nodes: List[str] = []
    for n in d2.SWIM_NODES:
        if is_filter:
            active = n.id in active_node_ids
            opacity = "1.0" if active else "0.60"
        elif use_calm and n.id in _CALM_DIM_NODES:
            active = False
            opacity = "0.60"
        else:
            active = True
            opacity = "1.0"
        rc = fd.ROLE_COLORS.get(n.role, fd.ROLE_COLORS["Systeem"])
        fill = rc["fill"]
        stroke = rc["stroke"]
        sw = 2.4 if (is_filter and active) else 1.7

        adapter = fd.FlowNode(
            id=n.id,
            label=n.label,
            shape=n.shape,
            role=n.role,
            x=n.x,
            y=n.y,
            w=n.w,
            h=n.h,
            decider=n.decider,
            huisregels=n.huisregels,
            detail=n.detail,
        )
        payload = {
            "id": n.id,
            "role": n.role,
            "decider": n.decider,
            "huisregels": n.huisregels,
            "randvoorwaarden": [],
            "wat_als": [],
            "detail": n.detail,
        }
        data_attr = _esc(json.dumps(payload, ensure_ascii=False))
        node_parts = [f'<g class="flow-node" data-info="{data_attr}" opacity="{opacity}">']
        node_parts.append(fs._render_shape_svg(adapter, fill, stroke, sw))
        text_cy = n.y + n.h * (0.65 if n.shape == "stock" else (0.55 if n.shape == "queue" else 0.50))
        font_sz = 10.0 if n.shape in ("decision", "stock") else 10.6
        node_parts.append(fs._render_multiline_text(n.label, n.x + n.w / 2.0, text_cy, font_sz, font_sz + 2.0))

        if n.huisregels:
            h_txt = ",".join(n.huisregels)
            bw = max(24.0, len(h_txt) * 6.5 + 10.0)
            node_parts.append(fs._render_badge_pill(n.x + n.w - bw - 3, n.y - 7, h_txt, "#1E3A8A"))

        if n.shape == "decision" and n.decider:
            dec_lbl = f"Beslist: {n.decider}"
            dw = max(78.0, len(dec_lbl) * 5.2 + 12.0)
            node_parts.append(
                f'<rect x="{n.x + n.w / 2 - dw / 2:.1f}" y="{n.y + n.h - 4:.1f}" '
                f'width="{dw:.1f}" height="14" rx="4" fill="#EDE9FE" stroke="#7C3AED" stroke-width="0.9"/>'
                f'<text x="{n.x + n.w / 2:.1f}" y="{n.y + n.h + 6:.1f}" text-anchor="middle" '
                f'font-family="sans-serif" font-size="8.4" font-weight="700" fill="#4C1D95">'
                f'{_esc(dec_lbl)}</text>'
            )

        if n.id == "s_zaag_stock":
            for ci, (kl_lbl, bg_c, fg_c, brd_c) in enumerate(
                [("W", "#FFFFFF", "#0F172A", "#475569"), ("B", "#2563EB", "#FFFFFF", "#1D4ED8"), ("G", "#334155", "#FFFFFF", "#1E293B")]
            ):
                kx = n.x + n.w / 2 - 32 + ci * 22
                ky = n.y + n.h - 10
                node_parts.append(
                    f'<rect x="{kx:.1f}" y="{ky:.1f}" width="19" height="15" rx="3" '
                    f'fill="{bg_c}" stroke="{brd_c}" stroke-width="1.1"/>'
                    f'<text x="{kx + 9.5:.1f}" y="{ky + 10.8:.1f}" text-anchor="middle" '
                    f'font-family="sans-serif" font-size="9" font-weight="800" fill="{fg_c}">{kl_lbl}</text>'
                )

        node_parts.append("</g>")
        node_svg = "\n".join(node_parts)
        if active:
            active_nodes.append(node_svg)
        else:
            inactive_nodes.append(node_svg)

    svg_parts.extend(inactive_nodes)
    svg_parts.extend(active_nodes)
    svg_parts.extend(inactive_labels)
    svg_parts.extend(active_labels)

    # Footerbalk
    svg_parts.append(
        '<rect x="24" y="1704" width="2432" height="34" rx="6" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1"/>'
        '<text x="42" y="1725" font-family="sans-serif" font-size="11.5" font-weight="600" fill="#334155">'
        'Opdracht 2A Check: 10 banen (Klant t/m Verzending) · 24 genummerde overdrachten (O1-O24) met overdrachtstype '
        '(product / orderpapiertje / bon / vraag) · Spoedlijn [D] · Alle huisregels H1 t/m H9 gekoppeld</text>'
    )
    svg_parts.append("</svg>")
    return "\n".join(svg_parts)


def build_rule_change_svg(scenario_id: str) -> str:
    """Genereer een Voor vs. Na Mini-Swimlane SVG voor het gekozen 2C2-scenario."""
    sc = d2.RULE_SCENARIOS[scenario_id]
    w, h = 1120, 440

    def _draw_panel(steps, arrows, x0: float, y0: float, pw: float, title: str, accent: str, bg: str) -> List[str]:
        out = [
            f'<rect x="{x0}" y="{y0}" width="{pw}" height="186" rx="10" fill="{bg}" stroke="{accent}" stroke-width="1.6"/>',
            f'<text x="{x0 + 14}" y="{y0 + 22}" font-family="Inter, sans-serif" font-size="13" font-weight="800" fill="{accent}">{_esc(title)}</text>',
        ]
        roles = []
        for r, _, _ in steps:
            if r not in roles:
                roles.append(r)
        lane_h = min(44.0, 138.0 / max(1, len(roles)))
        role_y = {r: y0 + 34 + idx * lane_h for idx, r in enumerate(roles)}
        for r, ry in role_y.items():
            rc = fd.ROLE_COLORS.get(r, fd.ROLE_COLORS["Systeem"])
            out.append(
                f'<rect x="{x0 + 10}" y="{ry}" width="{pw - 20}" height="{lane_h - 3}" rx="4" '
                f'fill="{rc["fill"]}" fill-opacity="0.55" stroke="#CBD5E1" stroke-width="0.8"/>'
                f'<text x="{x0 + 18}" y="{ry + lane_h / 2 + 2}" font-family="sans-serif" '
                f'font-size="10.5" font-weight="800" fill="{rc["stroke"]}">{_esc(r)}</text>'
            )

        n_steps = len(steps)
        usable_x0 = x0 + 125
        usable_w = pw - 145
        step_w = min(155.0, (usable_w - (n_steps - 1) * 44) / max(1, n_steps))
        gap = (usable_w - n_steps * step_w) / max(1, n_steps - 1) if n_steps > 1 else 0.0
        centers = []
        for idx, (r, lbl, shape) in enumerate(steps):
            sx = usable_x0 + idx * (step_w + gap)
            sy = role_y[r] + 3
            sh = lane_h - 9
            rc = fd.ROLE_COLORS.get(r, fd.ROLE_COLORS["Systeem"])
            rx = "12" if shape == "queue" else "6"
            out.append(
                f'<rect x="{sx:.1f}" y="{sy:.1f}" width="{step_w:.1f}" height="{sh:.1f}" rx="{rx}" '
                f'fill="#FFFFFF" stroke="{rc["stroke"]}" stroke-width="1.6"/>'
            )
            out.append(fs._render_multiline_text(lbl, sx + step_w / 2, sy + sh / 2, 9.5, 11.0))
            centers.append((sx, sy, step_w, sh))

        for s_idx, d_idx, albl, ftype in arrows:
            sx, sy, sw, sh = centers[s_idx]
            dx, dy, dw, dh = centers[d_idx]
            p1 = (sx + sw, sy + sh / 2)
            p2 = (dx, dy + dh / 2)
            mid_x = (p1[0] + p2[0]) / 2
            col = "#1B4965" if ftype == "product" else "#6D28D9"
            dash = ' stroke-dasharray="6,3"' if ftype == "informatie" else ""
            out.append(
                f'<polyline points="{p1[0]:.1f},{p1[1]:.1f} {mid_x:.1f},{p1[1]:.1f} {mid_x:.1f},{p2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" '
                f'fill="none" stroke="{col}" stroke-width="2.1"{dash} marker-end="url(#mini-arrow)"/>'
            )
            ly = min(p1[1], p2[1]) - 6
            lw = max(46.0, len(albl) * 5.2 + 10.0)
            out.append(
                f'<rect x="{mid_x - lw / 2:.1f}" y="{ly - 8:.1f}" width="{lw:.1f}" height="15" rx="3" '
                f'fill="#FFFFFF" stroke="{col}" stroke-width="0.8"/>'
                f'<text x="{mid_x:.1f}" y="{ly + 2.5:.1f}" text-anchor="middle" font-family="sans-serif" '
                f'font-size="8.6" font-weight="700" fill="{col}">{_esc(albl)}</text>'
            )
        return out

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" height="100%" style="background:#FFFFFF;">',
        """<defs>
          <marker id="mini-arrow" viewBox="0 0 10 10" refX="8.8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
            <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="#334155"/>
          </marker>
        </defs>""",
        f'<text x="16" y="24" font-family="Inter, sans-serif" font-size="14" font-weight="800" fill="#0F172A">'
        f'Swimlane-wijziging: {_esc(sc.titel)}</text>',
    ]
    parts.extend(_draw_panel(sc.before_steps, sc.before_arrows, 14, 38, w - 28, f"VOOR (huidige huisregel {sc.huisregel})", "#9D174D", "#FDF2F8"))
    parts.extend(_draw_panel(sc.after_steps, sc.after_arrows, 14, 240, w - 28, f"NA (aangepaste huisregel {sc.huisregel})", "#1E40AF", "#EFF6FF"))
    parts.append("</svg>")
    return "\n".join(parts)


# ----------------------------------------------------------------------
# PLOTLY TIJDLIJNEN (2B & 2C)
# ----------------------------------------------------------------------
def _add_order_bars_to_fig(
    fig: go.Figure,
    order: d2.OrderRecord,
    row: Optional[int] = None,
    show_legend: bool = True,
) -> None:
    steps = d2.build_timeline_steps(order)
    y_labels = [s.stap for s in steps]
    bezig_added = False
    wachten_added = False

    for s in steps:
        color = "#1E40AF" if s.soort == "bezig" else "#BE185D"
        # Op aftellende as [25, 0] loopt balk van begin_klok naar eind_klok
        x0 = s.begin_klok
        x1 = s.eind_klok
        dur = s.duur
        show_leg = False
        if s.soort == "bezig" and not bezig_added and show_legend:
            show_leg = True
            bezig_added = True
        elif s.soort == "wachten" and not wachten_added and show_legend:
            show_leg = True
            wachten_added = True

        hover = (
            f"<b>{s.stap}</b> ({s.rol})<br>"
            f"Type: <b>{s.soort}</b><br>"
            f"Klok: {s.begin_klok} -> {s.eind_klok} ({dur} min)"
            + (f"<br>{s.opmerking}" if s.opmerking else "")
        )
        trace = go.Bar(
            y=[s.stap],
            x=[-dur if dur > 0 else -0.15],
            base=[x0],
            orientation="h",
            name=s.soort,
            legendgroup=s.soort,
            showlegend=show_leg,
            marker=dict(
                color=color,
                opacity=0.94 if dur > 0 else 0.32,
                line=dict(color="#1C242B" if dur > 0 else color, width=0.5),
            ),
            text=f"{dur}m" if dur > 0 else "0m",
            textposition="inside" if dur >= 2 else "outside",
            insidetextanchor="middle",
            hovertemplate=hover + "<extra></extra>",
        )
        if row is not None:
            fig.add_trace(trace, row=row, col=1)
        else:
            fig.add_trace(trace)

    # Verticale lijn voor beloofde klokstand
    vline_kwargs = dict(
        x=order.beloofd,
        line_dash="dash",
        line_color="#1E3A5F",
        line_width=2,
        annotation_text=f"beloofd: klok {order.beloofd}",
        annotation_position="top right",
    )
    if row is not None:
        fig.add_vline(**vline_kwargs, row=row, col=1)
        fig.update_yaxes(categoryorder="array", categoryarray=list(reversed(y_labels)), row=row, col=1)
    else:
        fig.add_vline(**vline_kwargs)
        fig.update_yaxes(categoryorder="array", categoryarray=list(reversed(y_labels)))


def build_timeline_plotly(order: d2.OrderRecord, title: str = "", height: int = 360) -> go.Figure:
    """Bouw een aftellende (25 -> 0) order-tijdlijn exact in de stijl van opdracht2_beschrijving.pdf."""
    fig = go.Figure()
    _add_order_bars_to_fig(fig, order, show_legend=True)

    chart_title = title or f"Order {order.order_id} · {order.aantal}x {order.artikel} ({order.kleur}) — {order.klant}"
    fig.update_layout(
        title=dict(text=chart_title, font=dict(size=14, color="#1C242B")),
        font=dict(family="Plus Jakarta Sans, Helvetica, Arial, sans-serif", color="#1C242B"),
        barmode="overlay",
        height=height,
        margin=dict(l=170, r=24, t=54, b=46),
        plot_bgcolor="#FFFDF9",
        paper_bgcolor="#FFFDF9",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        xaxis=dict(
            title="klokstand (telt af)",
            range=[25.5, -0.5],
            dtick=5,
            gridcolor="#EAE3D9",
            zeroline=True,
            zerolinecolor="#B8AEA0",
        ),
        yaxis=dict(title="", gridcolor="#F2ECE3"),
    )
    return fig


def build_prediction_comparison_plotly(
    orig_order: d2.OrderRecord,
    pred_order: d2.OrderRecord,
    scenario_titel: str,
) -> go.Figure:
    """Vergelijk huidige tijdlijn van Order 1 met de voorspelde nieuwe tijdlijn na wijziging van 1 huisregel."""
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.14,
        subplot_titles=(
            f"Oud · {orig_order.order_id} (geleverd klok {orig_order.geleverd}, beloofd {orig_order.beloofd})",
            f"Voorspeld nieuw · {scenario_titel} (geleverd klok {pred_order.geleverd})",
        ),
    )
    _add_order_bars_to_fig(fig, orig_order, row=1, show_legend=True)
    _add_order_bars_to_fig(fig, pred_order, row=2, show_legend=False)

    fig.update_layout(
        font=dict(family="Plus Jakarta Sans, Helvetica, Arial, sans-serif", color="#1C242B"),
        barmode="overlay",
        height=580,
        margin=dict(l=170, r=24, t=60, b=46),
        plot_bgcolor="#FFFDF9",
        paper_bgcolor="#FFFDF9",
        legend=dict(orientation="h", yanchor="bottom", y=1.05, xanchor="right", x=1.0),
    )
    fig.update_xaxes(range=[25.5, -0.5], dtick=5, gridcolor="#EAE3D9")
    fig.update_xaxes(title_text="klokstand (telt af)", row=2, col=1)
    return fig
