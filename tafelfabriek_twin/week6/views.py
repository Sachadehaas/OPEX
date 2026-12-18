"""Plotly-visualisaties voor Week 6 (IST vs. SOLL Twin + Europese Verkoop- & Levertijdkaart)."""

from __future__ import annotations

import html
from typing import Dict

import pandas as pd
import plotly.graph_objects as go

from shared import ui_theme as ui
from week4.analytics import fmt_nl
from week5.views import _apply_paac_chrome, _apply_periode_ticks, fmt_dagen_uren


def _esc(val: object) -> str:
    return html.escape(str(val), quote=True)


def build_soll_flowchart_svg(res: Dict[str, object], sc: object) -> str:
    """Interactieve SOLL-flowchart op data, incl. gearceerde nieuwe afdeling L0 Plankenzagerij."""
    soll_m: pd.DataFrame = res["soll_monthly"]
    soll_p: str = str(res["soll_piek_periode"])
    sub = soll_m[(soll_m["Periode"] == soll_p) & (soll_m["Station"] != "Zagerij L1 (personeel totaal)")].set_index("Station")
    route_s = res["soll_route_piek"]

    def _bez(st_nm: str) -> str:
        if st_nm not in sub.index:
            return "-"
        return f"{fmt_nl(sub.loc[st_nm, 'Bezetting_pct'], 1)}% bez."

    def _wacht(st_nm: str) -> str:
        if st_nm not in sub.index:
            return "-"
        return f"{fmt_nl(sub.loc[st_nm, 'Wachten_werk_u'], 1)}u wacht"

    w, h = 1560, 490
    svg = [
        f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;height:auto;background:#FCFBF8;border:1px solid #E2E8F0;border-radius:8px;">',
        "<defs>",
        '<marker id="arr-soll" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        '<path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#475569"/></marker>',
        '<marker id="arr-teak" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        '<path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#0F766E"/></marker>',
        '<marker id="arr-en" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        '<path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#D97706"/></marker>',
        '<pattern id="fc-l0-hatch" width="8" height="8" patternTransform="rotate(45 0 0)" patternUnits="userSpaceOnUse">'
        '<line x1="0" y1="0" x2="0" y2="8" stroke="#0F766E" stroke-width="1.6"/></pattern>',
        "</defs>",
    ]

    # Gearceerde nieuwe afdeling L0 Plankenzagerij bovenaan (alleen voor Teak)
    if getattr(sc, "zelf_teak_zagen", True):
        svg.append(
            f'<rect x="176" y="18" width="1360" height="150" rx="8" fill="#ECFDF5" stroke="#0F766E" stroke-width="1.6" stroke-dasharray="6,3"/>'
            f'<rect x="176" y="18" width="1360" height="150" rx="8" fill="url(#fc-l0-hatch)" opacity="0.14"/>'
            f'<text x="192" y="42" font-size="13" font-weight="800" fill="#0F766E">'
            f'STROOM 1 · TEAK VIA NIEUWE L0 PLANKENZAGERIJ (GEARCEERD · 1,5× L1 = {res["l0_m2"]:.0f} m² · PLANK 200×20×26 · {_bez("L0 Plankenzagerij")})</text>'
        )
        l0_steps = [
            (192, 58, 295, 92, "L0.1 · Ontschorsen", "Alleen Teak-stammen", "Direct aan laaddock/gevel"),
            (520, 58, 305, 92, "L0.2 · Sorteren op diameter", "Buffer om omstellen te voorkomen", "Plankmaat 200 × 20 × 26 cm"),
            (858, 58, 295, 92, "L0.3 · Zagen & Schuren", "Planken op dikte & breedte", "Vóór-zagen uit stam voor Teak"),
            (1186, 58, 295, 92, "L0.4 · Afwerking (L0)", "Afgewerkte Teak-planken", f"Bespaart € {fmt_nl(res['teak_besparing_jr']/1000, 1)}k/jr inkoop"),
        ]
        for idx, (bx, by, bw, bh, title, sub1, sub2) in enumerate(l0_steps):
            svg.append(
                f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="6" fill="#FFFFFF" stroke="#0F766E" stroke-width="1.8"/>'
                f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="6" fill="url(#fc-l0-hatch)" opacity="0.12"/>'
                f'<text x="{bx + bw/2:.1f}" y="{by + 26}" font-size="13" font-weight="800" fill="#0F172A" text-anchor="middle">{_esc(title)}</text>'
                f'<text x="{bx + bw/2:.1f}" y="{by + 48}" font-size="11" font-weight="600" fill="#0F766E" text-anchor="middle">{_esc(sub1)}</text>'
                f'<text x="{bx + bw/2:.1f}" y="{by + 68}" font-size="10.5" fill="#475569" text-anchor="middle">{_esc(sub2)}</text>'
            )
            if idx < len(l0_steps) - 1:
                nx = l0_steps[idx + 1][0]
                svg.append(f'<line x1="{bx+bw}" y1="{by+bh/2}" x2="{nx-4}" y2="{by+bh/2}" stroke="#0F766E" stroke-width="2.2" marker-end="url(#arr-teak)"/>')

        # Pijl van Laaddock omhoog naar L0.1 (Stroom 1: alleen Teak)
        svg.append(
            '<polyline points="84,224 84,104 186,104" fill="none" stroke="#0F766E" stroke-width="2.4" marker-end="url(#arr-teak)"/>'
            '<rect x="26" y="138" width="116" height="32" rx="4" fill="#ECFDF5" stroke="#0F766E" stroke-width="1"/>'
            '<text x="84" y="152" font-size="10" font-weight="800" fill="#0F766E" text-anchor="middle">Stroom 1: Teak</text>'
            '<text x="84" y="164" font-size="9.5" font-weight="600" fill="#0F766E" text-anchor="middle">(stam → L0.1)</text>'
        )
        # Pijl van L0.4 Afwerking (L0) naar L1 Houtopslag beneden
        svg.append(
            '<polyline points="1481,104 1516,104 1516,192 248,192 248,218" fill="none" stroke="#0F766E" stroke-width="2.4" stroke-dasharray="6,3" marker-end="url(#arr-teak)"/>'
            '<rect x="640" y="181" width="210" height="20" rx="4" fill="#ECFDF5" stroke="#0F766E" stroke-width="0.9"/>'
            '<text x="745" y="195" font-size="10" font-weight="700" fill="#0F766E" text-anchor="middle">L0.4 Afwerking → L1 Houtopslag</text>'
        )
    else:
        svg.append(
            '<rect x="176" y="24" width="1360" height="60" rx="8" fill="#F8FAFC" stroke="#CBD5E1" stroke-dasharray="4,3"/>'
            '<text x="856" y="59" font-size="13" font-weight="700" fill="#64748B" text-anchor="middle">'
            'Eigen Plankenzagerij L0 staat UIT (alle houtsoorten gaan rechtstreeks van Laaddock naar Houtopslag)</text>'
        )

    # Hoofdfabriek SOLL (Laaddock -> Houtopslag -> L1 -> L2 -> L3 -> L4 -> Voorraad/Levering)
    svg.append(
        f'<text x="178" y="212" font-size="12.5" font-weight="800" fill="#1E293B">'
        f'STROOM 2 (EIKEN/NOTEN RECHTSTREEKS) &amp; HOOFDLIJN SOLL (PIEK {soll_p} · DOORLOOPTIJD {fmt_nl(route_s["totaal_werkdagen"], 1)} WERKDGN)</text>'
    )
    # Laaddock aanvoer-blok links + pijl direct naar Houtopslag
    svg.append(
        '<rect x="24" y="224" width="120" height="96" rx="6" fill="#EEF2FF" stroke="#25167A" stroke-width="2"/>'
        '<text x="84" y="258" font-size="12.5" font-weight="800" fill="#25167A" text-anchor="middle">Laaddock</text>'
        '<text x="84" y="278" font-size="10.5" font-weight="700" fill="#475569" text-anchor="middle">Aanvoer hout</text>'
        '<text x="84" y="296" font-size="9.5" fill="#475569" text-anchor="middle">(2 stromen)</text>'
        '<line x1="144" y1="272" x2="172" y2="272" stroke="#D97706" stroke-width="2.6" marker-end="url(#arr-en)"/>'
        '<text x="160" y="334" font-size="9.5" font-weight="800" fill="#B45309" text-anchor="middle">Stroom 2: Eiken/Noten →</text>'
    )
    main_steps = [
        (178, 224, 140, 96, "L1 · Houtopslag", "Eiken/Noten direct", "+ Teak vanuit L0.4"),
        (340, 224, 178, 96, "L1 · Afkort & Formaat", f"Afkort {_bez('Afkortzaag')}", f"Formaat {_bez('Formaatzaag')}"),
        (540, 224, 155, 96, "L1 · CNC-frees", _bez("CNC-frees"), _wacht("CNC-frees")),
        (717, 224, 170, 96, "L2 · Ketel & Droog", f"Ketel {_bez('Ketel')}", "48u droogkamer (24/7)"),
        (909, 224, 215, 96, "L3 · Afwerking (SOLL)", f"Bezetting: {_bez('Afwerking')}", f"{_wacht('Afwerking')} · rollerbaan ≤3m"),
        (1146, 224, 160, 96, "L4 · Meetbank", _bez("Meetbank"), _wacht("Meetbank")),
        (1328, 224, 208, 96, "Voorraad & Verzendzone", "Verruimde vakken", f"Netto marge {fmt_nl(res['soll_marge_pct'], 1)}%"),
    ]
    for idx, (bx, by, bw, bh, title, sub1, sub2) in enumerate(main_steps):
        is_l3 = "L3" in title
        fc = "#EFF6FF" if not is_l3 else ("#FEE2E2" if sub.loc["Afwerking", "Bezetting_pct"] > 100 else "#DBEAFE")
        sc_col = "#2B4C8C" if not is_l3 else ("#B91C1C" if sub.loc["Afwerking", "Bezetting_pct"] > 100 else "#1D4ED8")
        svg.append(
            f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="6" fill="{fc}" stroke="{sc_col}" stroke-width="1.8"/>'
            f'<text x="{bx + bw/2:.1f}" y="{by + 28}" font-size="12" font-weight="800" fill="#0F172A" text-anchor="middle">{_esc(title)}</text>'
            f'<text x="{bx + bw/2:.1f}" y="{by + 52}" font-size="10.5" font-weight="700" fill="{sc_col}" text-anchor="middle">{_esc(sub1)}</text>'
            f'<text x="{bx + bw/2:.1f}" y="{by + 72}" font-size="10" fill="#475569" text-anchor="middle">{_esc(sub2)}</text>'
        )
        if idx < len(main_steps) - 1:
            nx = main_steps[idx + 1][0]
            svg.append(f'<line x1="{bx+bw}" y1="{by+bh/2}" x2="{nx-4}" y2="{by+bh/2}" stroke="#475569" stroke-width="2" marker-end="url(#arr-soll)"/>')

    # Onderste strook: W6 Samenvatting ingrepen
    svg.append(
        f'<rect x="24" y="346" width="1512" height="122" rx="8" fill="#F8FAFC" stroke="#E2E8F0"/>'
        f'<text x="44" y="374" font-size="13" font-weight="800" fill="#0F172A">SOLL-ARCHITECTUUR SAMENVATTING (W6)</text>'
        f'<text x="44" y="400" font-size="12" fill="#334155">1. Ziekte &amp; Mensen (L3): +{sc.extra_fte_l3:.1f} vaste L3-FTE (via 1/(1−u)) + medewerkersonderzoek L3 + vooruit plannen = {"AAN" if sc.vooruit_plannen else "UIT"}</text>'
        f'<text x="44" y="424" font-size="12" fill="#0F766E" font-weight="700">2. Eigen Plankenzagerij L0 (W4 OF-2611-29 · {fmt_nl(res["teak_planken_now"],0)} pl.): vaste &amp; afschr. € {fmt_nl(res["l0_vaste_afschr_jr"],0)}/jr → netto Teak-voordeel +€ {fmt_nl(res["teak_besparing_jr"], 0)}/jr (− L3-loon € {fmt_nl(res["extra_personeelskosten_jaar"], 0)}/jr = {("+" if res["netto_marge_delta_jr"] >= 0 else "")}€ {fmt_nl(res["netto_marge_delta_jr"], 0)}/jr)</text>'
        f'<text x="44" y="448" font-size="12" fill="#334155">3. Ruimte &amp; Transport: {res["soll_spatial"]["n_rollerbanen"]} rollerbanen (≤3m), partijroute {res["soll_spatial"]["tot_partij_meters"]:.0f}m (IST {res["ist_spatial"]["tot_partij_meters"]:.0f}m), volste vak {res["soll_spatial"]["vak_df"]["Piek_vulling_pct"].max():.0f}%</text>'
    )
    svg.append("</svg>")
    return "\n".join(svg)


