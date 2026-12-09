"""PAAC (Presenting as a Consultant) Plotly-visualisaties voor Week 4.

Indeling & leesbaarheid:
- Rij 1: 2 brede grafieken naast elkaar; Rij 2: de 3e grafiek over de volle breedte eronder (en op Pagina 1 één grote grafiek).
- Grote, scherp leesbare legenda (12.5 px) direct boven het plotvlak onder de titel (valt nooit weg aan de onderkant).
- Pagina 1: Helder contrast 2025 (grijs) vs. 2026 (leiblauw & dieproze), '2025' i.p.v. 'VJ', marge-as 0–40% zonder decimalen.
- Pagina 2: 2 boven (Plankprijs + Houtmarge) + 1 breed onder (Teak-TCO staafdiagram met scherpe schaalverdeling).
- Pagina 3: 2 boven (ABC-focus + Voorraaddekking met streefband 1,0–1,5 mnd) + 1 breed onder (Teak-plankenbuffer).
- Pagina 4: De 2 originele plots terug op Rij 1 (Station-bezetting links + Afwezigheid vs. Invallers rechts) en de nieuwe tijdreeks (Knelpunt L3 afwezigheid × bezetting × voorraad over de tijd) breed daaronder op Rij 2.
"""

from __future__ import annotations

from typing import List, Sequence, Tuple

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from shared import ui_theme as ui
from week4.analytics import fmt_nl

_FONT = dict(family="Plus Jakarta Sans, Helvetica, Arial, sans-serif", color=ui.INK, size=12)
_AXIS_INK = "#1E293B"
_ROSE_STRONG = "#9E3B52"
_BLUE_STRONG = "#4A6FA5"

_NL_MONTHS = {
    "01": "jan",
    "02": "feb",
    "03": "mrt",
    "04": "apr",
    "05": "mei",
    "06": "jun",
    "07": "jul",
    "08": "aug",
    "09": "sep",
    "10": "okt",
    "11": "nov",
    "12": "dec",
}


def _fmt_periode_nl(p: str) -> str:
    parts = str(p).split("-")
    if len(parts) == 2:
        return f"{_NL_MONTHS.get(parts[1], parts[1])} '{parts[0][-2:]}"
    return str(p)


def _apply_periode_ticks(fig: go.Figure, periodes: Sequence[str]) -> None:
    uniq = sorted(dict.fromkeys(str(p) for p in periodes))
    if not uniq:
        return
    step = 1 if len(uniq) <= 10 else (2 if len(uniq) <= 15 else 3)
    idxs = list(range(0, len(uniq), step))
    if idxs[-1] != len(uniq) - 1:
        if len(uniq) - 1 - idxs[-1] == 1 and len(idxs) > 1:
            idxs[-1] = len(uniq) - 1
        else:
            idxs.append(len(uniq) - 1)
    vals = [uniq[i] for i in idxs]
    texts = [_fmt_periode_nl(v) for v in vals]
    fig.update_xaxes(
        tickmode="array",
        tickvals=vals,
        ticktext=texts,
        tickangle=0,
        tickfont=dict(size=11.5, color=_AXIS_INK),
    )


def _deoverlap_y(items: List[Tuple[str, float, str, bool]], min_gap: float) -> List[Tuple[str, float, str, bool]]:
    if len(items) <= 1:
        return items
    ordered = sorted(items, key=lambda x: x[1])
    ys = [x[1] for x in ordered]
    for i in range(1, len(ys)):
        if ys[i] - ys[i - 1] < min_gap:
            ys[i] = ys[i - 1] + min_gap
    return [(ordered[i][0], ys[i], ordered[i][2], ordered[i][3]) for i in range(len(ordered))]


def _paac_title(main: str, sub: str = "") -> dict:
    txt = f"<b>{main}</b>"
    if sub:
        txt += f"<br><span style='font-size:11.5px;color:#475569;font-weight:500'>{sub}</span>"
    return dict(
        text=txt,
        x=0.01,
        xanchor="left",
        y=0.97,
        yanchor="top",
        font=dict(size=13.5, color=ui.INK),
    )


