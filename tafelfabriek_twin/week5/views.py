"""Visualisaties voor Week 5 (Opdracht 5 · Groep 19):
- Onderdeel 1: Interactieve Data-Flowchart SVG (twee stromen, tijden + bronbestanden, wachtrijen, 24/7 stappen & beslisruiten)
- Onderdeel 2–5: PAAC Plotly-grafieken (Jaarkaart bezetting, Doorlooptijd-opbouw, Vloervakken Little vs Piek, Validatie Twin vs Eventlog, Groeicurve & Economisch Ideaalpunt)
"""

from __future__ import annotations

import html
from typing import Dict, List, Optional

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from shared import ui_theme as ui
from week4.analytics import fmt_nl
from week4.views import _apply_paac_chrome, _apply_periode_ticks, _fmt_periode_nl
from week5.twin_model import TwinParameters


def _esc(val: object) -> str:
    return html.escape(str(val), quote=True)


def fmt_dagen_uren(
    dagen: float,
    uren_per_dag: float = 8.0,
    singular: str = "werkdag",
    plural: str = "werkdagen",
) -> str:
    """Formatteer een duur in werkdagen als 'X werkdagen en Y uur' (met uren afgerond op hele uren)."""
    if dagen <= 0:
        return "0 uur"
    d = int(dagen)
    h = int(round((dagen - d) * uren_per_dag))
    if h >= int(round(uren_per_dag)):
        d += 1
        h = 0
    d_lbl = singular if d == 1 else plural
    if d == 0:
        return f"{h} uur"
    if h == 0:
        return f"{d} {d_lbl}"
    return f"{d} {d_lbl} en {h} uur"


