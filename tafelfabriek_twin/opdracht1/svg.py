"""SVG-renderer en interactieve pan/zoom HTML-viewer voor De Tafelfabriek flowchart."""

from __future__ import annotations

import html
import json
from typing import Dict, Optional, Set, Tuple

from opdracht1 import data as fd


def _esc(text: str) -> str:
    return html.escape(text, quote=True)


MAIN_ROUTE_NODES: Set[str] = {
    "start_klant",
    "doc_klantorder",
    "act_verkoop",
    "dec_accepteert",
    "act_geannuleerd",
    "q_vak_in",
    "act_orderbureau",
    "dec_spoed",
    "q_vak_stapel",
    "dec_drie_stapel",
    "act_planning_sort",
    "dec_witte_bt",
    "q_zaagwachtrij",
    "stock_grondstof",
    "dec_genoeg_hout",
    "dec_andere_kleur",
    "act_zagerij",
    "q_ketelwachtrij",
    "dec_ketel_vol",
    "act_ketel",
    "act_afwerking",
    "dec_afkeur",
    "act_meetbank_goed",
    "dec_voorraadkaart",
    "q_verzendvak",
    "dec_compleet",
    "act_verzending_levert",
    "dec_klopt_levering",
    "act_klant_ontvangt",
    "doc_getekend",
    "end_facturatie",
}

SPOED_EDGES: Set[str] = {
    "e_spoed_ja",
    "e_spoed_plek1",
    "e_spoed_ketel_bypass",
}

MAIN_ROUTE_EDGES: Set[str] = {
    "e_start_doc",
    "e_doc_verkoop",
    "e_verkoop_accept",
    "e_accept_nee",
    "e_accept_ja",
    "e_vakin_orderbureau",
    "e_orderbureau_spoed",
    "e_spoed_nee",
    "e_stapel_drie",
    "e_drie_ja",
    "e_planning_wittebt",
    "e_wittebt_nee",
    "e_zaagwacht_hout",
    "e_grondstof_zagerij",
    "e_hout_ja",
    "e_kleur_nee",
    "e_zagerij_ketelwacht",
    "e_ketelwacht_vol",
    "e_ketel_ja",
    "e_ketel_afwerking",
    "e_afwerking_meetbank",
    "e_afkeur_nee",
    "e_meetbank_voorraad",
    "e_voorraad_nee",
    "e_verzendvak_compleet",
    "e_compleet_ja",
    "e_lever_klopt",
    "e_klopt_ja",
    "e_klant_getekend",
    "e_getekend_eind",
} | SPOED_EDGES


def compute_highlight_sets(
    highlight_wat_als: Optional[str] = None,
    highlight_terugweg: Optional[str] = None,
    highlight_huisregel: Optional[str] = None,
) -> Tuple[bool, Set[str], Set[str]]:
    """Geef (is_active, active_nodes, active_edges) terug op basis van de gekozen filter."""
    if highlight_wat_als and highlight_wat_als in fd.WAT_ALS:
        info = fd.WAT_ALS[highlight_wat_als]
        return True, set(info["nodes"]), set(info["edges"])

    if highlight_terugweg and highlight_terugweg in fd.TERUGWEGEN:
        info = fd.TERUGWEGEN[highlight_terugweg]
        return True, set(info["nodes"]), set(info["edges"])

    if highlight_huisregel and highlight_huisregel in fd.HUISREGELS:
        n_ids = {n.id for n in fd.NODES if highlight_huisregel in n.huisregels}
        e_ids = {e.id for e in fd.EDGES if highlight_huisregel in e.huisregels}
        for e in fd.EDGES:
            if e.id in e_ids:
                n_ids.add(e.src)
                n_ids.add(e.dst)
        return True, n_ids, e_ids

    return False, set(), set()


def _node_colors(node: fd.FlowNode, show_role_colors: bool) -> Tuple[str, str]:
    if show_role_colors:
        rc = fd.ROLE_COLORS.get(node.role, fd.ROLE_COLORS["Systeem"])
        return rc["fill"], rc["stroke"]
    # Neutrale kleuren per vormtype
    shape_map = {
        "start_end": ("#E0E7FF", "#3730A3"),
        "activity": ("#FFFFFF", "#1F2A33"),
        "decision": ("#F5F3FF", "#6D28D9"),
        "queue": ("#EFF6FF", "#1D4ED8"),
        "stock": ("#E0F2FE", "#0369A1"),
        "document": ("#F8FAFC", "#475569"),
    }
    return shape_map.get(node.shape, ("#FFFFFF", "#1F2A33"))