def _apply_paac_chrome(
    fig: go.Figure,
    title: str,
    subtitle: str = "",
    height: int = 262,
    show_legend: bool = True,
    margin_l: int = 56,
    margin_r: int = 44,
    margin_t: int = 62,
    margin_b: int = 30,
) -> go.Figure:
    """Plaats grote, heldere legenda (12.5 px) BOVEN het plotvlak zodat niets wegvalt én hoogte compact blijft."""
    eff_t = margin_t
    if show_legend:
        eff_t = max(eff_t, 76 if subtitle else 62)
    else:
        eff_t = max(48, 56 if subtitle else 44)

    legend_cfg = dict(
        orientation="h",
        yanchor="bottom",
        y=1.02,
        xanchor="left",
        x=0.0,
        font=dict(size=12.5, color=ui.INK),
        bgcolor="rgba(255,255,255,0.0)",
        traceorder="normal",
        itemsizing="constant",
        itemclick="toggle",
        itemdoubleclick="toggleothers",
    )
    fig.update_layout(
        title=_paac_title(title, subtitle),
        font=_FONT,
        height=height,
        margin=dict(l=margin_l, r=margin_r, t=eff_t, b=margin_b),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        showlegend=show_legend,
        legend=legend_cfg,
        uniformtext=dict(minsize=10, mode="show"),
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor=ui.BORDER, font=dict(size=12, color=ui.INK)),
        separators=",.",
    )
    fig.update_xaxes(
        showgrid=False,
        zeroline=False,
        linecolor="#CBD5E1",
        tickfont=dict(size=11.5, color=_AXIS_INK),
        title_font=dict(size=11.5, color=_AXIS_INK),
    )
    fig.update_yaxes(
        gridcolor="#ECE9E2",
        zeroline=False,
        tickfont=dict(size=11.5, color=_AXIS_INK),
        title_font=dict(size=11.5, color=_AXIS_INK),
    )
    return fig