# ======================================================================
# ONDERDEEL 1 · DATA-FLOWCHART VAN DE TWIN (SVG)
# ======================================================================
def build_data_twin_flowchart_svg(
    params: TwinParameters,
    monthly_ref_df: pd.DataFrame,
    vak_status_map: Dict[str, Dict[str, object]],
    growth_pct: float = 0.0,
    highlight_decision: Optional[str] = None,
) -> str:
    """Bouw de volledige flowchart van de Digital Twin op data (twee gekoppelde stromen, meerekenend met groei)."""
    st_idx = monthly_ref_df.set_index("Station") if not monthly_ref_df.empty else pd.DataFrame()

    def _bez(st: str) -> float:
        if st in st_idx.index:
            if st == "Ketel" and "Ketel_machine_bezetting_pct" in st_idx.columns:
                return float(st_idx.loc[st, "Ketel_machine_bezetting_pct"])
            return float(st_idx.loc[st, "Bezetting_pct"])
        return 0.0

    def _wacht_u(st: str) -> float:
        return float(st_idx.loc[st, "Wachten_werk_u"]) if st in st_idx.index else 0.0

    def _vak_txt(vid: str, fallback_m2: float) -> str:
        if vid in vak_status_map:
            v = vak_status_map[vid]
            return f"piek {v['Piekdag_nodig_m2']:.1f}/{v['Vak_cap_m2']:.0f} m²"
        return f"~{fallback_m2:.0f} m²"

    def _vak_alert(vid: str) -> bool:
        if vid in vak_status_map:
            return float(vak_status_map[vid]["Piek_vulling_pct"]) > 100.0
        return False

    W, H = 1560, 740
    svg: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" height="100%" '
        f'style="background:#FAF8F4; font-family:\'Plus Jakarta Sans\',Helvetica,Arial,sans-serif;">',
        "<defs>",
        '<marker id="fc-arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        '<path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#334155"/></marker>',
        '<marker id="fc-arr-warn" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        '<path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#B91C1C"/></marker>',
        "</defs>",
    ]

    # Kopbalk & Legenda
    g_lbl = f"{growth_pct:+.1f}% groei".replace(".", ",")
    svg.append(
        f'<rect x="16" y="12" width="{W - 32}" height="46" rx="6" fill="#FFFFFF" stroke="#DDD6CC" stroke-width="1"/>'
        f'<text x="30" y="32" font-size="12.5" font-weight="800" fill="#1C242B">'
        f'FLOWCHART DIGITAL TWIN OP DATA · GROEP 19 (Piekmaand okt 2026 · {g_lbl})</text>'
        f'<text x="30" y="48" font-size="10.2" fill="#5E6870">'
        f'▭ Bemande stap (werkuren)   ·   ┄ Stippellijn = 24/7 zonder mensen (alleen doorlooptijd &amp; vloer)   ·   '
        f'▽ Wachtrijvak (wachttijd &amp; m²)   ·   ◇ Beslisruit (wat, wie &amp; datagetal)</text>'
    )

    # Achtergrondbanen voor de 2 stromen
    svg.append(
        f'<rect x="16" y="68" width="{W - 32}" height="430" rx="7" fill="#FFFFFF" stroke="#E2DCD3" stroke-width="1"/>'
        f'<text x="30" y="90" font-size="11" font-weight="800" fill="#2B4C8C" letter-spacing="0.06em">'
        f'STROOM 1 · PRODUCTIEPARTIJEN (P-NUMMERS · GEM. {params.avg_tafels_per_partij:.1f} TAFELS = {params.avg_pallets_per_partij:.2f} PALLETS NAAR VOORRAAD)</text>'
    )
    svg.append(
        f'<rect x="16" y="510" width="{W - 32}" height="214" rx="7" fill="#FFFFFF" stroke="#E2DCD3" stroke-width="1"/>'
        f'<text x="30" y="532" font-size="11" font-weight="800" fill="#6D28D9" letter-spacing="0.06em">'
        f'STROOM 2 · KLANTORDERS (KO-NUMMERS · BELOFTE 5 WERKDAGEN VANUIT VOORRAAD GEREED PRODUCT)</text>'
    )

    def _draw_step(
        x: float,
        y: float,
        w: float,
        h: float,
        title: str,
        line1: str,
        line2: str,
        src_file: str,
        unmanned: bool = False,
        bez_pct: Optional[float] = None,
    ) -> None:
        if unmanned:
            fill, strk, dash = "#F8FAFC", "#475569", 'stroke-dasharray="6,3"'
        elif bez_pct is not None and bez_pct >= 100.0:
            fill, strk, dash = "#FEE2E2", "#B91C1C", ""
        elif bez_pct is not None and bez_pct >= 85.0:
            fill, strk, dash = "#FEF3C7", "#B45309", ""
        else:
            fill, strk, dash = "#FFFFFF", "#1E3A5F", ""

        svg.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="{strk}" stroke-width="1.8" {dash}/>'
            f'<text x="{x + 10}" y="{y + 18}" font-size="11" font-weight="800" fill="#1C242B">{_esc(title)}</text>'
            f'<text x="{x + 10}" y="{y + 34}" font-size="9.5" font-weight="600" fill="#334155">{_esc(line1)}</text>'
            f'<text x="{x + 10}" y="{y + 48}" font-size="9.0" fill="#475569">{_esc(line2)}</text>'
            f'<text x="{x + 10}" y="{y + h - 8}" font-size="8.2" font-weight="600" fill="#2B4C8C">Bron: {_esc(src_file)}</text>'
        )
        if bez_pct is not None:
            b_col = "#B91C1C" if bez_pct >= 100.0 else ("#B45309" if bez_pct >= 85.0 else "#1E40AF")
            svg.append(
                f'<rect x="{x + w - 54}" y="{y + 5}" width="48" height="16" rx="3" fill="{b_col}" opacity="0.14"/>'
                f'<text x="{x + w - 30}" y="{y + 16}" font-size="9" font-weight="800" fill="{b_col}" text-anchor="middle">{bez_pct:.0f}%</text>'
            )

    def _draw_queue(x: float, y: float, label: str, wait_txt: str, m2_txt: str, alert: bool = False) -> None:
        # Driehoek-symbool (▽) + compacte infokaart
        fill = "#FEE2E2" if alert else "#EFF6FF"
        strk = "#B91C1C" if alert else "#1D4ED8"
        pts = f"{x},{y} {x + 36},{y} {x + 18},{y + 30}"
        svg.append(
            f'<polygon points="{pts}" fill="{fill}" stroke="{strk}" stroke-width="1.6"/>'
            f'<text x="{x + 18}" y="{y + 13}" font-size="8.5" font-weight="800" fill="{strk}" text-anchor="middle">▽</text>'
            f'<text x="{x + 18}" y="{y + 43}" font-size="8.8" font-weight="700" fill="#0F172A" text-anchor="middle">{_esc(label)}</text>'
            f'<text x="{x + 18}" y="{y + 54}" font-size="8.2" font-weight="600" fill="{strk}" text-anchor="middle">{_esc(wait_txt)}</text>'
            f'<text x="{x + 18}" y="{y + 64}" font-size="7.8" fill="#475569" text-anchor="middle">{_esc(m2_txt)}</text>'
        )

    def _draw_diamond(
        cx: float,
        cy: float,
        rx: float,
        ry: float,
        dec_id: str,
        title: str,
        who: str,
        metric: str,
    ) -> None:
        is_hi = highlight_decision == dec_id
        fill = "#EDE9FE" if is_hi else "#F5F3FF"
        strk = "#5B21B6" if is_hi else "#6D28D9"
        sw = 2.6 if is_hi else 1.7
        pts = f"{cx},{cy - ry} {cx + rx},{cy} {cx},{cy + ry} {cx - rx},{cy}"
        svg.append(
            f'<polygon points="{pts}" fill="{fill}" stroke="{strk}" stroke-width="{sw}"/>'
            f'<text x="{cx}" y="{cy - 8}" font-size="9.2" font-weight="800" fill="#1E1B4B" text-anchor="middle">{_esc(title)}</text>'
            f'<text x="{cx}" y="{cy + 4}" font-size="8.2" font-weight="700" fill="#5B21B6" text-anchor="middle">Wie: {_esc(who)}</text>'
            f'<text x="{cx}" y="{cy + 16}" font-size="7.8" fill="#4C1D95" text-anchor="middle">{_esc(metric)}</text>'
        )

    def _arrow(x1: float, y1: float, x2: float, y2: float, label: str = "", warn: bool = False) -> None:
        col = "#B91C1C" if warn else "#334155"
        mk = "url(#fc-arr-warn)" if warn else "url(#fc-arr)"
        svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="1.6" marker-end="{mk}"/>')
        if label:
            mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0 - 5.0
            svg.append(f'<text x="{mx}" y="{my}" font-size="8.2" font-weight="700" fill="{col}" text-anchor="middle">{_esc(label)}</text>')

    # ---------------- RIJ 1 VAN STROOM 1 (Houtopslag -> Zagerij 3 machines -> Ketel) ----------------
    # Houtopslag + Beslisruit vrijgave
    _draw_step(30, 112, 145, 76, "Houtopslag", "Eiken / Noten / Teak", "1–3 planken/tafel", "stuklijst & voorraad", unmanned=True)
    _arrow(175, 150, 200, 150)
    _draw_diamond(270, 150, 70, 42, "dec_vrijgave", "Partij starten?", "Planner (MW20)", "Voorraad < min · ~10 tfl")
    _arrow(340, 150, 362, 150, "Ja")

    # Rij zagerij + Afkortzaag + Formaatzaag + Lijm + CNC
    _draw_queue(366, 132, "Rij zagerij", f"{_wacht_u('Afkortzaag'):.1f} u", _vak_txt("rij_zagerij", 12), _vak_alert("rij_zagerij"))
    _arrow(406, 148, 428, 148)

    s_afk = params.station_min_per_tafel
    _draw_step(
        430, 112, 195, 76,
        "1A · Afkortzaag",
        f"BT {s_afk[('Afkortzaag','Bijzettafels')]:.1f} · ST {s_afk[('Afkortzaag','Statafels')]:.1f} min/tfl",
        f"SA {s_afk[('Afkortzaag','Salontafels')]:.1f} · ET {s_afk[('Afkortzaag','Eettafels')]:.1f} min/tfl",
        "MES/eventlog.csv",
        bez_pct=_bez("Afkortzaag"),
    )
    _arrow(625, 150, 652, 150, f"wacht {_wacht_u('Formaatzaag'):.1f}u")

    _draw_step(
        654, 112, 195, 76,
        "1B · Formaatzaag",
        f"BT {s_afk[('Formaatzaag','Bijzettafels')]:.1f} · ST {s_afk[('Formaatzaag','Statafels')]:.1f} min/tfl",
        f"SA {s_afk[('Formaatzaag','Salontafels')]:.1f} · ET {s_afk[('Formaatzaag','Eettafels')]:.1f} min/tfl",
        "MES/eventlog.csv",
        bez_pct=_bez("Formaatzaag"),
    )
    _arrow(849, 150, 874, 150)

    _draw_step(
        876, 112, 175, 76,
        "Lijm uitharden (24/7)",
        f"Vast {params.fixed_batch_hours['Lijm uitharden']:.1f} uur kloktijd",
        "0 persoonsuren (dag & nacht)",
        "MES/eventlog.csv",
        unmanned=True,
    )
    _arrow(1051, 150, 1078, 150, f"wacht {_wacht_u('CNC-frees'):.1f}u")

    _draw_step(
        1080, 112, 205, 76,
        "1C · CNC-frees (langzaamste zaag)",
        f"BT {s_afk[('CNC-frees','Bijzettafels')]:.1f} · ST {s_afk[('CNC-frees','Statafels')]:.1f} min/tfl",
        f"SA {s_afk[('CNC-frees','Salontafels')]:.1f} · ET {s_afk[('CNC-frees','Eettafels')]:.1f} · uitv {params.afkeur_pct_per_stap.get('CNC-frees',0):.1f}%",
        "MES/eventlog.csv",
        bez_pct=_bez("CNC-frees"),
    )

    # Beslisruit Vak Vol? rechtsboven als ketenregel op alle wachtrijvakken
    _draw_diamond(1415, 150, 98, 42, "dec_vak_vol", "Volgend vak vrij?", "Heftruck / Voorman", "m² <= vakcap (vloer_einde_dag)")

    # Slang-verbinding van CNC-frees naar Rij 2 (Rij ketel linksonder in Stroom 1)
    svg.append(
        '<polyline points="1182,188 1182,238 62,238 62,315" fill="none" stroke="#334155" stroke-width="1.6" marker-end="url(#fc-arr)"/>'
        '<text x="620" y="232" font-size="8.6" font-weight="600" fill="#475569" text-anchor="middle">'
        'Heftruck (60 m/min · +2,0m laden/lossen + 1,5m zoeken) of Rollerbaan indien afstand UIT->IN &lt;= 3 m (transport_parameters.csv)</text>'
    )

    # ---------------- RIJ 2 VAN STROOM 1 (Rij ketel -> Ketel -> Droogkamer -> Afwerking -> Lak droog -> Meetbank -> Voorraad) ----------------
    _draw_queue(44, 320, "Rij ketel", f"{_wacht_u('Ketel'):.1f} u", _vak_txt("rij_ketel", 12), _vak_alert("rij_ketel"))
    _arrow(84, 336, 108, 336)

    _draw_diamond(184, 336, 74, 43, "dec_ketel", "Ketel starten?", "Operator L2", f"1 houtsoort · gem {params.ketel_avg_tafels:.1f}/24 tfl")
    _arrow(258, 336, 280, 336, "Start")

    _draw_step(
        282, 298, 195, 78,
        "2 · Impregneerketel (L2)",
        f"{params.fixed_batch_hours['Ketel']:.1f} u/lading · € {params.ketel_energie_eur:.0f} energie",
        f"25 pers.min/tfl · uitval {params.afkeur_pct_per_stap.get('Ketel',0):.1f}%",
        "ketelladingen & bew.tijden",
        bez_pct=_bez("Ketel"),
    )
    _arrow(477, 336, 500, 336)

    _draw_step(
        502, 298, 172, 78,
        "Droogkamer (24/7)",
        f"Vast {params.fixed_batch_hours['Droogkamer']:.0f} uur (2,0 etmaal)",
        "0 persoonsuren (dag & nacht)",
        "MES/eventlog.csv",
        unmanned=True,
    )
    _arrow(674, 336, 696, 336)

    _draw_queue(698, 320, "Rij afwerking", f"{_wacht_u('Afwerking'):.1f} u", _vak_txt("rij_afwerking", 24), _vak_alert("rij_afwerking"))
    _arrow(738, 336, 760, 336, warn=_bez("Afwerking") >= 85.0)

    _draw_step(
        762, 298, 214, 78,
        "3 · Afwerking (Schuur + Lak)",
        "50 / 75 / 95 / 150 pers.min/tfl (L3)",
        f"Station: 15–59 min/tfl · 0 u invallers!",
        "bewerkingstijden & eventlog",
        bez_pct=_bez("Afwerking"),
    )
    _arrow(976, 336, 998, 336)

    _draw_step(
        1000, 298, 162, 78,
        "Droogvak lak (24/7)",
        f"Vast {params.fixed_batch_hours['Droogvak lak']:.1f} uur kloktijd",
        _vak_txt("droogvak_lak", 25),
        "eventlog & vloer_einde_dag",
        unmanned=True,
    )
    _arrow(1162, 336, 1182, 336)

    _draw_queue(1184, 320, "Rij meetbank", f"{_wacht_u('Meetbank'):.1f} u", _vak_txt("rij_meetbank", 12), _vak_alert("rij_meetbank"))
    _arrow(1224, 336, 1244, 336)

    _draw_step(
        1246, 298, 165, 78,
        "4 · Meetbank (L4)",
        "12 / 16 / 20 / 25 pers.min",
        "Station: 4,2–8,7 min/tfl",
        "bewerkingstijden & eventlog",
        bez_pct=_bez("Meetbank"),
    )
    _arrow(1411, 336, 1432, 336)

    _draw_diamond(1490, 336, 56, 40, "dec_kwaliteit", "Goed?", "Meetbank L4", "Maat & lak OK")

    # Koppeling van Goedgekeurde partijen naar Voorraad Gereed Product in Stroom 2
    svg.append(
        '<polyline points="1490,376 1490,468 625,468 625,552" fill="none" stroke="#1E40AF" stroke-width="1.8" stroke-dasharray="5,3" marker-end="url(#fc-arr)"/>'
        '<text x="1060" y="461" font-size="9" font-weight="700" fill="#1E40AF" text-anchor="middle">'
        'Goedgekeurde partij vult Voorraad Gereed Product aan (12 SKU\'s · voorraad_gereed_product.csv)</text>'
    )

    # ---------------- STROOM 2 · KLANTORDERS (KO-NUMMERS) ----------------
    _draw_step(
        34, 565, 175, 78,
        "Klantorder binnen (KO)",
        "115 orders in sep–okt",
        "Leverbelofte: +5 werkdagen",
        "MES/klantorders.csv",
    )
    _arrow(209, 604, 240, 604)

    _draw_step(
        242, 565, 175, 78,
        "Orderbureau (Kantoor)",
        "Controle & vrijgave: ~16 min",
        "MW18 & MW19 (08:00–16:30)",
        "MES/eventlog.csv",
    )
    _arrow(417, 604, 448, 604)

    _draw_diamond(
        535, 604, 85, 45,
        "dec_voorraad",
        "Op voorraad?",
        "Orderbureau",
        f"{params.ko_direct_voorraad_pct:.0f}% Ja · {100-params.ko_direct_voorraad_pct:.0f}% Wacht",
    )

    # Wachtlus als NIET op voorraad
    svg.append(
        f'<rect x="450" y="666" width="320" height="44" rx="5" fill="#FEF2F2" stroke="#B91C1C" stroke-width="1.3" stroke-dasharray="4,3"/>'
        f'<text x="610" y="684" font-size="9.0" font-weight="700" fill="#991B1B" text-anchor="middle">'
        f'Nee ({100 - params.ko_direct_voorraad_pct:.1f}%): Klantorder wacht op partij uit fabriek</text>'
        f'<text x="610" y="699" font-size="8.3" fill="#7F1D1D" text-anchor="middle">'
        f'Gem. levertijd dan {params.ko_avg_dagen_wacht_partij:.1f} kalenderdagen (vs. {params.ko_avg_dagen_voorraad:.1f} dgn direct uit voorraad)</text>'
    )
    _arrow(535, 649, 535, 666)
    _arrow(770, 688, 835, 628)

    _arrow(620, 604, 668, 604, "Ja: pick")

    _draw_step(
        670, 565, 185, 78,
        "Uit voorraad picken",
        "Gereed product -> Verzend",
        "Heftruck / Magazijn (MW23)",
        "klantorders & eventlog",
    )
    _arrow(855, 604, 892, 604)

    _draw_queue(896, 584, "Verzendzone", "Wacht op rit", _vak_txt("verzendzone", 35), _vak_alert("verzendzone"))
    _arrow(938, 604, 976, 604)

    _draw_diamond(
        1070, 604, 92, 45,
        "dec_vrachtwagen",
        "Welke vrachtwagen?",
        "Verzending (MW23)",
        "4 regio's · max 40 m²/wagen",
    )
    _arrow(1162, 604, 1200, 604, "Laden")

    _draw_step(
        1202, 565, 180, 78,
        "Vrachtwagen laden",
        f"Gem. {params.vw_avg_laadtijd_min:.0f} min · {params.vw_avg_vulling_pct:.0f}% van 40 m²",
        "39 ritten in sep–okt",
        "MES/vrachtwagens.csv",
    )
    _arrow(1382, 604, 1412, 604)

    _draw_step(
        1414, 565, 122, 78,
        "Geleverd",
        f"{params.ko_op_tijd_pct:.1f}% op tijd",
        "(<= 5 werkdagen)",
        "klantorders.csv",
    )

    svg.append("</svg>")
    return "\n".join(svg)