def _render_shape_svg(
    node: fd.FlowNode,
    fill: str,
    stroke: str,
    stroke_width: float,
) -> str:
    x, y, w, h = node.x, node.y, node.w, node.h
    cx = x + w / 2.0
    cy = y + h / 2.0

    if node.shape == "start_end":
        rx = min(h / 2.0, 28.0)
        return (
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" ry="{rx}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width}"/>'
        )

    if node.shape == "activity":
        return (
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" ry="7" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width}"/>'
        )

    if node.shape == "decision":
        pts = f"{cx},{y} {x + w},{cy} {cx},{y + h} {x},{cy}"
        return (
            f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="{stroke_width}" stroke-linejoin="round"/>'
        )

    if node.shape == "queue":
        ry = 10.0
        rx = w / 2.0
        body = (
            f"M {x},{y + ry} "
            f"L {x},{y + h - ry} "
            f"A {rx},{ry} 0 0 0 {x + w},{y + h - ry} "
            f"L {x + w},{y + ry} Z"
        )
        return (
            f'<path d="{body}" fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width}"/>'
            f'<ellipse cx="{cx}" cy="{y + ry}" rx="{rx}" ry="{ry}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width}"/>'
        )

    if node.shape == "stock":
        pts = f"{cx},{y} {x + w},{y + h} {x},{y + h}"
        return (
            f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="{stroke_width}" stroke-linejoin="round"/>'
        )

    # document (rechthoek met golvende onderkant)
    wave_h = 8.0
    y_bot = y + h - wave_h
    d = (
        f"M {x},{y} "
        f"L {x + w},{y} "
        f"L {x + w},{y_bot} "
        f"C {x + w * 0.72},{y + h + 5} {x + w * 0.56},{y_bot - 6} {cx},{y_bot} "
        f"C {x + w * 0.44},{y_bot + 6} {x + w * 0.25},{y + h - 1} {x},{y_bot + 3} Z"
    )
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width}"/>'


def _render_multiline_text(
    text: str,
    cx: float,
    cy: float,
    font_size: float = 11.5,
    line_height: float = 13.5,
    color: str = "#111827",
    font_weight: str = "600",
) -> str:
    lines = text.split("\n")
    total_h = (len(lines) - 1) * line_height
    start_y = cy - total_h / 2.0 + font_size * 0.35
    tspans = []
    for idx, line in enumerate(lines):
        ly = start_y + idx * line_height
        tspans.append(
            f'<tspan x="{cx:.1f}" y="{ly:.1f}">{_esc(line)}</tspan>'
        )
    return (
        f'<text text-anchor="middle" font-family="Inter, Helvetica, Arial, sans-serif" '
        f'font-size="{font_size}" font-weight="{font_weight}" fill="{color}">'
        + "".join(tspans)
        + "</text>"
    )


def _render_badge_pill(
    x: float,
    y: float,
    text: str,
    bg: str,
    fg: str = "#FFFFFF",
) -> str:
    pad_x = 5.5
    est_w = max(22.0, len(text) * 6.5 + pad_x * 2)
    h = 16.0
    return (
        f'<g class="rule-badge">'
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{est_w:.1f}" height="{h}" rx="8" '
        f'fill="{bg}" stroke="#FFFFFF" stroke-width="1.2"/>'
        f'<text x="{x + est_w / 2:.1f}" y="{y + 11.6:.1f}" text-anchor="middle" '
        f'font-family="Inter, Helvetica, Arial, sans-serif" font-size="9.5" '
        f'font-weight="700" fill="{fg}">{_esc(text)}</text>'
        f"</g>"
    )