def build_soll_jaarkaart_plotly(soll_df: pd.DataFrame, growth_pct: float = 0.0) -> go.Figure:
    """Jaarkaart bezetting per station in SOLL (incl. L0 Plankenzagerij en de 3 L1-zaagmachines)."""
    sub = soll_df[soll_df["Station"] != "Zagerij L1 (personeel totaal)"].copy()
    fig = go.Figure()
    if sub.empty:
        return _apply_paac_chrome(fig, "Geen SOLL-maanddata")

    periodes = sorted(sub["Periode"].unique().tolist())
    series_cfg = [
        ("Afwerking", "Afwerking (L3 · SOLL)", ui.PASTEL_BLUE_DARK, 3.1, "solid"),
        ("L0 Plankenzagerij", "L0 Plankenzagerij (nieuw)", "#0F766E", 2.6, "dashdot"),
        ("CNC-frees", "Zagerij · CNC-frees", ui.PASTEL_BLUE, 2.1, "solid"),
        ("Formaatzaag", "Zagerij · Formaatzaag", ui.GREY_DARK, 1.7, "dot"),
        ("Afkortzaag", "Zagerij · Afkortzaag", ui.GREY_MID, 1.6, "dot"),
        ("Ketel", "Ketel (L2 persoonsuren)", ui.PASTEL_LAVENDER, 1.8, "dash"),
        ("Meetbank", "Meetbank (L4)", "#64748B", 1.6, "solid"),
    ]
    for st_key, lbl, col, width, dash in series_cfg:
        s_rows = sub[sub["Station"] == st_key]
        if s_rows.empty:
            continue
        s_df = s_rows.set_index("Periode")
        ys = [float(s_df.loc[p, "Bezetting_pct"]) if p in s_df.index else None for p in periodes]
        fig.add_trace(
            go.Scatter(
                x=periodes,
                y=ys,
                mode="lines+markers",
                name=lbl,
                line=dict(color=col, width=width, dash=dash),
                marker=dict(size=6 if st_key in ("Afwerking", "L0 Plankenzagerij") else 4.8, color=col),
                hovertemplate=f"<b>{lbl}</b> (%{{x}})<br>Bezetting: %{{y:.1f}}%<extra></extra>",
            )
        )

    l3_sub = sub[sub["Station"] == "Afwerking"]
    l3_avg = float(l3_sub["Bezetting_pct"].mean()) if not l3_sub.empty else 80.0
    piek_row = l3_sub.sort_values("Bezetting_pct", ascending=False).iloc[0] if not l3_sub.empty else None
    piek_lbl = f"{piek_row['Periode']} ({fmt_nl(piek_row['Bezetting_pct'], 1)}%)" if piek_row is not None else "-"
    fig.add_trace(
        go.Scatter(
            x=periodes,
            y=[l3_avg] * len(periodes),
            mode="lines",
            name=f"Gem. L3 SOLL ({fmt_nl(l3_avg, 1)}%)",
            line=dict(color="#B45309", width=1.8, dash="dash"),
        )
    )
    fig.add_hline(y=100.0, line_dash="solid", line_color="#B91C1C", line_width=1.4)

    g_txt = f"bij {growth_pct:+.1f}% groei".replace(".", ",")
    _apply_paac_chrome(
        fig,
        f"SOLL Jaarkaart per station ({g_txt}): piekmaand L3 is {piek_lbl}",
        f"Oranje stippellijn = 12-mnd gem. L3 SOLL ({fmt_nl(l3_avg, 1)}%) · Groene lijn = nieuwe L0 Plankenzagerij",
        height=445,
        margin_t=82,
        margin_b=105,
    )
    fig.update_layout(legend=dict(y=-0.28))
    _apply_periode_ticks(fig, periodes)
    fig.update_yaxes(title_text="Bezetting (%)", ticksuffix="%")
    return fig