# ======================================================================
# ONDERDEEL 2 · DE TWIN IN CIJFERS (PLOTLY)
# ======================================================================
def build_jaarkaart_bezetting_plotly(monthly_df: pd.DataFrame, growth_pct: float = 0.0) -> go.Figure:
    """Maandelijkse bezettingsgraad per station (incl. de 3 losse zaagmachines) over 12 maanden."""
    sub = monthly_df[monthly_df["Station"] != "Zagerij L1 (personeel totaal)"].copy()
    fig = go.Figure()
    if sub.empty:
        return _apply_paac_chrome(fig, "Geen maanddata beschikbaar")

    periodes = sorted(sub["Periode"].unique().tolist())
    series_cfg = [
        ("Afwerking", "Afwerking (L3 · knelpunt)", ui.PASTEL_ROSE, 3.1, "solid"),
        ("CNC-frees", "Zagerij · CNC-frees", ui.PASTEL_BLUE, 2.3, "solid"),
        ("Formaatzaag", "Zagerij · Formaatzaag", ui.GREY_DARK, 1.8, "dot"),
        ("Afkortzaag", "Zagerij · Afkortzaag", ui.GREY_MID, 1.6, "dot"),
        ("Ketel", "Ketel (L2 persoonsuren)", ui.PASTEL_LAVENDER, 1.9, "dash"),
        ("Meetbank", "Meetbank (L4)", "#64748B", 1.7, "solid"),
    ]

    for st_key, lbl, col, width, dash in series_cfg:
        s_df = sub[sub["Station"] == st_key].set_index("Periode")
        ys = [float(s_df.loc[p, "Bezetting_pct"]) if p in s_df.index else None for p in periodes]
        fig.add_trace(
            go.Scatter(
                x=periodes,
                y=ys,
                mode="lines+markers",
                name=lbl,
                line=dict(color=col, width=width, dash=dash),
                marker=dict(size=6.5 if st_key == "Afwerking" else 5.0, color=col),
                hovertemplate=f"<b>{lbl}</b> (%{{x}})<br>Bezetting: %{{y:.1f}}%<extra></extra>",
            )
        )

    l3_sub = sub[sub["Station"] == "Afwerking"]
    l3_avg = float(l3_sub["Bezetting_pct"].mean()) if not l3_sub.empty else 84.2
    piek_row = l3_sub.sort_values("Bezetting_pct", ascending=False).iloc[0] if not l3_sub.empty else None
    piek_lbl = f"{piek_row['Periode']} ({fmt_nl(piek_row['Bezetting_pct'], 1)}%)" if piek_row is not None else "-"

    fig.add_trace(
        go.Scatter(
            x=periodes,
            y=[l3_avg] * len(periodes),
            mode="lines",
            name=f"Gem. L3 Afwerking ({fmt_nl(l3_avg, 1)}%)",
            line=dict(color="#B45309", width=1.8, dash="dash"),
            hovertemplate=f"12-mnd gemiddelde L3: <b>{fmt_nl(l3_avg, 1)}%</b><extra></extra>",
        )
    )
    fig.add_hline(y=100.0, line_dash="solid", line_color="#B91C1C", line_width=1.4)

    g_txt = f"bij {growth_pct:+.1f}% groei".replace(".", ",")
    _apply_paac_chrome(
        fig,
        f"Jaarkaart bezetting per station ({g_txt}): piekmaand is {piek_lbl}",
        f"Oranje stippellijn = 12-mnd gemiddelde L3 ({fmt_nl(l3_avg, 1)}%) · Rode lijn 100% = achterstand opbouw",
        height=445,
        margin_t=82,
        margin_b=105,
    )
    fig.update_layout(legend=dict(y=-0.28))
    _apply_periode_ticks(fig, periodes)
    fig.update_yaxes(title_text="Bezetting (%)", ticksuffix="%")
    return fig