def _render_header_and_legend() -> str:
    parts = [
        f'<rect x="16" y="10" width="{fd.CANVAS_W - 32}" height="100" rx="10" '
        f'fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.5"/>',
        '<text x="36" y="42" font-family="Inter, Helvetica, Arial, sans-serif" '
        'font-size="22" font-weight="800" fill="#0F172A">'
        "De Tafelfabriek (Fabriek F1) — Volledige Flowchart (Opdracht 1)</text>",
        '<text x="36" y="64" font-family="Inter, Helvetica, Arial, sans-serif" '
        'font-size="12.5" font-weight="500" fill="#475569">'
        "Van klantorder tot getekend orderpapiertje in vak Geleverd/Facturatie · "
        "Alle 16 beslisruiten (met beslisser), huisregels H1-H9, 4 terugwegen en wat-als A-H</text>",
    ]

    # Vormen-legenda rechts in de header
    lx = 980
    ly = 24
    parts.append(
        '<text x="980" y="38" font-family="Inter, Helvetica, Arial, sans-serif" '
        'font-size="11" font-weight="700" fill="#334155">VORMEN &amp; PIJLEN:</text>'
    )
    # 1. Start/Eind pil
    parts.append(
        f'<rect x="{lx + 120}" y="{ly + 2}" width="64" height="22" rx="11" '
        f'fill="#E0E7FF" stroke="#3730A3" stroke-width="1.5"/>'
        f'<text x="{lx + 152}" y="{ly + 16}" text-anchor="middle" font-family="sans-serif" '
        f'font-size="9.5" font-weight="700" fill="#1F2A33">Start/Eind</text>'
    )
    # 2. Activiteit
    parts.append(
        f'<rect x="{lx + 196}" y="{ly + 2}" width="68" height="22" rx="4" '
        f'fill="#FFFFFF" stroke="#1F2A33" stroke-width="1.5"/>'
        f'<text x="{lx + 230}" y="{ly + 16}" text-anchor="middle" font-family="sans-serif" '
        f'font-size="9.5" font-weight="700" fill="#1F2A33">Activiteit</text>'
    )
    # 3. Beslissing
    parts.append(
        f'<polygon points="{lx + 314},{ly} {lx + 354},{ly + 13} {lx + 314},{ly + 26} {lx + 274},{ly + 13}" '
        f'fill="#F5F3FF" stroke="#6D28D9" stroke-width="1.5"/>'
        f'<text x="{lx + 314}" y="{ly + 16}" text-anchor="middle" font-family="sans-serif" '
        f'font-size="9" font-weight="700" fill="#1F2A33">Beslissing</text>'
    )
    # 4. Wachtrij (cilinder)
    parts.append(
        f'<path d="M {lx + 368},{ly + 5} L {lx + 368},{ly + 21} '
        f'A 32,4 0 0 0 {lx + 432},{ly + 21} L {lx + 432},{ly + 5} Z" '
        f'fill="#EFF6FF" stroke="#1D4ED8" stroke-width="1.4"/>'
        f'<ellipse cx="{lx + 400}" cy="{ly + 5}" rx="32" ry="4" fill="#EFF6FF" stroke="#1D4ED8" stroke-width="1.4"/>'
        f'<text x="{lx + 400}" y="{ly + 18}" text-anchor="middle" font-family="sans-serif" '
        f'font-size="9.5" font-weight="700" fill="#1F2A33">Wachtrij</text>'
    )
    # 5. Voorraad (driehoek)
    parts.append(
        f'<polygon points="{lx + 478},{ly} {lx + 510},{ly + 25} {lx + 446},{ly + 25}" '
        f'fill="#E0F2FE" stroke="#0369A1" stroke-width="1.4"/>'
        f'<text x="{lx + 478}" y="{ly + 21}" text-anchor="middle" font-family="sans-serif" '
        f'font-size="8.5" font-weight="700" fill="#1F2A33">Voorr.</text>'
    )
    # 6. Papier (document)
    parts.append(
        f'<path d="M {lx + 524},{ly + 2} L {lx + 586},{ly + 2} L {lx + 586},{ly + 21} '
        f'C {lx + 568},{ly + 27} {lx + 555},{ly + 17} {lx + 524},{ly + 23} Z" '
        f'fill="#F8FAFC" stroke="#475569" stroke-width="1.4"/>'
        f'<text x="{lx + 555}" y="{ly + 16}" text-anchor="middle" font-family="sans-serif" '
        f'font-size="9.5" font-weight="700" fill="#1F2A33">Papier</text>'
    )

    # Tweede rij legenda: pijlen + badges + spoedlijn
    ly2 = 66
    parts.append(
        f'<line x1="{lx}" y1="{ly2 + 10}" x2="{lx + 52}" y2="{ly2 + 10}" '
        f'stroke="#1B4965" stroke-width="2.6" marker-end="url(#arrow-product)"/>'
        f'<text x="{lx + 59}" y="{ly2 + 14}" font-family="sans-serif" font-size="10.5" '
        f'font-weight="700" fill="#1B4965">Productstroom</text>'
    )
    parts.append(
        f'<line x1="{lx + 165}" y1="{ly2 + 10}" x2="{lx + 217}" y2="{ly2 + 10}" '
        f'stroke="#6D28D9" stroke-width="2.2" stroke-dasharray="8,4" marker-end="url(#arrow-info)"/>'
        f'<text x="{lx + 224}" y="{ly2 + 14}" font-family="sans-serif" font-size="10.5" '
        f'font-weight="700" fill="#6D28D9">Informatiestroom</text>'
    )
    parts.append(
        f'<line x1="{lx + 345}" y1="{ly2 + 10}" x2="{lx + 397}" y2="{ly2 + 10}" '
        f'stroke="#DC2626" stroke-width="3.0" marker-end="url(#arrow-spoed)"/>'
        f'<text x="{lx + 404}" y="{ly2 + 14}" font-family="sans-serif" font-size="10.5" '
        f'font-weight="800" fill="#DC2626">Spoedlijn [D]</text>'
    )
    parts.append(_render_badge_pill(lx + 510, ly2 + 2, "H1-H9", "#1E3A8A"))
    parts.append(
        f'<text x="{lx + 562}" y="{ly2 + 14}" font-family="sans-serif" font-size="10.5" '
        f'font-weight="600" fill="#334155">Huisregel</text>'
    )
    parts.append(_render_badge_pill(lx + 635, ly2 + 2, "A-H", "#BE185D"))
    parts.append(
        f'<text x="{lx + 676}" y="{ly2 + 14}" font-family="sans-serif" font-size="10.5" '
        f'font-weight="600" fill="#334155">Wat-als</text>'
    )

    # Korte samenvatting rechtsboven (4 terugwegen)
    parts.append(
        f'<rect x="1860" y="20" width="585" height="78" rx="8" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1"/>'
        f'<text x="1874" y="40" font-family="sans-serif" font-size="11" font-weight="800" fill="#0F172A">'
        f'4 TERUGWEGEN &amp; EXPRESS-STROOK:</text>'
        f'<text x="1874" y="57" font-family="sans-serif" font-size="10.5" fill="#334155">'
        f'T1 Product -> Klant (+ stenen retour R11)  ·  T2 Getekend papier -> Vak Geleverd/Facturatie</text>'
        f'<text x="1874" y="74" font-family="sans-serif" font-size="10.5" fill="#334155">'
        f'T3 Statusvraag via Verkoop &amp; Planning (H9)  ·  T4 Herstelbon na afkeur -> Vak In (H3)</text>'
        f'<text x="1874" y="90" font-family="sans-serif" font-size="10" font-weight="700" fill="#3730A3">'
        f'Rechts: Express-route [G] witte bijzettafels uit voorraad -> direct Verzendvak</text>'
    )

    return "\n".join(parts)