def build_ist_vs_soll_l3_plotly(
    ist_df: pd.DataFrame,
    soll_df: pd.DataFrame,
    growth_pct: float,
) -> go.Figure:
    """12-maands bezettingsverloop op knelpunt Afwerking (L3): IST vs. SOLL."""
    i_l3 = ist_df[ist_df["Station"] == "Afwerking"].sort_values("Periode")
    s_l3 = soll_df[soll_df["Station"] == "Afwerking"].sort_values("Periode")
    periodes = i_l3["Periode"].tolist()

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=periodes,
            y=i_l3["Bezetting_pct"],
            mode="lines+markers",
            name="IST · Huidige fabriek (L3 Afwerking)",
            line=dict(color=ui.PASTEL_ROSE, width=2.8, dash="dash"),
            marker=dict(size=6, color=ui.PASTEL_ROSE),
            hovertemplate="<b>IST %{x}</b><br>L3 Bezetting: %{y:.1f}%<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=periodes,
            y=s_l3["Bezetting_pct"],
            mode="lines+markers",
            name="SOLL · Met adviezen (L3 Afwerking)",
            line=dict(color=ui.PASTEL_BLUE_DARK, width=3.1),
            marker=dict(size=6.5, color=ui.PASTEL_BLUE_DARK),
            hovertemplate="<b>SOLL %{x}</b><br>L3 Bezetting: %{y:.1f}%<extra></extra>",
        )
    )
    fig.add_hline(y=85.0, line_dash="dot", line_color="#B45309", line_width=1.2)
    fig.add_hline(y=100.0, line_dash="solid", line_color="#B91C1C", line_width=1.4)

    g_txt = f"{growth_pct:+.1f}% groei".replace(".", ",")
    _apply_paac_chrome(
        fig,
        f"Knelpunt Afwerking (L3) over 12 maanden ({g_txt}): IST vs. SOLL",
        "Vooruit plannen vult dalmaanden (<80%) op en haalt de voorjaarspieken (>100%) omlaag · Stippellijn = 85% grens",
        height=430,
        margin_t=82,
        margin_b=100,
    )
    fig.update_layout(legend=dict(y=-0.26))
    _apply_periode_ticks(fig, periodes)
    fig.update_yaxes(title_text="Bezetting L3 (%)", ticksuffix="%")
    return fig