def build_route_leadtime_plotly(route_summary: Dict[str, object], log_scale: bool = True) -> go.Figure:
    """Gestapelde doorlooptijd per processtap in werkdagen (wachten vs. bewerken vs. 24/7 zonder mensen)."""
    bdf: pd.DataFrame = route_summary["steps_df"]
    fig = go.Figure()
    if bdf.empty:
        return _apply_paac_chrome(fig, "Geen routedata")

    stappen = bdf["Stap"].tolist()
    wacht_d = [float(r["Wachten_u"]) / 8.0 for _, r in bdf.iterrows()]
    bew_mens_d = [
        (0.0 if r["Type"] == "24/7 zonder mensen" else max(0.0, float(r["Doorlooptijd_dagen"]) - float(r["Wachten_u"]) / 8.0))
        for _, r in bdf.iterrows()
    ]
    onbemand_d = [
        (float(r["Doorlooptijd_dagen"]) if r["Type"] == "24/7 zonder mensen" else 0.0)
        for _, r in bdf.iterrows()
    ]

    if log_scale:
        wacht_y = [v if v > 0 else None for v in wacht_d]
        bew_y = [v if v > 0 else None for v in bew_mens_d]
        onbemand_y = [v if v > 0 else None for v in onbemand_d]
    else:
        wacht_y, bew_y, onbemand_y = wacht_d, bew_mens_d, onbemand_d

    fig.add_trace(
        go.Bar(
            x=stappen,
            y=bew_y,
            name="Bewerken (werkdag = 8u)",
            marker_color=ui.PASTEL_BLUE,
            hovertemplate="<b>%{x}</b><br>Bewerken: %{y:.2f} werkdagen (à 8u)<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=stappen,
            y=onbemand_y,
            name="Drogen / Uitharden (24/7 = 24u/dag)",
            marker_color=ui.GREY_MID,
            hovertemplate="<b>%{x}</b><br>24/7 proces: %{y:.2f} etmalen (à 24u)<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=stappen,
            y=wacht_y,
            name="Wachten in de rij (werkdag = 8u)",
            marker_color=ui.PASTEL_ROSE,
            hovertemplate="<b>%{x}</b><br>Wachten: %{y:.2f} werkdagen (à 8u)<extra></extra>",
        )
    )

    fig.update_layout(barmode="stack")
    tot_d = float(route_summary["totaal_werkdagen"])
    w_d = float(route_summary["wachten_dagen"])
    _apply_paac_chrome(
        fig,
        f"Doorlooptijd van 1 productiepartij in {route_summary['periode']}: {fmt_dagen_uren(tot_d)} ({fmt_dagen_uren(w_d)} wachten)",
        "Productiepartij (P-nr · ~10 tafels naar voorraad, géén klantorder) · Werkuren à 8u/dag vs. 24/7 drogen à 24u/dag",
        height=445,
        margin_t=82,
        margin_b=118,
    )
    fig.update_layout(legend=dict(y=-0.34))
    fig.update_xaxes(tickangle=-25)
    if log_scale:
        fig.update_yaxes(
            type="log",
            dtick=1,
            minor=dict(ticks="", showgrid=False),
            title_text="Werkdagen in proces (log-schaal)",
        )
    else:
        fig.update_yaxes(type="linear", title_text="Werkdagen in proces")
    return fig