def build_svg(
    highlight_wat_als: Optional[str] = None,
    highlight_terugweg: Optional[str] = None,
    highlight_huisregel: Optional[str] = None,
    show_role_colors: bool = True,
    show_randvoorwaarden: bool = False,
    focus_main_route: bool = False,
    show_wat_als_box: bool = True,
) -> str:
    """Bouw de volledige SVG-string van de Tafelfabriek flowchart."""
    is_hl, hl_nodes, hl_edges = compute_highlight_sets(
        highlight_wat_als=highlight_wat_als,
        highlight_terugweg=highlight_terugweg,
        highlight_huisregel=highlight_huisregel,
    )
    calm_dim = (not is_hl) and focus_main_route

    svg_parts = [
        f'<svg id="tafelfabriek-svg" xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {fd.CANVAS_W} {fd.CANVAS_H}" width="100%" height="100%" '
        f'style="background:#FFFDF9;">',
        """
        <defs>
          <marker id="arrow-product" viewBox="0 0 10 10" refX="8.8" refY="5"
                  markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="#1B4965"/>
          </marker>
          <marker id="arrow-info" viewBox="0 0 10 10" refX="8.8" refY="5"
                  markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="#6D28D9"/>
          </marker>
          <marker id="arrow-hl" viewBox="0 0 10 10" refX="8.8" refY="5"
                  markerWidth="8" markerHeight="8" orient="auto-start-reverse">
            <path d="M 0 1 L 9.5 5 L 0 9 z" fill="#BE185D"/>
          </marker>
          <marker id="arrow-spoed" viewBox="0 0 10 10" refX="8.8" refY="5"
                  markerWidth="7.5" markerHeight="7.5" orient="auto-start-reverse">
            <path d="M 0 1 L 9.5 5 L 0 9 z" fill="#DC2626"/>
          </marker>
        </defs>
        """,
        _render_header_and_legend(),
    ]

    # Achtergrondzones
    for z in fd.ZONES:
        svg_parts.append(
            f'<rect x="{z["x"]}" y="{z["y"]}" width="{z["w"]}" height="{z["h"]}" rx="12" '
            f'fill="{z["fill"]}" stroke="{z["stroke"]}" stroke-width="1.6"/>'
            f'<text x="{int(z["x"]) + 16}" y="{int(z["y"]) + 20}" '
            f'font-family="Inter, Helvetica, Arial, sans-serif" font-size="12" '
            f'font-weight="800" letter-spacing="0.5" fill="{z["title_color"]}">'
            f'{_esc(str(z["title"]))}</text>'
        )

    # Express-strook achtergrond rechts
    svg_parts.append(
        '<rect x="2352" y="124" width="112" height="1338" rx="12" '
        'fill="#EEF2FF" stroke="#818CF8" stroke-width="1.5" stroke-dasharray="6,4"/>'
        '<text x="2408" y="152" text-anchor="middle" font-family="sans-serif" '
        'font-size="11" font-weight="800" fill="#3730A3">EXPRESS</text>'
        '<text x="2408" y="167" text-anchor="middle" font-family="sans-serif" '
        'font-size="10.5" font-weight="700" fill="#3730A3">VOORRAAD [G]</text>'
    )

    # Leeswijzer rechtsonder naast Band 4 (verborgen in rustige Streamlit-modus om herhaling te voorkomen)
    if show_wat_als_box:
        svg_parts.append(
            '<rect x="1784" y="1492" width="680" height="220" rx="12" '
            'fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.5"/>'
            '<text x="1804" y="1520" font-family="sans-serif" font-size="13" font-weight="800" fill="#0F172A">'
            'WAT-ALS UITZONDERINGEN (A t/m H) — SNELWIJZER VOOR LEGO-SIMULATIE</text>'
        )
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
            row_y = 1544 + idx * 20
            is_sel = highlight_wat_als == code
            bg = "#BE185D" if is_sel else "#1E293B"
            txt_col = "#831843" if is_sel else "#334155"
            fw = "800" if is_sel else "500"
            svg_parts.append(
                f'<rect x="1804" y="{row_y - 12}" width="22" height="16" rx="4" fill="{bg}"/>'
                f'<text x="1815" y="{row_y}" text-anchor="middle" font-family="sans-serif" '
                f'font-size="10.5" font-weight="800" fill="#FFFFFF">{code}</text>'
                f'<text x="1834" y="{row_y}" font-family="sans-serif" font-size="10.5" '
                f'font-weight="{fw}" fill="{txt_col}">{_esc(desc)}</text>'
            )

    # Edges eerst tekenen (inactieve eerst, actieve erboven)
    inactive_edge_svgs = []
    active_edge_svgs = []
    inactive_label_svgs = []
    active_label_svgs = []
    for e in fd.EDGES:
        if is_hl:
            active = e.id in hl_edges
            edge_opacity = "1.0" if active else "0.38"
            lbl_opacity = "1.0" if active else "0.55"
        elif calm_dim:
            active = e.id in MAIN_ROUTE_EDGES
            edge_opacity = "1.0" if active else "0.45"
            lbl_opacity = "1.0" if active else "0.60"
        else:
            active = True
            edge_opacity = "1.0"
            lbl_opacity = "1.0"
        if is_hl and active:
            color = "#BE185D"
            width = 3.8
            marker = "url(#arrow-hl)"
        elif e.id in SPOED_EDGES:
            color = "#DC2626"
            width = 3.0
            marker = "url(#arrow-spoed)"
        elif e.flow_type == "product":
            color = "#1B4965"
            width = 2.6
            marker = "url(#arrow-product)"
        else:
            color = "#6D28D9"
            width = 2.2
            marker = "url(#arrow-info)"

        dash = ' stroke-dasharray="8,5"' if e.flow_type == "informatie" else ""
        pts_str = " ".join(f"{px},{py}" for px, py in e.points)
        edge_svg = (
            f'<polyline points="{pts_str}" fill="none" stroke="{color}" '
            f'stroke-width="{width}"{dash} stroke-linejoin="round" '
            f'marker-end="{marker}" opacity="{edge_opacity}"/>'
        )
        if active:
            active_edge_svgs.append(edge_svg)
        else:
            inactive_edge_svgs.append(edge_svg)

        # Edge label pil
        lx, ly = e.label_pos
        lbl = e.label
        est_w = max(34.0, len(lbl) * 5.7 + 12.0)
        if is_hl and active:
            lbl_bg, lbl_stroke, lbl_fg = "#FDF2F8", "#BE185D", "#831843"
        elif e.id in SPOED_EDGES:
            lbl_bg, lbl_stroke, lbl_fg = "#FEF2F2", "#DC2626", "#B91C1C"
        elif e.flow_type == "product":
            lbl_bg, lbl_stroke, lbl_fg = "#FFFFFF", "#CBD5E1", "#0F172A"
        else:
            lbl_bg, lbl_stroke, lbl_fg = "#FFFFFF", "#DDD6FE", "#5B21B6"
        lbl_svg = (
            f'<g opacity="{lbl_opacity}">'
            f'<rect x="{lx - est_w / 2:.1f}" y="{ly - 9:.1f}" width="{est_w:.1f}" height="17" '
            f'rx="4" fill="{lbl_bg}" stroke="{lbl_stroke}" stroke-width="0.9"/>'
            f'<text x="{lx:.1f}" y="{ly + 2.8:.1f}" text-anchor="middle" '
            f'font-family="Inter, Helvetica, Arial, sans-serif" font-size="9.5" '
            f'font-weight="700" fill="{lbl_fg}">{_esc(lbl)}</text>'
            f"</g>"
        )
        if active:
            active_label_svgs.append(lbl_svg)
        else:
            inactive_label_svgs.append(lbl_svg)

    svg_parts.extend(inactive_edge_svgs)
    svg_parts.extend(active_edge_svgs)

    # Nodes (inactieve eerst, actieve erboven)
    inactive_node_svgs = []
    active_node_svgs = []
    for n in fd.NODES:
        if is_hl:
            active = n.id in hl_nodes
            opacity = "1.0" if active else "0.60"
        elif calm_dim:
            active = n.id in MAIN_ROUTE_NODES
            opacity = "1.0" if active else "0.62"
        else:
            active = True
            opacity = "1.0"
        fill, stroke = _node_colors(n, show_role_colors=show_role_colors)
        sw = 3.2 if (is_hl and active) else 1.8
        if is_hl and active:
            stroke = "#BE185D"

        tooltip_payload = {
            "id": n.id,
            "role": n.role,
            "decider": n.decider,
            "huisregels": n.huisregels,
            "randvoorwaarden": n.randvoorwaarden,
            "wat_als": n.wat_als,
            "detail": n.detail,
        }
        data_attr = _esc(json.dumps(tooltip_payload, ensure_ascii=False))
        cls = "flow-node hl-active" if (is_hl and active) else "flow-node"

        node_parts = [
            f'<g class="{cls}" data-x="{n.x}" data-y="{n.y}" data-w="{n.w}" data-h="{n.h}" '
            f'data-info="{data_attr}" opacity="{opacity}">'
        ]
        if is_hl and active:
            node_parts.append('<g opacity="0.30">' + _render_shape_svg(n, "none", "#DB2777", 9.5) + "</g>")
        node_parts.append(_render_shape_svg(n, fill, stroke, sw))

        # Tekst in vorm (bij driehoek iets lager zetten)
        text_cy = n.y + n.h * (0.66 if n.shape == "stock" else (0.55 if n.shape == "queue" else 0.50))
        font_sz = 10.2 if n.shape in ("decision", "stock") else 11.0
        line_h = 12.2 if n.shape in ("decision", "stock") else 13.0
        node_parts.append(_render_multiline_text(n.label, n.x + n.w / 2.0, text_cy, font_sz, line_h))

        # Rol-tag linksboven bij activiteit/wachtrij/document
        if n.shape not in ("decision",):
            rc = fd.ROLE_COLORS.get(n.role, fd.ROLE_COLORS["Systeem"])
            role_w = max(44.0, len(n.role) * 5.8 + 10.0)
            node_parts.append(
                f'<rect x="{n.x + 6:.1f}" y="{n.y - 8:.1f}" width="{role_w:.1f}" height="15" '
                f'rx="4" fill="{rc["badge"]}" stroke="#FFFFFF" stroke-width="1"/>'
                f'<text x="{n.x + 6 + role_w / 2:.1f}" y="{n.y + 2.5:.1f}" text-anchor="middle" '
                f'font-family="sans-serif" font-size="8.8" font-weight="700" fill="#FFFFFF">'
                f'{_esc(n.role)}</text>'
            )

        # Beslisser-label onderaan een beslisruit
        if n.shape == "decision" and n.decider:
            dec_lbl = f"Beslist: {n.decider}"
            dec_w = max(84.0, len(dec_lbl) * 5.4 + 12.0)
            node_parts.append(
                f'<rect x="{n.x + n.w / 2 - dec_w / 2:.1f}" y="{n.y + n.h - 4:.1f}" '
                f'width="{dec_w:.1f}" height="15" rx="4" fill="#EDE9FE" stroke="#7C3AED" stroke-width="1"/>'
                f'<text x="{n.x + n.w / 2:.1f}" y="{n.y + n.h + 6.5:.1f}" text-anchor="middle" '
                f'font-family="sans-serif" font-size="8.8" font-weight="700" fill="#4C1D95">'
                f'{_esc(dec_lbl)}</text>'
            )

        # Badges voor H1-H9 (rechtsboven) en optioneel R1-R11 + Wat-als A-H (links/onder)
        bx = n.x + n.w - 4
        if n.huisregels:
            h_txt = ",".join(n.huisregels)
            bw = max(24.0, len(h_txt) * 6.5 + 11.0)
            node_parts.append(_render_badge_pill(bx - bw, n.y - 8, h_txt, "#1E3A8A"))
            bx -= bw + 4
        if show_randvoorwaarden and n.randvoorwaarden:
            r_txt = ",".join(n.randvoorwaarden)
            rw = max(24.0, len(r_txt) * 6.2 + 11.0)
            node_parts.append(_render_badge_pill(bx - rw, n.y - 8, r_txt, "#475569"))

        if n.wat_als:
            wa_txt = ",".join(n.wat_als)
            node_parts.append(_render_badge_pill(n.x + 4, n.y + n.h - 10, wa_txt, "#BE185D"))

        # Visuele W / B / G kleurvak-badges bij de Zagerij-grondstofvakken
        if n.id == "stock_grondstof":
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
            active_node_svgs.append(node_svg)
        else:
            inactive_node_svgs.append(node_svg)

    svg_parts.extend(inactive_node_svgs)
    svg_parts.extend(active_node_svgs)

    # Edge labels bovenop tekenen zodat ze altijd leesbaar zijn (actieve helemaal vooraan)
    svg_parts.extend(inactive_label_svgs)
    svg_parts.extend(active_label_svgs)
    svg_parts.append("</svg>")
    return "\n".join(svg_parts)