def build_ist_vs_soll_stations_plotly(
    ist_df: pd.DataFrame,
    soll_df: pd.DataFrame,
    ist_piek: str,
    soll_piek: str,
) -> go.Figure:
    """Vergelijk piekbezetting van alle stations (incl. Zagerij L1) tussen IST en SOLL."""
    stations = ["Afkortzaag", "Formaatzaag", "CNC-frees", "Ketel", "Afwerking", "Meetbank"]
    i_sub = ist_df[(ist_df["Periode"] == ist_piek) & (ist_df["Station"].isin(stations))].set_index("Station")
    s_sub = soll_df[(soll_df["Periode"] == soll_piek) & (soll_df["Station"].isin(stations))].set_index("Station")

    i_vals = [float(i_sub.loc[s, "Bezetting_pct"]) if s in i_sub.index else 0.0 for s in stations]
    s_vals = [float(s_sub.loc[s, "Bezetting_pct"]) if s in s_sub.index else 0.0 for s in stations]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=stations,
            y=i_vals,
            name=f"IST (piek {ist_piek})",
            marker_color=ui.PASTEL_ROSE,
            text=[f"{v:.0f}%" for v in i_vals],
            textposition="outside",
            hovertemplate="<b>IST %{x}</b><br>Bezetting: %{y:.1f}%<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=stations,
            y=s_vals,
            name=f"SOLL (piek {soll_piek})",
            marker_color=ui.PASTEL_BLUE,
            text=[f"{v:.0f}%" for v in s_vals],
            textposition="outside",
            hovertemplate="<b>SOLL %{x}</b><br>Bezetting: %{y:.1f}%<extra></extra>",
        )
    )
    fig.add_hline(y=85.0, line_dash="dot", line_color="#B45309", line_width=1.2)
    fig.add_hline(y=100.0, line_dash="solid", line_color="#B91C1C", line_width=1.4)

    _apply_paac_chrome(
        fig,
        "Piekbezetting per station (IST vs. SOLL · incl. effect zelf Teak zagen)",
        "Toont of de Zagerij (Afkortzaag, Formaatzaag, CNC-frees) extra vraag + eigen Teak zagen aankan en hoeveel L3 daalt",
        height=430,
        margin_t=82,
        margin_b=100,
    )
    fig.update_layout(barmode="group", legend=dict(y=-0.26))
    fig.update_xaxes(tickangle=-20)
    fig.update_yaxes(title_text="Piekbezetting (%)", ticksuffix="%", range=[0, max(125.0, max(i_vals + s_vals) * 1.16)])
    return fig


