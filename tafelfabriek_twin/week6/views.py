"""Plotly-visualisaties voor Week 6 (IST vs. SOLL Twin + Europese Verkoop- & Levertijdkaart)."""

from __future__ import annotations

from typing import Dict

import pandas as pd
import plotly.graph_objects as go

from shared import ui_theme as ui
from week4.analytics import fmt_nl
from week5.views import _apply_paac_chrome, _apply_periode_ticks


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