def render_interactive_svg_html(
    svg_content: str,
    height_px: int = 760,
) -> str:
    """Wrap de SVG in een zelfstandige pan/zoom + tooltip HTML-viewer voor Streamlit."""
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8"/>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 0;
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    background: #F6F3EE;
    overflow: hidden;
  }}
  .toolbar {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 8px 12px;
    background: #FFFDF9;
    border: 1px solid #DDD6CC;
    border-radius: 6px 6px 0 0;
    gap: 8px;
  }}
  .btn-group {{
    display: flex;
    align-items: center;
    gap: 6px;
  }}
  button {{
    background: #F6F3EE;
    border: 1px solid #DDD6CC;
    color: #1C242B;
    font-weight: 600;
    font-size: 12px;
    padding: 4px 10px;
    border-radius: 4px;
    cursor: pointer;
  }}
  button:hover {{
    border-color: #2B4C8C;
    color: #2B4C8C;
  }}
  .zoom-label {{
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 12px;
    font-weight: 700;
    color: #1C242B;
    min-width: 52px;
    text-align: center;
  }}
  .hint {{
    font-size: 11.5px;
    color: #5E6870;
  }}
  .viewport {{
    position: relative;
    width: 100%;
    height: {height_px - 44}px;
    background: #FFFDF9;
    border: 1px solid #DDD6CC;
    border-top: none;
    border-radius: 0 0 6px 6px;
    overflow: hidden;
    cursor: grab;
  }}
  .viewport:active {{
    cursor: grabbing;
  }}
  .stage {{
    transform-origin: 0 0;
    width: {fd.CANVAS_W}px;
    height: {fd.CANVAS_H}px;
  }}
  .flow-node {{
    cursor: pointer;
  }}
  .tooltip {{
    position: fixed;
    display: none;
    z-index: 9999;
    max-width: 340px;
    background: #0F172A;
    color: #F8FAFC;
    padding: 10px 12px;
    border-radius: 8px;
    font-size: 12px;
    line-height: 1.45;
    box-shadow: 0 10px 25px rgba(15, 23, 42, 0.28);
    pointer-events: none;
  }}
  .tooltip .tt-role {{
    font-weight: 800;
    color: #F9A8D4;
    margin-bottom: 4px;
  }}
  .tooltip .tt-meta {{
    font-size: 11px;
    color: #93C5FD;
    margin-bottom: 5px;
  }}