def build_ist_vs_soll_leadtime_plotly(
    ist_route: Dict[str, object],
    soll_route: Dict[str, object],
    log_scale: bool = True,
) -> go.Figure:
    """Vergelijk totale doorlooptijd van 1 productiepartij per stap (werkdagen): IST vs. SOLL."""
    i_df: pd.DataFrame = ist_route["steps_df"].set_index("Stap")
    s_df: pd.DataFrame = soll_route["steps_df"].set_index("Stap")
    stappen = list(i_df.index)

    i_vals = [float(i_df.loc[st_nm, "Doorlooptijd_dagen"]) for st_nm in stappen]
    s_vals = [float(s_df.loc[st_nm, "Doorlooptijd_dagen"]) if st_nm in s_df.index else 0.0 for st_nm in stappen]
    i_wacht = [float(i_df.loc[st_nm, "Wachten_u"]) / 8.0 for st_nm in stappen]
    s_wacht = [float(s_df.loc[st_nm, "Wachten_u"]) / 8.0 if st_nm in s_df.index else 0.0 for st_nm in stappen]

    if log_scale:
        i_y = [v if v > 0 else None for v in i_vals]
        s_y = [v if v > 0 else None for v in s_vals]
    else:
        i_y, s_y = i_vals, s_vals

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=stappen,
            y=i_y,
            customdata=i_wacht,
            name=f"IST (piek {ist_route['periode']})",
            marker_color=ui.PASTEL_ROSE,
            text=[f"{v:.2f}d" if v < 1 else f"{v:.1f}d" for v in i_vals],
            textposition="outside",
            hovertemplate="<b>IST %{x}</b><br>Doorlooptijd: %{y:.2f} werkdagen<br>Waarvan wachten: %{customdata:.2f} werkdagen<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=stappen,
            y=s_y,
            customdata=s_wacht,
            name=f"SOLL (piek {soll_route['periode']})",
            marker_color=ui.PASTEL_BLUE,
            text=[f"{v:.2f}d" if v < 1 else f"{v:.1f}d" for v in s_vals],
            textposition="outside",
            hovertemplate="<b>SOLL %{x}</b><br>Doorlooptijd: %{y:.2f} werkdagen<br>Waarvan wachten: %{customdata:.2f} werkdagen<extra></extra>",
        )
    )

    ist_tot = float(ist_route["totaal_werkdagen"])
    soll_tot = float(soll_route["totaal_werkdagen"])
    daling_pct = ((ist_tot - soll_tot) / ist_tot * 100.0) if ist_tot > 0 else 0.0

    _apply_paac_chrome(
        fig,
        "Doorlooptijd van 1 productiepartij per stap (IST vs. SOLL)",
        f"IST ({ist_route['periode']}): {fmt_dagen_uren(ist_tot)} → SOLL ({soll_route['periode']}): {fmt_dagen_uren(soll_tot)} (−{fmt_nl(daling_pct, 0)}% doorlooptijd)",
        height=445,
        margin_t=82,
        margin_b=110,
    )
    fig.update_layout(barmode="group", legend=dict(y=-0.30))
    fig.update_xaxes(tickangle=-25)
    if log_scale:
        fig.update_yaxes(
            type="log",
            dtick=1,
            minor=dict(ticks="", showgrid=False),
            title_text="Werkdagen in proces (log-schaal)",
        )
    else:
        fig.update_yaxes(
            type="linear",
            title_text="Werkdagen in proces (à 8u)",
            range=[0, max(1.0, max(i_vals + s_vals) * 1.18)],
        )
    return fig