# ======================================================================
# ONDERDEEL 3 · RUIMTELIJKE VAKKEN (LITTLE VS PIEKDAG VS VAKGROOTTE)
# ======================================================================
def build_vak_capacity_plotly(vak_df: pd.DataFrame, growth_pct: float = 0.0) -> go.Figure:
    """Vergelijk per vloervak: Little daggemiddelde (m2), Piekdag nodig (m2) en Ingetekende vakcapaciteit (m2)."""
    fig = go.Figure()
    if vak_df.empty:
        return _apply_paac_chrome(fig, "Geen vakdata")

    vakken = vak_df["Vak"].tolist()
    piek_cols = [
        ui.CRIMSON if float(r["Piekdag_nodig_m2"]) > float(r["Vak_cap_m2"]) + 0.05 else ui.PASTEL_ROSE
        for _, r in vak_df.iterrows()
    ]

    fig.add_trace(
        go.Bar(
            x=vakken,
            y=vak_df["Little_gem_m2"],
            name="Little gemiddeld overdag (m²)",
            marker_color=ui.PASTEL_BLUE_SOFT,
            hovertemplate="<b>%{x}</b><br>Little gem.: %{y:.1f} m²<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=vakken,
            y=vak_df["Piekdag_nodig_m2"],
            name="Drukke piekdag nodig (m²)",
            marker_color=piek_cols,
            hovertemplate="<b>%{x}</b><br>Piekdag nodig: %{y:.1f} m²<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=vakken,
            y=vak_df["Vak_cap_m2"],
            mode="markers+lines",
            name="Jullie vakgrootte op plattegrond (m²)",
            line=dict(color=ui.INK, width=2.2, dash="dash"),
            marker=dict(symbol="line-ew-open", size=16, line=dict(width=3, color=ui.INK)),
            hovertemplate="<b>%{x}</b><br>Vakcapaciteit: %{y:.0f} m²<extra></extra>",
        )
    )

    fig.update_layout(barmode="group")
    g_txt = f"{growth_pct:+.1f}% groei".replace(".", ",")
    _apply_paac_chrome(
        fig,
        f"Wachtrij- en opslagvakken op de vloer ({g_txt}): past één drukke dag binnen jullie vakken?",
        "Zodra de roze/rode staaf boven het zwarte streepje uitkomt, staan er pallets op het gangpad of stopt de machine ervoor",
        height=445,
        margin_t=82,
        margin_b=115,
    )
    fig.update_layout(legend=dict(y=-0.30))
    fig.update_xaxes(tickangle=-25)
    fig.update_yaxes(title_text="Vloeroppervlak (m²)")
    return fig