# ======================================================================
# PAGINA 1 · OVERZICHT (1 grote grafiek, 0–40% as, 0 decimalen, helder 2025 vs 2026)
# ======================================================================
def build_overview_trend_plotly(monthly: pd.DataFrame, compare_yoy: bool = True) -> go.Figure:
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    if monthly.empty:
        return _apply_paac_chrome(fig, "Geen maanddata in huidige selectie", height=430)

    has_both_years = {2025, 2026}.issubset(set(monthly["Jaar"].unique().tolist()))
    if compare_yoy and has_both_years:
        m25 = monthly[monthly["Jaar"] == 2025].set_index("Maand")
        m26 = monthly[monthly["Jaar"] == 2026].set_index("Maand")
        months = sorted(set(m25.index.tolist()) | set(m26.index.tolist()))
        x_lbls = [_NL_MONTHS.get(f"{int(m):02d}", str(m)) for m in months]

        omz_25 = [float(m25.loc[m, "Omzet"]) if m in m25.index else None for m in months]
        omz_26 = [float(m26.loc[m, "Omzet"]) if m in m26.index else None for m in months]
        mrg_25 = [float(m25.loc[m, "Werk_marge_pct"]) if m in m25.index else None for m in months]
        mrg_26 = [float(m26.loc[m, "Werk_marge_pct"]) if m in m26.index else None for m in months]

        fig.add_trace(
            go.Bar(
                x=x_lbls,
                y=omz_25,
                name="Omzet 2025 (€)",
                marker_color="#CBD5E1",
                marker_line=dict(color="#94A3B8", width=0.9),
                hovertemplate="<b>%{x} 2025</b><br>Omzet: € %{y:,.0f}<extra></extra>",
            ),
            secondary_y=False,
        )
        fig.add_trace(
            go.Bar(
                x=x_lbls,
                y=omz_26,
                name="Omzet 2026 (€)",
                marker_color=_BLUE_STRONG,
                hovertemplate="<b>%{x} 2026</b><br>Omzet: € %{y:,.0f}<extra></extra>",
            ),
            secondary_y=False,
        )
        fig.add_trace(
            go.Scatter(
                x=x_lbls,
                y=mrg_25,
                mode="lines+markers",
                name="Werkelijke marge 2025 (%)",
                line=dict(color="#475569", width=2.6, dash="dash"),
                marker=dict(size=6.5, color="#475569"),
                hovertemplate="<b>%{x} 2025</b><br>Werkelijke marge: %{y:.0f}%<extra></extra>",
            ),
            secondary_y=True,
        )
        fig.add_trace(
            go.Scatter(
                x=x_lbls,
                y=mrg_26,
                mode="lines+markers",
                name="Werkelijke marge 2026 (%)",
                line=dict(color=_ROSE_STRONG, width=3.6),
                marker=dict(size=7.5, color=_ROSE_STRONG),
                hovertemplate="<b>%{x} 2026</b><br>Werkelijke marge: %{y:.0f}%<extra></extra>",
            ),
            secondary_y=True,
        )
        _apply_paac_chrome(
            fig,
            "2026 tegenover 2025 per maand: omzet blijft stabiel, werkelijke brutomarge daalt",
            "",
            height=430,
            margin_l=64,
            margin_r=56,
            margin_t=68,
            margin_b=34,
        )
        fig.update_layout(barmode="group", bargap=0.22)
        fig.update_yaxes(title_text="Omzet (€)", gridcolor="#ECE9E2", secondary_y=False)
        fig.update_yaxes(
            title_text="Brutomarge (%)",
            range=[0, 40],
            dtick=10,
            tickformat=".0f",
            ticksuffix="%",
            showgrid=False,
            secondary_y=True,
        )
        return fig

    periodes = monthly["Periode"].tolist()
    bar_cols = [_BLUE_STRONG if str(p).startswith("2026") else "#CBD5E1" for p in periodes]
    fig.add_trace(
        go.Bar(
            x=periodes,
            y=monthly["Omzet"],
            name="Omzet (grijs = 2025, blauw = 2026)",
            marker_color=bar_cols,
            hovertemplate="<b>%{x}</b><br>Omzet: € %{y:,.0f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=periodes,
            y=monthly["Std_marge_pct"],
            mode="lines",
            name="Standaardmarge Finance (%)",
            line=dict(color="#475569", width=2.3, dash="dash"),
            hovertemplate="<b>%{x}</b><br>Standaardmarge: %{y:.0f}%<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.add_trace(
        go.Scatter(
            x=periodes,
            y=monthly["Werk_marge_pct"],
            mode="lines+markers",
            name="Werkelijke brutomarge (%)",
            line=dict(color=_ROSE_STRONG, width=3.6),
            marker=dict(size=6.5, color=_ROSE_STRONG),
            hovertemplate="<b>%{x}</b><br>Werkelijke marge: %{y:.0f}%<extra></extra>",
        ),
        secondary_y=True,
    )

    first_r = monthly.iloc[0]
    last_r = monthly.iloc[-1]
    fig.add_annotation(
        x=first_r["Periode"],
        y=float(first_r["Werk_marge_pct"]),
        yref="y2",
        text=f"<b>Start: {first_r['Werk_marge_pct']:.0f}%</b>",
        showarrow=False,
        yshift=15,
        xanchor="left",
        bgcolor="rgba(255,255,255,0.92)",
        font=dict(size=12, color=_ROSE_STRONG),
    )
    fig.add_annotation(
        x=last_r["Periode"],
        y=float(last_r["Werk_marge_pct"]),
        yref="y2",
        text=f"<b>Nu: {last_r['Werk_marge_pct']:.0f}%</b>",
        showarrow=False,
        yshift=-18,
        xanchor="right",
        bgcolor="rgba(255,255,255,0.92)",
        font=dict(size=12, color=_ROSE_STRONG),
    )

    _apply_paac_chrome(
        fig,
        "Doorlopende reeks (2025 → 2026): werkelijke brutomarge zakt weg onder de standaardmarge",
        "",
        height=430,
        margin_l=64,
        margin_r=56,
        margin_t=68,
        margin_b=34,
    )
    _apply_periode_ticks(fig, periodes)
    fig.update_yaxes(title_text="Omzet (€)", gridcolor="#ECE9E2", secondary_y=False)
    fig.update_yaxes(
        title_text="Brutomarge (%)",
        range=[0, 40],
        dtick=10,
        tickformat=".0f",
        ticksuffix="%",
        showgrid=False,
        secondary_y=True,
    )
    return fig


# ======================================================================
# PAGINA 2 · INKOOP (Rij 1: 2 plots naast elkaar · Rij 2: Teak-TCO breed eronder)
# ======================================================================
def build_inkoop_price_plotly(price_df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    if price_df.empty:
        return _apply_paac_chrome(fig, "Prijs per plank (EUR)")

    sup_deltas = {}
    for sup_lbl, grp in price_df.groupby("Leverancier"):
        g = grp.sort_values("Periode")
        p0 = float(g["Prijs_per_plank_EUR"].iloc[0])
        p1 = float(g["Prijs_per_plank_EUR"].iloc[-1])
        sup_deltas[str(sup_lbl)] = ((p1 - p0) / max(p0, 0.01) * 100.0, p0, p1, str(g["Materiaal"].iloc[0]))

    culprit_sup = max(sup_deltas.keys(), key=lambda k: sup_deltas[k][0])
    culprit_pct, _, culprit_end, culprit_mat = sup_deltas[culprit_sup]

    grey_legend_added = False
    other_ends = []
    for sup_lbl, grp in price_df.groupby("Leverancier"):
        if str(sup_lbl) == culprit_sup:
            continue
        g = grp.sort_values("Periode")
        mat = str(g["Materiaal"].iloc[0])
        other_ends.append(float(g["Prijs_per_plank_EUR"].iloc[-1]))
        fig.add_trace(
            go.Scatter(
                x=g["Periode"],
                y=g["Prijs_per_plank_EUR"],
                mode="lines",
                name="Overige 6 leveranciers (stabiel)",
                legendgroup="grey_suppliers",
                showlegend=not grey_legend_added,
                line=dict(color="#94A3B8", width=1.9),
                customdata=[[str(sup_lbl), mat]] * len(g),
                hovertemplate="<b>%{customdata[0]}</b> (%{customdata[1]})<br>%{x}: € %{y:.0f} / plank<extra></extra>",
            )
        )
        grey_legend_added = True

    g_cul = price_df[price_df["Leverancier"] == culprit_sup].sort_values("Periode")
    fig.add_trace(
        go.Scatter(
            x=g_cul["Periode"],
            y=g_cul["Prijs_per_plank_EUR"],
            mode="lines+markers",
            name=f"{culprit_sup} ({culprit_mat} +{culprit_pct:.0f}%)",
            line=dict(color=_ROSE_STRONG, width=3.3),
            marker=dict(size=6, color=_ROSE_STRONG),
            hovertemplate=f"<b>{culprit_sup}</b> ({culprit_mat})<br>%{{x}}: € %{{y:.2f}} / plank<extra></extra>",
        )
    )
    fig.add_annotation(
        x=g_cul["Periode"].iloc[-1],
        y=culprit_end,
        text=f"<b>€ {culprit_end:.0f} (+{culprit_pct:.0f}%)</b>",
        showarrow=False,
        xanchor="left",
        xshift=8,
        font=dict(size=11.5, color=_ROSE_STRONG),
    )

    max_y = float(price_df["Prijs_per_plank_EUR"].max())
    _apply_paac_chrome(
        fig,
        "Plankprijs: alleen Teak (De Waal) schiet +42% omhoog",
        "",
        height=258,
        margin_l=56,
        margin_r=95,
        margin_t=62,
        margin_b=28,
    )
    _apply_periode_ticks(fig, price_df["Periode"].tolist())
    fig.update_yaxes(title_text="EUR / plank", tickprefix="€ ", range=[0, max_y * 1.18])
    return fig


def build_margin_by_wood_plotly(marge_df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    if marge_df.empty:
        return _apply_paac_chrome(fig, "Brutomarge per houtsoort (%)")

    periodes = sorted(marge_df["Periode"].unique().tolist())
    end_margins = {
        str(mat): float(grp.sort_values("Periode")["Marge_pct"].tail(3).mean())
        for mat, grp in marge_df.groupby("Materiaal")
    }
    focus_wood = min(end_margins.keys(), key=lambda k: end_margins[k])
    grey_tones = ["#475569", "#94A3B8"]
    g_idx = 0
    right_labels: List[Tuple[str, float, str, bool]] = []

    for mat, grp in marge_df.groupby("Materiaal"):
        mat_s = str(mat)
        g = grp.sort_values("Periode")
        if mat_s == focus_wood:
            continue
        col = grey_tones[g_idx % len(grey_tones)]
        g_idx += 1
        end_y = float(g["Marge_pct"].iloc[-1])
        fig.add_trace(
            go.Scatter(
                x=g["Periode"],
                y=g["Marge_pct"],
                mode="lines",
                name=f"{mat_s} (stabiel)",
                line=dict(color=col, width=2.2),
                hovertemplate=f"<b>{mat_s}</b><br>%{{x}}: %{{y:.0f}}% marge<extra></extra>",
            )
        )
        right_labels.append((f"{mat_s} {end_y:.0f}%", end_y, _AXIS_INK, False))

    g_foc = marge_df[marge_df["Materiaal"] == focus_wood].sort_values("Periode")
    end_val = float(g_foc["Marge_pct"].iloc[-1])
    fig.add_trace(
        go.Scatter(
            x=g_foc["Periode"],
            y=g_foc["Marge_pct"],
            mode="lines+markers",
            name=f"{focus_wood} (margelek)",
            line=dict(color=_ROSE_STRONG, width=3.3),
            marker=dict(size=6, color=_ROSE_STRONG),
            hovertemplate=f"<b>{focus_wood}</b><br>%{{x}}: %{{y:.0f}}% marge<extra></extra>",
        )
    )
    right_labels.append((f"{focus_wood} {end_val:.0f}%", end_val, _ROSE_STRONG, True))

    last_x = periodes[-1]
    for txt, adj_y, col, is_bold in _deoverlap_y(right_labels, min_gap=4.5):
        fig.add_annotation(
            x=last_x,
            y=adj_y,
            text=f"<b>{txt}</b>" if is_bold else txt,
            showarrow=False,
            xanchor="left",
            xshift=8,
            font=dict(size=11.5, color=col),
        )

    _apply_paac_chrome(
        fig,
        f"Brutomarge per houtsoort: alleen {focus_wood} zakt naar 13%",
        "",
        height=258,
        margin_l=54,
        margin_r=92,
        margin_t=62,
        margin_b=28,
    )
    _apply_periode_ticks(fig, periodes)
    fig.update_yaxes(title_text="Marge (%)", range=[0, 40], dtick=10, tickformat=".0f", ticksuffix="%")
    return fig


def build_offerte_tco_plotly(tco_df: pd.DataFrame, focus_teak: bool = True) -> go.Figure:
    """Pagina 2 Rij 2 (volle breedte): Teak-TCO staafdiagram met scherpe schaalverdeling en duidelijke legenda."""
    if tco_df.empty:
        return _apply_paac_chrome(go.Figure(), "Offertes op totale jaarkosten (TCO)", height=238)

    df = tco_df[tco_df["Houtsoort"] == "Teak"].copy() if focus_teak else tco_df.copy()
    df = df.sort_values("Jaarkosten_TCO_EUR", ascending=True).reset_index(drop=True)

    short_map = {
        "Westerwald Holzhandel GmbH": "Westerwald",
        "Houtgroothandel Lindeboom B.V.": "Lindeboom B.V.",
        "Pacific Timber Trading Inc.": "Pacific Timber (VS)",
        "De Tafelfabriek (zelf)": "Zelf Teak zagen (eigen hal)",
        "Legnami del Friuli S.r.l.": "Legnami (IT)",
        "De Waal Houtimport": "De Waal Houtimport",
    }

    labels, plank_cols, fixed_cols, out_texts = [], [], [], []
    for _, r in df.iterrows():
        raw_sup = str(r["Aanbieder"]).replace("Huidig: ", "")
        clean_sup = short_map.get(raw_sup, raw_sup[:22])
        is_cur = bool(r.get("Is_huidig", False))
        is_rec = bool(r.get("Aanbevolen", False))
        oid_s = "Huidig contract" if is_cur else str(r["OfferteID"])
        labels.append(f"<b>{clean_sup}</b> ({oid_s})" if (is_rec or is_cur) else f"{clean_sup} ({oid_s})")

        tco_k = round(float(r["Jaarkosten_TCO_EUR"]) / 1000.0)
        diff_k = round(float(r["Verschil_vs_huidig_EUR"]) / 1000.0)
        if is_rec:
            plank_cols.append(_BLUE_STRONG)
            fixed_cols.append("#8FAADC")
            out_texts.append(f"<b>€ {tco_k}k / jr  (aanbevolen: bespaart € {abs(diff_k)}k/jr)</b>")
        elif is_cur:
            plank_cols.append(_ROSE_STRONG)
            fixed_cols.append("#D4A5B0")
            out_texts.append(f"<b>€ {tco_k}k / jr  (huidige prijs De Waal)</b>")
        else:
            plank_cols.append("#CBD5E1")
            fixed_cols.append("#94A3B8")
            out_texts.append(f"€ {tco_k}k / jr  (−€ {abs(diff_k)}k)")

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=labels,
            x=df["Plankkosten_EUR"],
            name="Variabele Teak-plankkosten (€/jr)",
            orientation="h",
            marker_color=plank_cols,
            hovertemplate="%{y}<br>Variabele plankkosten: <b>€ %{x:,.0f}/jr</b><extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            y=labels,
            x=df["Vaste_en_afschrijving_EUR"],
            name="Vaste kosten & afschrijving (€/jr, excl. € 26k sunk cost)",
            orientation="h",
            marker_color=fixed_cols,
            text=out_texts,
            textposition="outside",
            textfont=dict(size=11.5, color=ui.INK),
            cliponaxis=False,
            hovertemplate="%{y}<br>Vast & afschrijving: <b>€ %{x:,.0f}/jr</b><extra></extra>",
        )
    )

    max_x = float(df["Jaarkosten_TCO_EUR"].max())
    _apply_paac_chrome(
        fig,
        "Teak-offertes op totale jaarkosten (TCO · 3.200 planken/jr): zelf Teak zagen bespaart € 58k per jaar",
        "",
        height=238,
        show_legend=True,
        margin_l=245,
        margin_r=230,
        margin_t=62,
        margin_b=26,
    )
    fig.update_layout(barmode="stack", bargap=0.25)
    fig.update_xaxes(
        tickprefix="€ ",
        range=[0, max_x * 1.28],
        showgrid=True,
        gridcolor="#ECE9E2",
    )
    fig.update_yaxes(showgrid=False, tickfont=dict(size=11.5, color=ui.INK))
    return fig


# ======================================================================
# PAGINA 3 · VOORRAAD (Rij 1: 2 plots naast elkaar · Rij 2: Planken breed eronder)
# ======================================================================
def build_abc_pareto_plotly(abc_df: pd.DataFrame) -> go.Figure:
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    if abc_df.empty:
        return _apply_paac_chrome(fig, "ABC-omzetverdeling")

    for cls_name, lbl, col in [
        ("A", "A-artikelen (80% kernomzet)", _BLUE_STRONG),
        ("B", "B-artikelen (15%)", "#94A3B8"),
        ("C", "C-artikelen (5%)", "#CBD5E1"),
    ]:
        sub = abc_df[abc_df["ABC_klasse"] == cls_name]
        if sub.empty:
            continue
        fig.add_trace(
            go.Bar(
                x=sub["StockCode"],
                y=sub["Omzet"],
                name=lbl,
                marker_color=col,
                text=[f"€ {v/1000:.0f}k" for v in sub["Omzet"]],
                textposition="outside",
                textfont=dict(size=10.5, color=_AXIS_INK),
                cliponaxis=False,
                hovertemplate=f"<b>%{{x}}</b> (Klasse {cls_name})<br>Omzet: € %{{y:,.0f}}<extra></extra>",
            ),
            secondary_y=False,
        )

    codes = abc_df["StockCode"].tolist()
    fig.add_trace(
        go.Scatter(
            x=codes,
            y=abc_df["Cum_omzet_pct"],
            mode="lines+markers",
            name="Cumulatief omzetaandeel (%)",
            line=dict(color=ui.INK, width=2.4),
            marker=dict(size=5.5, color=ui.INK),
            hovertemplate="<b>%{x}</b><br>Cumulatief: %{y:.0f}%<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.add_hline(y=80.0, line_dash="dot", line_color="#64748B", line_width=1.4, secondary_y=True)

    max_rev = float(abc_df["Omzet"].max())
    _apply_paac_chrome(
        fig,
        "ABC-focus: 5 A-tafels dragen 80% van de omzet (prioriteit voor service)",
        "",
        height=262,
        margin_l=58,
        margin_r=46,
        margin_t=62,
        margin_b=30,
    )
    fig.update_xaxes(categoryorder="array", categoryarray=codes, tickangle=-20, tickfont=dict(size=11, color=ui.INK))
    fig.update_yaxes(title_text="Omzet (€)", range=[0, max_rev * 1.24], gridcolor="#ECE9E2", secondary_y=False)
    fig.update_yaxes(title_text="Cum. (%)", ticksuffix="%", range=[0, 110], dtick=25, showgrid=False, secondary_y=True)
    return fig


def build_coverage_plotly(abc_df: pd.DataFrame) -> go.Figure:
    if abc_df.empty:
        return _apply_paac_chrome(go.Figure(), "Voorraaddekking gereed product")

    df = abc_df.sort_values("Dekking_maanden", ascending=True).reset_index(drop=True)
    y_labels = [f"<b>{r['StockCode']}</b> ({r['ABC_klasse']})" for _, r in df.iterrows()]
    cols, bar_texts = [], []
    for _, r in df.iterrows():
        m_nul = int(r["Maanden_nul"])
        dek = float(r["Dekking_maanden"])
        dek_s = fmt_nl(dek, 1)
        if m_nul > 0:
            cols.append(_ROSE_STRONG)
            bar_texts.append(f"<b>{dek_s} mnd ({m_nul}× niet op voorraad!)</b>")
        elif dek > 2.0:
            cols.append("#475569")
            bar_texts.append(f"<b>{dek_s} mnd (te hoog: kapitaal vast)</b>")
        else:
            cols.append("#CBD5E1")
            bar_texts.append(f"{dek_s} mnd")

    fig = go.Figure()
    fig.add_vrect(x0=1.0, x1=1.5, fillcolor="#DCE7F3", opacity=0.52, layer="below", line_width=0)
    fig.add_trace(
        go.Bar(
            y=y_labels,
            x=df["Dekking_maanden"],
            orientation="h",
            marker_color=cols,
            text=bar_texts,
            textfont=dict(size=10.8, color=ui.INK),
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}<br>Dekking: <b>%{x:.2f} maanden</b> (streefdoel 1,0–1,5 mnd)<extra></extra>",
            showlegend=False,
        )
    )
    for leg_lbl, leg_col in [
        ("Stockout gehad (voorraad = 0)", _ROSE_STRONG),
        ("Doelband (1,0–1,5 mnd)", "#8FB1D4"),
        ("Te hoog (>2,0 mnd)", "#475569"),
    ]:
        fig.add_trace(
            go.Scatter(
                x=[None],
                y=[None],
                mode="markers",
                marker=dict(size=11, symbol="square", color=leg_col),
                name=leg_lbl,
            )
        )

    max_x = max(float(df["Dekking_maanden"].max()), 2.0)
    _apply_paac_chrome(
        fig,
        "Toetsing aan voorraaddoel: Teak A-tafel BT-TE 3× op 0, C-tafel ST-TE te hoog",
        "",
        height=262,
        show_legend=True,
        margin_l=90,
        margin_r=175,
        margin_t=62,
        margin_b=28,
    )
    fig.update_layout(bargap=0.20)
    fig.update_xaxes(range=[0, max_x * 1.40], showgrid=True, gridcolor="#ECE9E2")
    fig.update_yaxes(showgrid=False, tickfont=dict(size=10.8, color=ui.INK))
    return fig


def build_planken_weeks_plotly(planken_df: pd.DataFrame) -> go.Figure:
    """Pagina 3 Rij 2 (volle breedte): Grondstofvoorraad planken met focus op Teak (overbrugging 4 mnd opstart zagerij)."""
    if planken_df.empty:
        return _apply_paac_chrome(go.Figure(), "Grondstofvoorraad in weken", height=224)

    wood_ord = {"Eiken": 0, "Noten": 1, "Teak": 2}
    df = planken_df.copy()
    df["_ord"] = df["Materiaal"].map(lambda m: wood_ord.get(str(m), 0))
    df = df.sort_values("_ord").reset_index(drop=True)

    y_lbls, cols, texts, target_wks = [], [], [], []
    for _, r in df.iterrows():
        mat = str(r["Materiaal"])
        dek_w = float(r["Dekking_weken"])
        lt_w = float(r.get("Levertijd_weken", 2.0))
        if mat == "Teak":
            y_lbls.append(f"<b>Teak ({r['GrondstofID']}) — focus</b>")
            cols.append(_ROSE_STRONG)
            target_wks.append(17.0)
            texts.append(f"<b>{dek_w:.1f} weken nu  (17 wkn / 4 mnd nodig voor opstart eigen Teak-zagerij!)</b>")
        else:
            y_lbls.append(f"{mat} ({r['GrondstofID']})")
            cols.append("#CBD5E1")
            target_wks.append(lt_w)
            texts.append(f"{dek_w:.1f} weken nu  (max. leverancierslevertijd: {lt_w:.1f} wkn)")

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=y_lbls,
            x=df["Dekking_weken"],
            name="Huidige plankenvoorraad (weken verbruik)",
            orientation="h",
            width=0.50,
            marker_color=cols,
            text=texts,
            textfont=dict(size=11.5, color=ui.INK),
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}<br>Voorraaddekking: <b>%{x:.1f} weken</b><extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            y=y_lbls,
            x=target_wks,
            mode="markers",
            name="Benodigde overbrugging / max. levertijd (weken)",
            marker=dict(symbol="line-ns-open", size=22, line=dict(width=3.2, color=ui.INK)),
            hovertemplate="%{y}<br>Benodigd: <b>%{x:.1f} weken</b><extra></extra>",
        )
    )

    max_x = max(float(df["Dekking_weken"].max()), 18.0)
    _apply_paac_chrome(
        fig,
        "Plankenvoorraad (focus Teak): huidige 6,5 weken Teak overbrugt de 4 maanden (17 wkn) opstart van eigen zagerij niet",
        "",
        height=224,
        margin_l=165,
        margin_r=315,
        margin_t=60,
        margin_b=26,
    )
    fig.update_xaxes(range=[0, max_x * 1.48], showgrid=True, gridcolor="#ECE9E2")
    fig.update_yaxes(showgrid=False, tickfont=dict(size=11.5, color=ui.INK))
    return fig