def build_ist_vs_soll_vakken_plotly(
    ist_sp: Dict[str, object],
    soll_sp: Dict[str, object],
) -> go.Figure:
    """Vergelijk piekdag-vulling (%) per wachtrijvak: IST (v1) vs. SOLL (met rollerbanen & verruimde vakken)."""
    i_df = ist_sp["vak_df"].set_index("id")
    s_df = soll_sp["vak_df"].set_index("id")
    ids = list(i_df.index)
    labels = [str(i_df.loc[i, "Vak"]) for i in ids]
    i_pct = [float(i_df.loc[i, "Piek_vulling_pct"]) for i in ids]
    s_pct = [float(s_df.loc[s, "Piek_vulling_pct"]) if s in s_df.index else 0.0 for s in ids]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=labels,
            y=i_pct,
            name="IST (Startopstelling v1)",
            marker_color=ui.PASTEL_ROSE,
            hovertemplate="<b>IST %{x}</b><br>Vulling: %{y:.0f}%<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=labels,
            y=s_pct,
            name="SOLL (Opgeschaalde vakken)",
            marker_color=ui.PASTEL_BLUE,
            hovertemplate="<b>SOLL %{x}</b><br>Vulling: %{y:.0f}%<extra></extra>",
        )
    )
    fig.add_hline(y=100.0, line_dash="solid", line_color="#B91C1C", line_width=1.4)

    _apply_paac_chrome(
        fig,
        "Ruimte opschalen op Opzet 3: vakvulling (%) op drukste dag (IST vs. SOLL)",
        "Boven de rode 100%-lijn staan pallets op het gangpad; in SOLL blijft elk vak ruim onder 100%",
        height=410,
        margin_t=82,
        margin_b=110,
    )
    fig.update_layout(barmode="group", legend=dict(y=-0.30))
    fig.update_xaxes(tickangle=-25)
    fig.update_yaxes(title_text="Vakvulling (%)", ticksuffix="%")
    return fig