# ======================================================================
# ONDERDEEL 4 · VALIDATIE ('KLOPT HET?': TWIN NAAST EVENTLOG)
# ======================================================================
def build_validation_comparison_plotly(val_df: pd.DataFrame, periode_lbl: str) -> go.Figure:
    """Twee-paneels vergelijking: Bezetting (%) en Wachttijd (werkuren) volgens Twin vs. MES Eventlog."""
    fig = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=("Bezetting per station (%)", "Gemiddelde wachttijd per partij (werkuren)"),
        horizontal_spacing=0.11,
    )
    if val_df.empty:
        return _apply_paac_chrome(fig, "Geen validatiedata")

    stations = val_df["Station"].tolist()

    # Links: Bezetting
    fig.add_trace(
        go.Bar(
            x=stations,
            y=val_df["Twin_bezetting_pct"],
            name="Digital Twin",
            marker_color=ui.PASTEL_BLUE,
            hovertemplate="<b>%{x}</b><br>Twin bezetting: %{y:.1f}%<extra></extra>",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Bar(
            x=stations,
            y=val_df["Eventlog_bezetting_pct"],
            name="MES Eventlog (werkelijk)",
            marker_color=ui.GREY_DARK,
            hovertemplate="<b>%{x}</b><br>Eventlog bezetting: %{y:.1f}%<extra></extra>",
        ),
        row=1,
        col=1,
    )

    # Rechts: Wachttijd (incl. ongekalibreerde c=1 referentie als stip)
    fig.add_trace(
        go.Bar(
            x=stations,
            y=val_df["Twin_wacht_u"],
            name="Digital Twin (gekalibreerd)",
            marker_color=ui.PASTEL_BLUE,
            showlegend=False,
            hovertemplate="<b>%{x}</b><br>Twin wachten: %{y:.2f} werkuren<extra></extra>",
        ),
        row=1,
        col=2,
    )
    fig.add_trace(
        go.Bar(
            x=stations,
            y=val_df["Eventlog_wacht_u"],
            name="MES Eventlog (werkelijk)",
            marker_color=ui.GREY_DARK,
            showlegend=False,
            hovertemplate="<b>%{x}</b><br>Eventlog wachten: %{y:.2f} werkuren<extra></extra>",
        ),
        row=1,
        col=2,
    )
    fig.add_trace(
        go.Scatter(
            x=stations,
            y=val_df["Formule_c1_wacht_u"],
            mode="markers",
            name="Standaardformule (spreiding c = 1)",
            marker=dict(size=9, color=ui.PASTEL_ROSE, symbol="diamond"),
            hovertemplate="<b>%{x}</b><br>Standaardformule (c=1): %{y:.2f} u<extra></extra>",
        ),
        row=1,
        col=2,
    )

    fig.update_layout(barmode="group")
    _apply_paac_chrome(
        fig,
        f"Validatie ({periode_lbl}): de Digital Twin volgt zowel bezetting als wachttijd uit de MES-eventlog",
        "Het verschil tussen de roze ruit (standaardformule c = 1) en de eventlog toont de echte spreidingsfactor op de vloer",
        height=445,
        margin_t=88,
        margin_b=105,
    )
    fig.update_layout(legend=dict(y=-0.26))
    fig.update_xaxes(tickangle=-20)
    fig.update_yaxes(title_text="Bezetting (%)", ticksuffix="%", row=1, col=1)
    fig.update_yaxes(title_text="Werkuren wachten", row=1, col=2)
    return fig


# ======================================================================
# ONDERDEEL 5 · GROEIKNOP & ECONOMISCH IDEAALPUNT-MODEL
# ======================================================================
def build_growth_thresholds_plotly(
    growth_res: Dict[str, object],
    current_growth: float,
) -> go.Figure:
    """Toon over de groeiknop (-15% tot +35%): Knelpunt-bezetting (%), Volste vloervak (%) en Doorlooptijd (dagen)."""
    cdf: pd.DataFrame = growth_res["curve_df"]
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    if cdf.empty:
        return _apply_paac_chrome(fig, "Geen groeicurve")

    fig.add_trace(
        go.Scatter(
            x=cdf["Groei_pct"],
            y=cdf["Max_bezetting_pct"],
            mode="lines",
            name="Knelpunt-station bezetting (%)",
            line=dict(color=ui.PASTEL_BLUE_DARK, width=2.8),
            hovertemplate="Groei %{x:+.1f}%<br>Knelpunt bezetting: %{y:.1f}%<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=cdf["Groei_pct"],
            y=cdf["Max_vak_vulling_pct"],
            mode="lines",
            name="Volste wachtrijvak op plattegrond (%)",
            line=dict(color=ui.PASTEL_ROSE, width=2.6, dash="dash"),
            hovertemplate="Groei %{x:+.1f}%<br>Volste vloervak: %{y:.1f}%<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=cdf["Groei_pct"],
            y=cdf["Doorlooptijd_werkdagen"],
            mode="lines",
            name="Totale partij-doorlooptijd (werkdagen, rechteras)",
            line=dict(color="#475569", width=2.1, dash="dot"),
            hovertemplate="Groei %{x:+.1f}%<br>Doorlooptijd: %{y:.1f} werkdagen<extra></extra>",
        ),
        secondary_y=True,
    )

    fig.add_hline(y=85.0, line_dash="dot", line_color="#B45309", line_width=1.1, secondary_y=False)
    fig.add_hline(y=100.0, line_dash="solid", line_color="#B91C1C", line_width=1.4, secondary_y=False)
    fig.add_vline(x=current_growth, line_dash="solid", line_color=ui.INK, line_width=2.0)

    g100 = growth_res["groei_100_pct"]
    gvak = growth_res["groei_vak_vol_pct"]
    sub_txt = f"Station 100% vast bij {g100:+.1f}% ({growth_res['station_100']})"
    if gvak is not None:
        sub_txt += f" · Vloervak '{growth_res['vak_vol_naam']}' stroomt over bij {gvak:+.1f}%"

    _apply_paac_chrome(
        fig,
        f"Effect van de Groeiknop in piekmaand {growth_res['ref_periode']} (zwarte lijn = huidige knop {current_growth:+.1f}%)",
        sub_txt.replace(".", ","),
        height=445,
        margin_t=82,
        margin_b=105,
    )
    fig.update_layout(legend=dict(y=-0.28))
    fig.update_xaxes(title_text="Vraaggroei (%)", ticksuffix="%")
    fig.update_yaxes(title_text="Bezetting / Vakvulling (%)", ticksuffix="%", range=[40, 165], secondary_y=False)
    fig.update_yaxes(title_text="Doorlooptijd (werkdagen)", secondary_y=True, showgrid=False)
    return fig


def build_ideal_growth_model_plotly(
    growth_res: Dict[str, object],
    current_growth: float,
) -> go.Figure:
    """Economisch optimalisatiemodel (Slide 18): Stilstands-/capaciteitskosten + Wacht-/vloerkosten = Totale ketenkost per tafel."""
    cdf: pd.DataFrame = growth_res["curve_df"]
    sub = cdf[(cdf["Groei_pct"] >= -15.0) & (cdf["Groei_pct"] <= 25.0)].copy()
    fig = go.Figure()
    if sub.empty:
        return _apply_paac_chrome(fig, "Geen kostencurve")

    fig.add_trace(
        go.Scatter(
            x=sub["Groei_pct"],
            y=sub["Cap_kost_per_tafel_EUR"],
            mode="lines",
            name="1 · Capaciteits- & energie-eenheidskost (€/tafel, daalt bij vulling)",
            line=dict(color=ui.GREY_DARK, width=2.0, dash="dash"),
            hovertemplate="Groei %{x:+.1f}%<br>Capaciteitskost: € %{y:.1f} / tafel<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=sub["Groei_pct"],
            y=sub["Wacht_kost_per_tafel_EUR"],
            mode="lines",
            name="2 · Wacht-, WIP- & gangpad-overloopkost (€/tafel, stijgt niet-lineair)",
            line=dict(color=ui.PASTEL_ROSE, width=2.2, dash="dot"),
            hovertemplate="Groei %{x:+.1f}%<br>Wacht-/overloopkost: € %{y:.1f} / tafel<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=sub["Groei_pct"],
            y=sub["Totale_kost_per_tafel_EUR"],
            mode="lines",
            name="Som: Totale ketenkost per tafel (€/tafel)",
            line=dict(color=ui.PASTEL_BLUE_DARK, width=3.1),
            hovertemplate="Groei %{x:+.1f}%<br><b>Totale ketenkost: € %{y:.1f} / tafel</b><extra></extra>",
        )
    )

    g_min = float(growth_res["ideaal_min_kost_groei_pct"])
    r_min = sub.iloc[(sub["Groei_pct"] - g_min).abs().argsort()[:1]]
    if len(r_min):
        fig.add_trace(
            go.Scatter(
                x=[float(r_min["Groei_pct"].iloc[0])],
                y=[float(r_min["Totale_kost_per_tafel_EUR"].iloc[0])],
                mode="markers",
                name=f"Laagste kostensom ({g_min:+.1f}% · bezetting {growth_res['ideaal_min_kost_bezetting_pct']:.0f}%)",
                marker=dict(size=12, color="#0F766E", symbol="star"),
            )
        )

    fig.add_vline(x=current_growth, line_dash="solid", line_color=ui.INK, line_width=1.8)
    _apply_paac_chrome(
        fig,
        "Model-zoeker Ideaal Punt: afweging tussen stilstandskosten en wacht-/overloopkosten",
        f"Laagste ketenkost/tafel bij {g_min:+.1f}% ({growth_res['ideaal_min_kost_bezetting_pct']:.1f}% bezetting op L3); "
        f"maximaal netto maandresultaat bij {growth_res['ideaal_max_winst_groei_pct']:+.1f}%".replace(".", ","),
        height=445,
        margin_t=82,
        margin_b=105,
    )
    fig.update_layout(legend=dict(y=-0.28))
    fig.update_xaxes(title_text=f"Vraaggroei t.o.v. piekmaand {growth_res['ref_periode']} (%)", ticksuffix="%")
    fig.update_yaxes(title_text="Kosten per tafel (€)", tickprefix="€ ")
    return fig