# ======================================================================
# PAGINA 4 · CAPACITEIT
# Rij 1: DE TWEE ORIGINELE PLOTS TERUG (Station-bezetting links + Afwezigheid vs Invallers rechts)
# Rij 2: DE NIEUWE TIJDREEKS BREED ERONDER (Knelpunt L3 afwezigheid × bezetting × voorraad over de tijd)
# ======================================================================
def build_station_capacity_plotly(st_df: pd.DataFrame) -> go.Figure:
    """Pagina 4 Rij 1 Links (originele plot terug!): Bezetting per station — 3 stations in grijs, knelpunt L3 in roos."""
    if st_df.empty:
        return _apply_paac_chrome(go.Figure(), "Station-bezetting (%)")

    df = st_df.sort_values("ProductielijnID").reset_index(drop=True)
    top_id = str(df.sort_values("Bezetting_pct", ascending=False).iloc[0]["ProductielijnID"])
    lbls = [f"<b>{r['ProductielijnID']}</b> · {r['Productielijn']}" for _, r in df.iterrows()]
    cols = [_ROSE_STRONG if str(r["ProductielijnID"]) == top_id else "#94A3B8" for _, r in df.iterrows()]
    txts = [
        f"<b>{r['Bezetting_pct']:.0f}%</b>" if str(r["ProductielijnID"]) == top_id else f"{r['Bezetting_pct']:.0f}%"
        for _, r in df.iterrows()
    ]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=lbls,
            y=df["Bezetting_pct"],
            name="Station-bezetting (%)",
            width=0.50,
            marker_color=cols,
            text=txts,
            textfont=dict(size=12, color=ui.INK),
            textposition="outside",
            cliponaxis=False,
            customdata=df[["Afkeur_pct", "Aantal_goed", "Max_output_tafels"]],
            hovertemplate=(
                "%{x}<br>Bezetting: <b>%{y:.1f}%</b><br>"
                "Output: %{customdata[1]:,.0f} / %{customdata[2]:,.0f} tafels · Afkeur: %{customdata[0]:.2f}%<extra></extra>"
            ),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=lbls,
            y=[80.0] * len(lbls),
            mode="lines",
            name="Knelpuntgrens (80%)",
            line=dict(color="#475569", width=1.8, dash="dot"),
            hoverinfo="skip",
        )
    )
    max_y = max(float(df["Bezetting_pct"].max()), 95.0)
    _apply_paac_chrome(
        fig,
        "Bezetting per station: alleen L3 Afwerking is het knelpunt",
        "",
        height=256,
        show_legend=True,
        margin_l=54,
        margin_r=24,
        margin_t=62,
        margin_b=28,
    )
    fig.update_xaxes(tickfont=dict(size=11.5, color=ui.INK))
    fig.update_yaxes(title_text="Bezetting (%)", ticksuffix="%", range=[0, max_y * 1.24])
    return fig