def build_europe_sales_map_plotly(
    country_df: pd.DataFrame,
    metric_col: str = "Omzet_EUR",
) -> go.Figure:
    """Interactieve Europese Choropleth-kaart voor Sales, Marge, Aantallen of Levertijd (offline Plotly Natural Earth)."""
    df = country_df.copy()
    cfg = {
        "Omzet_EUR": ("Omzet (€)", "€ ", "", [[0.0, "#DBEAFE"], [0.5, "#60A5FA"], [1.0, "#1E3A8A"]]),
        "Marge_EUR": ("Werkelijke marge (€)", "€ ", "", [[0.0, "#DCFCE7"], [0.5, "#4ADE80"], [1.0, "#166534"]]),
        "Marge_pct": ("Marge (%)", "", "%", [[0.0, "#FEF3C7"], [0.5, "#86EFAC"], [1.0, "#15803D"]]),
        "Tafels_verkocht": ("Verkochte tafels", "", " tafels", [[0.0, "#DBEAFE"], [0.5, "#3B82F6"], [1.0, "#1E40AF"]]),
        "Te_laat_pct": ("% Klantorders te laat (MES)", "", "%", [[0.0, "#DCFCE7"], [0.5, "#F59E0B"], [1.0, "#B91C1C"]]),
        "Gem_verzend_na_vrd_d": ("Verzendtijd na voorraad (dgn)", "", " d", [[0.0, "#E0F2FE"], [0.5, "#F59E0B"], [1.0, "#B91C1C"]]),
    }
    title_m, pref, suff, cscale = cfg.get(metric_col, cfg["Omzet_EUR"])

    hover_texts = [
        f"<b>{r['Land']}</b> ({r['Regio']})<br>"
        f"Omzet: € {fmt_nl(r['Omzet_EUR'], 0)} · Marge: € {fmt_nl(r['Marge_EUR'], 0)} ({fmt_nl(r['Marge_pct'], 1)}%)<br>"
        f"Tafels verkocht: {fmt_nl(r['Tafels_verkocht'], 0)} · MES Orders: {int(r['Orders_MES'])}<br>"
        f"Te laat: {fmt_nl(r['Te_laat_pct'], 1)}% · Wacht vrd: {fmt_nl(r['Gem_wacht_voorraad_d'], 1)} d · Verzend: {fmt_nl(r['Gem_verzend_na_vrd_d'], 1)} d"
        for _, r in df.iterrows()
    ]

    fig = go.Figure()
    fig.add_trace(
        go.Choropleth(
            locations=df["ISO3"],
            z=df[metric_col],
            locationmode="ISO-3",
            colorscale=cscale,
            text=hover_texts,
            hoverinfo="text",
            marker_line_color="#FFFFFF",
            marker_line_width=1.2,
            colorbar=dict(title=title_m, thickness=14, len=0.72),
        )
    )
    # Bubble + korte landlabel op elk land zodat aantallen direct op de kaart zichtbaar zijn
    label_txt = []
    for _, r in df.iterrows():
        val = float(r[metric_col])
        if int(r["Klanten"]) == 0 and val == 0.0:
            v_str = "0 klanten"
        elif metric_col in ("Omzet_EUR", "Marge_EUR"):
            v_str = f"€{val/1000:.0f}k"
        elif metric_col == "Tafels_verkocht":
            v_str = f"{val:.0f}"
        elif metric_col in ("Te_laat_pct", "Marge_pct"):
            v_str = f"{val:.1f}%"
        else:
            v_str = f"{val:.1f}d"
        label_txt.append(f"{r['Land']} ({v_str})")

    fig.add_trace(
        go.Scattergeo(
            lat=df["Lat"],
            lon=df["Lon"],
            text=label_txt,
            mode="markers+text",
            marker=dict(size=7, color="#0F172A", line=dict(width=1, color="#FFFFFF")),
            textposition="top center",
            textfont=dict(size=10, color="#0F172A"),
            hovertext=hover_texts,
            hoverinfo="text",
            showlegend=False,
        )
    )

    fig.update_geos(
        scope="europe",
        showcoastlines=True,
        coastlinecolor="#CBD5E1",
        showland=True,
        landcolor="#F8FAFC",
        showcountries=True,
        countrycolor="#CBD5E1",
        projection_type="natural earth",
        lataxis_range=[35.5, 65.5],
        lonaxis_range=[-9.0, 29.0],
    )
    _apply_paac_chrome(
        fig,
        f"Europese verkoop- & levertijdkaart ({title_m})",
        "Beweeg over een land voor omzet, aantallen en de opsplitsing fabriekswachttijd vs. verzendtijd",
        height=495,
        margin_t=82,
        margin_b=20,
    )
    fig.update_layout(margin=dict(l=10, r=10, t=82, b=16))
    return fig