</style>
</head>
<body>
  <div class="toolbar">
    <div class="btn-group">
      <button onclick="zoomBy(1.2)">Zoom +</button>
      <button onclick="zoomBy(0.83)">Zoom -</button>
      <button onclick="fitView()">Passend (Fit)</button>
      <button id="btnFocus" onclick="focusHighlight()" style="display:none;">Focus selectie</button>
      <button onclick="reset100()">100%</button>
      <span class="zoom-label" id="zoomPct">Fit</span>
    </div>
    <div class="hint">
      Sleep om te pannen · Scroll om te zoomen · Zweef over een blok voor rolkaart &amp; regels
    </div>
  </div>
  <div class="viewport" id="viewport">
    <div class="stage" id="stage">
      {svg_content}
    </div>
  </div>
  <div class="tooltip" id="tooltip"></div>

<script>
  const viewport = document.getElementById('viewport');
  const stage = document.getElementById('stage');
  const zoomPct = document.getElementById('zoomPct');
  const tooltip = document.getElementById('tooltip');
  const btnFocus = document.getElementById('btnFocus');
  const hlNodes = Array.from(document.querySelectorAll('.flow-node.hl-active'));
  const W = {fd.CANVAS_W};
  const H = {fd.CANVAS_H};

  let scale = 1;
  let tx = 0;
  let ty = 0;
  let dragging = false;
  let startX = 0;
  let startY = 0;

  function applyTransform() {{
    stage.style.transform = `translate(${{tx}}px, ${{ty}}px) scale(${{scale}})`;
    zoomPct.textContent = Math.round(scale * 100) + '%';
  }}

  function fitView() {{
    const vw = viewport.clientWidth || 1200;
    const vh = viewport.clientHeight || 680;
    scale = Math.min(vw / W, vh / H) * 0.98;
    tx = (vw - W * scale) / 2;
    ty = (vh - H * scale) / 2;
    applyTransform();
  }}

  function focusHighlight() {{
    if (!hlNodes.length) {{
      fitView();
      return;
    }}
    let minX = Infinity;
    let minY = Infinity;
    let maxX = -Infinity;
    let maxY = -Infinity;
    hlNodes.forEach((el) => {{
      const x = parseFloat(el.dataset.x);
      const y = parseFloat(el.dataset.y);
      const w = parseFloat(el.dataset.w);
      const h = parseFloat(el.dataset.h);
      if (!isNaN(x) && !isNaN(y) && !isNaN(w) && !isNaN(h)) {{
        minX = Math.min(minX, x);
        minY = Math.min(minY, y);
        maxX = Math.max(maxX, x + w);
        maxY = Math.max(maxY, y + h);
      }}
    }});
    if (!isFinite(minX)) {{
      fitView();
      return;
    }}
    const pad = 150;
    minX = Math.max(0, minX - pad);
    minY = Math.max(0, minY - pad);
    maxX = Math.min(W, maxX + pad);
    maxY = Math.min(H, maxY + pad);
    const bw = Math.max(1, maxX - minX);
    const bh = Math.max(1, maxY - minY);
    const vw = viewport.clientWidth || 1200;
    const vh = viewport.clientHeight || 680;
    const fitScale = Math.min(vw / W, vh / H) * 0.98;
    scale = Math.min(1.05, Math.max(fitScale, Math.min(vw / bw, vh / bh) * 0.94));
    tx = vw / 2 - ((minX + maxX) / 2) * scale;
    ty = vh / 2 - ((minY + maxY) / 2) * scale;
    applyTransform();
  }}

  function reset100() {{
    scale = 1;
    tx = 16;
    ty = 16;
    applyTransform();
  }}

  function zoomBy(factor, cx, cy) {{
    const rect = viewport.getBoundingClientRect();
    const px = cx !== undefined ? cx - rect.left : rect.width / 2;
    const py = cy !== undefined ? cy - rect.top : rect.height / 2;
    const next = Math.min(3.2, Math.max(0.25, scale * factor));
    const ratio = next / scale;
    tx = px - (px - tx) * ratio;
    ty = py - (py - ty) * ratio;
    scale = next;
    applyTransform();
  }}

  viewport.addEventListener('mousedown', (e) => {{
    dragging = true;
    startX = e.clientX - tx;
    startY = e.clientY - ty;
  }});

  window.addEventListener('mousemove', (e) => {{
    if (dragging) {{
      tx = e.clientX - startX;
      ty = e.clientY - startY;
      applyTransform();
    }}
  }});

  window.addEventListener('mouseup', () => {{
    dragging = false;
  }});

  viewport.addEventListener('wheel', (e) => {{
    e.preventDefault();
    const factor = e.deltaY < 0 ? 1.12 : 0.89;
    zoomBy(factor, e.clientX, e.clientY);
  }}, {{ passive: false }});

  document.querySelectorAll('.flow-node').forEach((el) => {{
    el.addEventListener('mouseenter', (e) => {{
      try {{
        const info = JSON.parse(el.getAttribute('data-info'));
        let meta = [];
        if (info.decider) meta.push('Beslist: ' + info.decider);
        if (info.huisregels && info.huisregels.length) meta.push('Huisregels: ' + info.huisregels.join(', '));
        if (info.randvoorwaarden && info.randvoorwaarden.length) meta.push('Randvoorw.: ' + info.randvoorwaarden.join(', '));
        if (info.wat_als && info.wat_als.length) meta.push('Wat-als: ' + info.wat_als.join(', '));
        tooltip.innerHTML =
          `<div class="tt-role">Rol: ${{info.role}}</div>` +
          (meta.length ? `<div class="tt-meta">${{meta.join(' · ')}}</div>` : '') +
          `<div>${{info.detail || ''}}</div>`;
        tooltip.style.display = 'block';
      }} catch (_) {{}}
    }});
    el.addEventListener('mousemove', (e) => {{
      const pad = 14;
      let left = e.clientX + pad;
      let top = e.clientY + pad;
      if (left + 350 > window.innerWidth) left = e.clientX - 355;
      if (top + 160 > window.innerHeight) top = e.clientY - 150;
      tooltip.style.left = left + 'px';
      tooltip.style.top = top + 'px';
    }});
    el.addEventListener('mouseleave', () => {{
      tooltip.style.display = 'none';
    }});
  }});

  window.addEventListener('resize', () => {{
    if (hlNodes.length > 0) {{
      focusHighlight();
    }} else {{
      fitView();
    }}
  }});
  if (hlNodes.length > 0) {{
    btnFocus.style.display = 'inline-block';
    focusHighlight();
  }} else {{
    fitView();
  }}
</script>
</body>
</html>
"""