def build_absence_vs_temps_plotly(st_df: pd.DataFrame) -> go.Figure:
    """Pagina 4 Rij 1 Rechts (originele plot terug!): Afwezigheidsuren vs. ingehuurde invaller-uren per station."""
    if st_df.empty:
        return _apply_paac_chrome(go.Figure(), "Afwezigheid vs. invallers (uren)")

    df = st_df.sort_values("ProductielijnID").reset_index(drop=True)
    lbls = [f"<b>{r['ProductielijnID']}</b> · {r['Productielijn']}" for _, r in df.iterrows()]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Afwezigheid (uren)",
            x=lbls,
            y=df["Afwezig_uren"],
            marker_color="#94A3B8",
            text=[f"{fmt_nl(v)}u" for v in df["Afwezig_uren"]],
            textfont=dict(size=11.5, color=ui.INK),
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{x}<br>Afwezigheid: <b>%{y:,.0f} uur</b><extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Ingehuurde invallers (uren · € 28/u)",
            x=lbls,
            y=df["Invaller_uren"],
            marker_color=_BLUE_STRONG,
            text=[f"<b>{fmt_nl(v)}u</b>" for v in df["Invaller_uren"]],
            textfont=dict(size=11.5, color=_BLUE_STRONG),
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{x}<br>Invallers: <b>%{y:,.0f} uur</b> (€ 28/u)<extra></extra>",
        )
    )
    max_y = max(float(df["Afwezig_uren"].max()), float(df["Invaller_uren"].max()), 500.0)
    _apply_paac_chrome(
        fig,
        "Inhuur-mismatch: 0u opvang op L3, ruim 2.100u op L1 & L2",
        "",
        height=256,
        show_legend=True,
        margin_l=56,
        margin_r=24,
        margin_t=62,
        margin_b=28,
    )
    fig.update_layout(barmode="group", bargap=0.24)
    fig.update_xaxes(tickfont=dict(size=11.5, color=ui.INK))
    fig.update_yaxes(title_text="Uren", range=[0, max_y * 1.28])
    return fig