def build_leadtime_split_plotly(country_df: pd.DataFrame) -> go.Figure:
    """Gestapelde horizontale balk per land: Wachten op voorraad (fabriek) vs. Uit_voorraad -> Geleverd (vrachtwagen)."""
    df = country_df[country_df["Orders_MES"] > 0].sort_values("Gem_totale_doorloop_d", ascending=True).copy()
    labels = [f"{r['Land']} ({r['Te_laat_pct']:.0f}% te laat)" for _, r in df.iterrows()]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=labels,
            x=df["Gem_wacht_voorraad_d"],
            orientation="h",
            name="Besteld → Uit_voorraad (wachten op partij)",
            marker_color=ui.PASTEL_ROSE,
            hovertemplate="<b>%{y}</b><br>Wachten op voorraad: %{x:.1f} dgn<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            y=labels,
            x=df["Gem_verzend_na_vrd_d"],
            orientation="h",
            name="Uit_voorraad → Geleverd (vrachtwagen & verzendzone)",
            marker_color=ui.PASTEL_BLUE,
            hovertemplate="<b>%{y}</b><br>Verzenden na pick: %{x:.1f} dgn<extra></extra>",
        )
    )
    fig.update_layout(barmode="stack")
    _apply_paac_chrome(
        fig,
        "Waarom exportorders vaker te laat zijn: fabriekswacht + vrachtwagenfrequentie",
        "Blauw (Uit_voorraad → Geleverd) is in het buitenland ~2× zo lang door minder frequente export-ritten; roze is voorraadtekort",
        height=495,
        margin_t=82,
        margin_b=95,
    )
    fig.update_layout(legend=dict(y=-0.22))
    fig.update_xaxes(title_text="Gemiddelde kalenderdagen (Besteld → Geleverd)")
    return fig


def build_causality_matrix_plotly(causality_df: pd.DataFrame) -> go.Figure:
    """Vergelijk % te laat & doorlooptijd: Binnenland (NL) vs. Buitenland × Direct uit voorraad vs. Wachten op partij."""
    df = causality_df.copy()
    df["Groep"] = df["Scope"] + " · " + df["Voorraadstatus"]
    colors = [
        "#16A34A" if ("Binnenland" in g and "Direct" in g)
        else ("#F59E0B" if "Direct" in g else ui.PASTEL_ROSE)
        for g in df["Groep"]
    ]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df["Groep"],
            y=df["Te_laat_pct"],
            marker_color=colors,
            text=[f"{v:.1f}% te laat ({d:.1f} d)" for v, d in zip(df["Te_laat_pct"], df["Totale_doorloop_d"])],
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>Te laat: %{y:.1f}%<extra></extra>",
        )
    )
    _apply_paac_chrome(
        fig,
        "Causaliteitstest: Binnenland vs. Buitenland én effect van Direct uit voorraad",
        "Buitenland uit voorraad = 17,4% te laat (vrachtwagenfrequentie); niet op voorraad = 70–84% te laat (beide regio's)",
        height=390,
        margin_t=82,
        margin_b=95,
    )
    fig.update_xaxes(tickangle=-15)
    fig.update_yaxes(title_text="% Orders te laat (> 5 werkdagen)", ticksuffix="%", range=[0, 108])
    return fig