def build_l3_bottleneck_over_time_plotly(ts_df: pd.DataFrame) -> go.Figure:
    """Pagina 4 Rij 2 (volle breedte onder de twee originele plots):
    Knelpunt L3 over de tijd: Afwezigheid -> Bezetting >100% -> Voorraad zakt weg met stockouts.
    """
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    if ts_df.empty:
        return _apply_paac_chrome(fig, "Knelpunt L3 over de tijd", height=240)

    periodes = ts_df["Periode"].tolist()

    fig.add_trace(
        go.Bar(
            x=periodes,
            y=ts_df["L3_afwezig_uren"],
            name="Afwezigheid L3 (uren/mnd · 0u inval)",
            marker_color="#CBD5E1",
            width=0.45,
            hovertemplate="<b>%{x}</b><br>Afwezig op L3: <b>%{y:.0f} uur</b> (0u invallers)<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.add_trace(
        go.Scatter(
            x=periodes,
            y=ts_df["L3_bezetting_pct"],
            mode="lines+markers",
            name="Bezetting L3 Afwerking (%, linkeras)",
            line=dict(color=_ROSE_STRONG, width=3.3),
            marker=dict(size=6.5, color=_ROSE_STRONG),
            hovertemplate="<b>%{x}</b><br>Bezetting L3: <b>%{y:.0f}%</b><extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=periodes,
            y=ts_df["Voorraad_gereed_stuks"],
            mode="lines+markers",
            name="Voorraad gereed product (stuks, rechteras)",
            line=dict(color=_BLUE_STRONG, width=2.9),
            marker=dict(size=6, color=_BLUE_STRONG),
            hovertemplate="<b>%{x}</b><br>Eindvoorraad gereed: <b>%{y:.0f} tafels</b><extra></extra>",
        ),
        secondary_y=True,
    )

    so_rows = ts_df[ts_df["Stockout_skus"] > 0]
    if not so_rows.empty:
        fig.add_trace(
            go.Scatter(
                x=so_rows["Periode"],
                y=so_rows["Voorraad_gereed_stuks"],
                mode="markers+text",
                name="Stockout (SKU voorraad = 0)",
                marker=dict(size=12, symbol="diamond", color="#B91C1C", line=dict(width=1.5, color="#FFFFFF")),
                text=[f"<b>{int(v)} st (stockout)</b>" for v in so_rows["Voorraad_gereed_stuks"]],
                textposition="bottom center",
                textfont=dict(size=11, color="#B91C1C"),
                hovertemplate="<b>%{x} · STOCKOUT</b><br>Voorraad zakt naar %{y:.0f} tafels<extra></extra>",
            ),
            secondary_y=True,
        )

    fig.add_hline(y=100.0, line_dash="dash", line_color="#B91C1C", line_width=1.3, secondary_y=False)

    max_right = max(
        float(ts_df["L3_afwezig_uren"].max()),
        float(ts_df["Voorraad_gereed_stuks"].max()),
        200.0,
    )
    _apply_paac_chrome(
        fig,
        "Over de tijd (L3 Afwerking): verzuimpieken zonder invallers duwen bezetting >100% en halveren direct de voorraad",
        "",
        height=240,
        margin_l=56,
        margin_r=60,
        margin_t=62,
        margin_b=28,
    )
    _apply_periode_ticks(fig, periodes)
    fig.update_yaxes(title_text="Bezetting L3 (%)", range=[0, 135], dtick=25, tickformat=".0f", ticksuffix="%", secondary_y=False)
    fig.update_yaxes(title_text="Verzuim (u) / Voorraad (st)", range=[0, max_right * 1.18], showgrid=False, secondary_y=True)
    return fig
