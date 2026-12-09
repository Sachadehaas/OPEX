"""PAAC (Presenting as a Consultant) Plotly-visualisaties voor Week 4 (verwerkt met docentfeedback).

Verwerkte feedbackpunten:
- One-screen lay-out (compacte hoogtes ~310-320 px zodat Pagina 1 t/m 4 zonder scrollen op één scherm passen).
- Pagina 1: Duidelijk kleurcontrast 2026 vs. 2025, '2025' i.p.v. 'VJ', brutomarge-as eerlijk op 0–40% en 0 decimalen.
- Pagina 2: Offerte-TCO staafdiagram met scherpe schaalverdeling en focus op Teak (gestapeld: plankkost + vast/afschrijving).
- Pagina 3: Vertrekpunt vanuit het doel van voorraad (streefband 1,0–1,5 mnd dekking, stockouts vs. vast kapitaal) en focus op Teak.
- Pagina 4: Causale keten OVER DE TIJD op knelpunt L3 (Afwezigheid -> Bezetting >100% -> Voorraad zakt weg met stockouts).
"""

from __future__ import annotations

from typing import List, Sequence, Tuple

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from shared import ui_theme as ui
from week4.analytics import fmt_nl

_FONT = dict(family="Plus Jakarta Sans, Helvetica, Arial, sans-serif", color=ui.INK, size=11.5)
_AXIS_INK = "#334155"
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
    """Zet '2025-04' om naar leesbaar 'apr \\'25'."""
    parts = str(p).split("-")
    if len(parts) == 2:
        return f"{_NL_MONTHS.get(parts[1], parts[1])} '{parts[0][-2:]}"
    return str(p)


def _apply_periode_ticks(fig: go.Figure, periodes: Sequence[str]) -> None:
    """Plaats horizontale, niet-overlappende Nederlandse maandlabels."""
    uniq = sorted(dict.fromkeys(str(p) for p in periodes))
    if not uniq:
        return
    step = 1 if len(uniq) <= 8 else (2 if len(uniq) <= 14 else 3)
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
        tickfont=dict(size=11, color=_AXIS_INK),
    )


def _deoverlap_y(items: List[Tuple[str, float, str, bool]], min_gap: float) -> List[Tuple[str, float, str, bool]]:
    """Zorg dat rechterlijnlabels elkaar verticaal nooit raken."""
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
        txt += f"<br><span style='font-size:11.5px;color:#475569;font-weight:400'>{sub}</span>"
    return dict(
        text=txt,
        x=0.0,
        xanchor="left",
        y=0.95,
        yanchor="top",
        font=dict(size=13.5, color=ui.INK),
    )


def _apply_paac_chrome(
    fig: go.Figure,
    title: str,
    subtitle: str = "",
    height: int = 315,
    show_legend: bool = True,
    margin_l: int = 56,
    margin_r: int = 46,
    margin_t: int = 68,
    margin_b: int = 64,
) -> go.Figure:
    """Pas compacte, scherp leesbare consultant-opmaak toe voor one-screen gebruik."""
    legend_cfg = dict(
        orientation="h",
        yanchor="top",
        y=-0.20,
        xanchor="left",
        x=0.0,
        font=dict(size=11, color=ui.INK),
        bgcolor="rgba(0,0,0,0)",
        itemclick="toggle",
        itemdoubleclick="toggleothers",
    )
    fig.update_layout(
        title=_paac_title(title, subtitle),
        font=_FONT,
        height=height,
        margin=dict(l=margin_l, r=margin_r, t=margin_t, b=margin_b if show_legend else 42),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        showlegend=show_legend,
        legend=legend_cfg,
        uniformtext=dict(minsize=9.5, mode="show"),
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor=ui.BORDER, font=dict(size=11.5, color=ui.INK)),
        separators=",.",
    )
    fig.update_xaxes(
        showgrid=False,
        zeroline=False,
        linecolor="#CBD5E1",
        tickfont=dict(size=11, color=_AXIS_INK),
        title_font=dict(size=11.5, color=_AXIS_INK),
    )
    fig.update_yaxes(
        gridcolor="#ECE9E2",
        zeroline=False,
        tickfont=dict(size=11, color=_AXIS_INK),
        title_font=dict(size=11.5, color=_AXIS_INK),
    )
    return fig


# ======================================================================
# PAGINA 1 · OVERZICHT (0-40% as, 0 decimalen, helder kleurcontrast 2026 vs 2025)
# ======================================================================
def build_overview_trend_plotly(monthly: pd.DataFrame, compare_yoy: bool = True) -> go.Figure:
    """Pagina 1: Duidelijk contrast tussen 2025 (neutraal grijs) en 2026 (leiblauw + dieproze), y-as 0–40% zonder decimalen."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    if monthly.empty:
        return _apply_paac_chrome(fig, "Geen maanddata in huidige selectie")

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
                marker_line=dict(color="#94A3B8", width=0.8),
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
                line=dict(color="#475569", width=2.4, dash="dash"),
                marker=dict(size=5.5, color="#475569"),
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
                line=dict(color=_ROSE_STRONG, width=3.4),
                marker=dict(size=6.8, color=_ROSE_STRONG),
                hovertemplate="<b>%{x} 2026</b><br>Werkelijke marge: %{y:.0f}%<extra></extra>",
            ),
            secondary_y=True,
        )
        _apply_paac_chrome(
            fig,
            "2026 tegenover 2025: maandomzet blijft op peil, maar werkelijke brutomarge zakt weg",
            "Grijs = 2025 · Leiblauw & dieproze = 2026 · Marge-as eerlijk op 0–40% in gehele procenten",
            height=318,
            margin_l=62,
            margin_r=56,
            margin_t=68,
            margin_b=66,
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
            name="Maandomzet (grijs = 2025, blauw = 2026)",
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
            line=dict(color="#64748B", width=2.1, dash="dash"),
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
            line=dict(color=_ROSE_STRONG, width=3.4),
            marker=dict(size=6, color=_ROSE_STRONG),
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
        yshift=14,
        xanchor="left",
        bgcolor="rgba(255,255,255,0.90)",
        font=dict(size=11, color=_ROSE_STRONG),
    )
    fig.add_annotation(
        x=last_r["Periode"],
        y=float(last_r["Werk_marge_pct"]),
        yref="y2",
        text=f"<b>Nu: {last_r['Werk_marge_pct']:.0f}%</b>",
        showarrow=False,
        yshift=-18,
        xanchor="right",
        bgcolor="rgba(255,255,255,0.90)",
        font=dict(size=11, color=_ROSE_STRONG),
    )

    _apply_paac_chrome(
        fig,
        "Doorlopende trend (2025 → 2026): werkelijke brutomarge daalt onder de standaardmarge",
        "Grijs = omzet 2025 · Leiblauw = omzet 2026 · Rechter-as 0–40% zonder decimalen",
        height=318,
        margin_l=62,
        margin_r=56,
        margin_t=68,
        margin_b=66,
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
# PAGINA 2 · INKOOP & OFFERTES (1 rij van 3 grafieken, focus op Teak & betere TCO-verdeling)
# ======================================================================
def build_inkoop_price_plotly(price_df: pd.DataFrame) -> go.Figure:
    """Pagina 2 links: 6 stabiele leveranciers in grijs, alleen Teak (De Waal +42%) in dieproze."""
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
                name="Overige 6 leveranciers",
                legendgroup="grey_suppliers",
                showlegend=not grey_legend_added,
                line=dict(color=ui.GREY_MID, width=1.7),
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
            name=f"De Waal ({culprit_mat} +{culprit_pct:.0f}%)",
            line=dict(color=_ROSE_STRONG, width=3.2),
            marker=dict(size=5.5, color=_ROSE_STRONG),
            hovertemplate=f"<b>{culprit_sup}</b> ({culprit_mat})<br>%{{x}}: € %{{y:.2f}} / plank<extra></extra>",
        )
    )
    fig.add_annotation(
        x=g_cul["Periode"].iloc[-1],
        y=culprit_end,
        text=f"<b>€ {culprit_end:.0f} (+{culprit_pct:.0f}%)</b>",
        showarrow=False,
        xanchor="right",
        yshift=13,
        font=dict(size=11, color=_ROSE_STRONG),
    )

    max_y = float(price_df["Prijs_per_plank_EUR"].max())
    _apply_paac_chrome(
        fig,
        "1 · Plankprijs: alleen Teak stijgt +42%",
        "De Waal naar € 82/plank; overige 6 vlak",
        height=310,
        margin_l=52,
        margin_r=22,
        margin_t=66,
        margin_b=64,
    )
    _apply_periode_ticks(fig, price_df["Periode"].tolist())
    fig.update_yaxes(title_text="EUR / plank", tickprefix="€ ", range=[0, max_y * 1.22])
    return fig


def build_margin_by_wood_plotly(marge_df: pd.DataFrame) -> go.Figure:
    """Pagina 2 midden: Marge per houtsoort op 0–40% zonder decimalen, focus op Teak."""
    fig = go.Figure()
    if marge_df.empty:
        return _apply_paac_chrome(fig, "Brutomarge per houtsoort (%)")

    periodes = sorted(marge_df["Periode"].unique().tolist())
    end_margins = {
        str(mat): float(grp.sort_values("Periode")["Marge_pct"].tail(3).mean())
        for mat, grp in marge_df.groupby("Materiaal")
    }
    focus_wood = min(end_margins.keys(), key=lambda k: end_margins[k])
    grey_tones = ["#64748B", "#CBD5E1"]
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
                line=dict(color=col, width=2.0),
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
            line=dict(color=_ROSE_STRONG, width=3.2),
            marker=dict(size=5.5, color=_ROSE_STRONG),
            hovertemplate=f"<b>{focus_wood}</b><br>%{{x}}: %{{y:.0f}}% marge<extra></extra>",
        )
    )
    right_labels.append((f"{focus_wood} {end_val:.0f}%", end_val, _ROSE_STRONG, True))

    last_x = periodes[-1]
    for txt, adj_y, col, is_bold in _deoverlap_y(right_labels, min_gap=4.2):
        fig.add_annotation(
            x=last_x,
            y=adj_y,
            text=f"<b>{txt}</b>" if is_bold else txt,
            showarrow=False,
            xanchor="left",
            xshift=6,
            font=dict(size=10.5, color=col),
        )

    _apply_paac_chrome(
        fig,
        f"2 · Houtmarge: alleen {focus_wood} keldert",
        "Teak zakt naar 13% (Eiken & Noten >31%)",
        height=310,
        margin_l=48,
        margin_r=78,
        margin_t=66,
        margin_b=64,
    )
    _apply_periode_ticks(fig, periodes)
    fig.update_yaxes(title_text="Marge (%)", range=[0, 40], dtick=10, tickformat=".0f", ticksuffix="%")
    return fig


def build_offerte_tco_plotly(tco_df: pd.DataFrame, focus_teak: bool = True) -> go.Figure:
    """Pagina 2 rechts: Strak verdeeld staafdiagram van Teak-offertes (3.200 planken/jr),
    gestapeld in Variabele plankkost + Vast/afschrijving zodat de opbouw en besparing direct spreken.
    """
    if tco_df.empty:
        return _apply_paac_chrome(go.Figure(), "Offertes op totale jaarkosten (TCO)")

    df = tco_df[tco_df["Houtsoort"] == "Teak"].copy() if focus_teak else tco_df.copy()
    df = df.sort_values("Jaarkosten_TCO_EUR", ascending=True).reset_index(drop=True)

    short_map = {
        "Westerwald Holzhandel GmbH": "Westerwald",
        "Houtgroothandel Lindeboom B.V.": "Lindeboom",
        "Pacific Timber Trading Inc.": "Pacific (VS)",
        "De Tafelfabriek (zelf)": "Zelf zagen",
        "Legnami del Friuli S.r.l.": "Legnami (IT)",
        "De Waal Houtimport": "De Waal",
    }

    labels, plank_cols, fixed_cols, out_texts = [], [], [], []
    for _, r in df.iterrows():
        raw_sup = str(r["Aanbieder"]).replace("Huidig: ", "")
        clean_sup = short_map.get(raw_sup, raw_sup[:16])
        is_cur = bool(r.get("Is_huidig", False))
        is_rec = bool(r.get("Aanbevolen", False))
        oid_s = "Huidig" if is_cur else str(r["OfferteID"]).replace("OF-2611-", "OF-")
        prefix = "" if focus_teak else f"{r['Houtsoort'][:2]} · "
        labels.append(f"<b>{prefix}{clean_sup}</b> ({oid_s})" if is_rec else f"{prefix}{clean_sup} ({oid_s})")

        tco_k = round(float(r["Jaarkosten_TCO_EUR"]) / 1000.0)
        diff_k = round(float(r["Verschil_vs_huidig_EUR"]) / 1000.0)
        if is_rec:
            plank_cols.append(_BLUE_STRONG)
            fixed_cols.append("#8FAADC")
            out_texts.append(f"<b>€ {tco_k}k (−€ {abs(diff_k)}k)</b>")
        elif is_cur:
            plank_cols.append(_ROSE_STRONG)
            fixed_cols.append("#D4A5B0")
            out_texts.append(f"<b>€ {tco_k}k (nu)</b>")
        else:
            plank_cols.append("#CBD5E1")
            fixed_cols.append("#94A3B8")
            out_texts.append(f"€ {tco_k}k")

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=labels,
            x=df["Plankkosten_EUR"],
            name="Variabele plankkosten",
            orientation="h",
            marker_color=plank_cols,
            hovertemplate="%{y}<br>Plankkosten: <b>€ %{x:,.0f}/jr</b><extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            y=labels,
            x=df["Vaste_en_afschrijving_EUR"],
            name="Vast & afschrijving/jr",
            orientation="h",
            marker_color=fixed_cols,
            text=out_texts,
            textposition="outside",
            textfont=dict(size=10.8, color=ui.INK),
            cliponaxis=False,
            hovertemplate="%{y}<br>Vast & afschr.: <b>€ %{x:,.0f}/jr</b><extra></extra>",
        )
    )

    max_x = float(df["Jaarkosten_TCO_EUR"].max())
    title_txt = "3 · Teak-TCO (3.200 pl/jr): zelf zagen −€ 58k" if focus_teak else "3 · Alle offertes TCO per jaar"
    _apply_paac_chrome(
        fig,
        title_txt,
        "Gestapeld: houtkost + afschrijving (excl. € 26k sunk cost)",
        height=310,
        show_legend=True,
        margin_l=138,
        margin_r=98,
        margin_t=66,
        margin_b=64,
    )
    fig.update_layout(barmode="stack", bargap=0.28)
    fig.update_xaxes(
        title_text="Jaarkosten TCO (€)",
        tickprefix="€ ",
        range=[0, max_x * 1.34],
        showgrid=True,
        gridcolor="#ECE9E2",
    )
    fig.update_yaxes(showgrid=False, tickfont=dict(size=11, color=ui.INK))
    return fig


# ======================================================================
# PAGINA 3 · VOORRAAD & DOEL (1 rij van 3 grafieken, streefband + Teak-focus)
# ======================================================================
def build_abc_pareto_plotly(abc_df: pd.DataFrame) -> go.Figure:
    """Pagina 3 links: Waar moet voorraad liggen voor maximale service? (5 A-SKU's = 80% omzet)."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    if abc_df.empty:
        return _apply_paac_chrome(fig, "ABC-omzetverdeling")

    for cls_name, lbl, col in [
        ("A", "A-kern (80% omzet)", _BLUE_STRONG),
        ("B", "B (15%)", ui.GREY_MID),
        ("C", "C (5%)", ui.GREY_LIGHT),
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
            name="Cumulatief (%)",
            line=dict(color=ui.INK, width=2.2),
            marker=dict(size=4.8, color=ui.INK),
            hovertemplate="<b>%{x}</b><br>Cumulatief: %{y:.0f}%<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.add_hline(y=80.0, line_dash="dot", line_color="#64748B", line_width=1.3, secondary_y=True)

    max_rev = float(abc_df["Omzet"].max())
    _apply_paac_chrome(
        fig,
        "1 · Focus: 5 A-tafels dragen 80% omzet",
        "Hier is beschikbaarheid uit voorraad bedrijfskritisch",
        height=310,
        margin_l=54,
        margin_r=42,
        margin_t=66,
        margin_b=66,
    )
    fig.update_xaxes(categoryorder="array", categoryarray=codes, tickangle=-35, tickfont=dict(size=10, color=ui.INK))
    fig.update_yaxes(title_text="Omzet (€)", range=[0, max_rev * 1.18], gridcolor="#ECE9E2", secondary_y=False)
    fig.update_yaxes(title_text="Cum. (%)", ticksuffix="%", range=[0, 108], dtick=25, showgrid=False, secondary_y=True)
    return fig


def build_coverage_plotly(abc_df: pd.DataFrame) -> go.Figure:
    """Pagina 3 midden: Toetsing aan het voorraaddoel (streefband 1,0–1,5 mnd): BT-TE te krap (3x 0), ST-TE te hoog."""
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
            bar_texts.append(f"<b>{dek_s} mnd ({m_nul}× op 0!)</b>")
        elif dek > 2.0:
            cols.append("#475569")
            bar_texts.append(f"<b>{dek_s} mnd (te hoog)</b>")
        else:
            cols.append("#CBD5E1")
            bar_texts.append(f"{dek_s} mnd")

    fig = go.Figure()
    # Blauwe streefzone voor gezond voorraaddoel (1,0 - 1,5 maand dekking)
    fig.add_vrect(
        x0=1.0,
        x1=1.5,
        fillcolor="#DCE7F3",
        opacity=0.48,
        layer="below",
        line_width=0,
    )
    fig.add_trace(
        go.Bar(
            y=y_labels,
            x=df["Dekking_maanden"],
            orientation="h",
            marker_color=cols,
            text=bar_texts,
            textfont=dict(size=10.2, color=ui.INK),
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}<br>Dekking: <b>%{x:.1f} maanden</b> (doel 1,0–1,5 mnd)<extra></extra>",
            showlegend=False,
        )
    )
    for leg_lbl, leg_col in [
        ("Stockout gehad (service-lek)", _ROSE_STRONG),
        ("Streefband (1,0–1,5 mnd)", "#9BB6D6"),
        ("Te hoog (kapitaal vast)", "#475569"),
    ]:
        fig.add_trace(
            go.Scatter(
                x=[None],
                y=[None],
                mode="markers",
                marker=dict(size=10, symbol="square", color=leg_col),
                name=leg_lbl,
            )
        )

    max_x = max(float(df["Dekking_maanden"].max()), 2.0)
    _apply_paac_chrome(
        fig,
        "2 · Doel-toets: Teak A-artikel BT-TE 3× op 0",
        "Blauwe band = streefdoel (1,0–1,5 mnd) · ST-TE houdt kapitaal vast",
        height=310,
        show_legend=True,
        margin_l=82,
        margin_r=118,
        margin_t=66,
        margin_b=66,
    )
    fig.update_layout(bargap=0.22)
    fig.update_xaxes(title_text="Dekking (maanden)", range=[0, max_x * 1.40], showgrid=True, gridcolor="#ECE9E2")
    fig.update_yaxes(showgrid=False, tickfont=dict(size=10.2, color=ui.INK))
    return fig


def build_planken_weeks_plotly(planken_df: pd.DataFrame) -> go.Figure:
    """Pagina 3 rechts: Grondstofvoorraad (planken) met primaire focus op Teak (4 mnd = ~17 wkn opstartoverbrugging zagerij)."""
    if planken_df.empty:
        return _apply_paac_chrome(go.Figure(), "Grondstofvoorraad in weken")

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
            y_lbls.append(f"<b>Teak ({r['GrondstofID']})</b>")
            cols.append(_ROSE_STRONG)
            # Teak: contracten L04/L05 verlopen + 4 mnd (~17 wkn) opstarttijd voor eigen zagerij OF-29!
            target_wks.append(17.0)
            texts.append(f"<b>{dek_w:.0f} wkn (17 wkn opstart zagerij)</b>")
        else:
            y_lbls.append(f"{mat} ({r['GrondstofID']})")
            cols.append("#CBD5E1")
            target_wks.append(lt_w)
            texts.append(f"{dek_w:.0f} wkn (levertijd {lt_w:.0f} wkn)")

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=y_lbls,
            x=df["Dekking_weken"],
            name="Voorraad nu (weken)",
            orientation="h",
            width=0.48,
            marker_color=cols,
            text=texts,
            textfont=dict(size=10.5, color=ui.INK),
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}<br>Voorraad nu: <b>%{x:.1f} weken</b><extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            y=y_lbls,
            x=target_wks,
            mode="markers",
            name="Benodigde dekking / opstart (wkn)",
            marker=dict(symbol="line-ns-open", size=20, line=dict(width=3.0, color=ui.INK)),
            hovertemplate="%{y}<br>Benodigd / overbrugging: <b>%{x:.0f} weken</b><extra></extra>",
        )
    )

    max_x = max(float(df["Dekking_weken"].max()), 18.0)
    _apply_paac_chrome(
        fig,
        "3 · Planken: Teak overbrugt 4 mnd opstart niet",
        "Teak heeft 6 wkn voorraad vs. 17 wkn opstart eigen zagerij",
        height=310,
        margin_l=96,
        margin_r=148,
        margin_t=66,
        margin_b=66,
    )
    fig.update_xaxes(title_text="Weken verbruik", range=[0, max_x * 1.48], showgrid=True, gridcolor="#ECE9E2")
    fig.update_yaxes(showgrid=False, tickfont=dict(size=11, color=ui.INK))
    return fig


# ======================================================================
# PAGINA 4 · CAPACITEIT (OVER DE TIJD: Afwezigheid -> Bezetting L3 -> Voorraad)
# ======================================================================
def build_l3_bottleneck_over_time_plotly(ts_df: pd.DataFrame) -> go.Figure:
    """Pagina 4 links (hoofdgrafiek OVER DE TIJD):
    Laat maand-op-maand zien dat afwezigheidspieken op knelpunt L3 (zonder invallers)
    de L3-bezetting >100% duwen en direct de gereed-productvoorraad leegtrekken (stockouts).
    """
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    if ts_df.empty:
        return _apply_paac_chrome(fig, "Knelpunt L3 over de tijd")

    periodes = ts_df["Periode"].tolist()

    # 1. Afwezigheidsuren op L3 (rechteras, schaal in uren/stuks tot ~250)
    fig.add_trace(
        go.Bar(
            x=periodes,
            y=ts_df["L3_afwezig_uren"],
            name="Afwezigheid L3 (uren/mnd · 0u inval)",
            marker_color="#D8D2E1",
            opacity=0.72,
            hovertemplate="<b>%{x}</b><br>Afwezig op L3: <b>%{y:.0f} uur</b> (0u invallers)<extra></extra>",
        ),
        secondary_y=True,
    )

    # 2. Bezetting L3 (%) op linkeras
    fig.add_trace(
        go.Scatter(
            x=periodes,
            y=ts_df["L3_bezetting_pct"],
            mode="lines+markers",
            name="Bezetting L3 Afwerking (%, linkeras)",
            line=dict(color=_ROSE_STRONG, width=3.2),
            marker=dict(size=6.5, color=_ROSE_STRONG),
            hovertemplate="<b>%{x}</b><br>Bezetting L3: <b>%{y:.0f}%</b><extra></extra>",
        ),
        secondary_y=False,
    )

    # 3. Voorraad gereed product (stuks, rechteras) + stockout-markers
    fig.add_trace(
        go.Scatter(
            x=periodes,
            y=ts_df["Voorraad_gereed_stuks"],
            mode="lines+markers",
            name="Voorraad gereed product (stuks, rechteras)",
            line=dict(color=_BLUE_STRONG, width=2.8),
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
                textfont=dict(size=10, color="#B91C1C"),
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
        "1 · Knelpunt L3 over de tijd: verzuimpieken duwen bezetting >100% en trekken voorraad leeg",
        "Mrt–apr (384u verzuim) en sep (188u verzuim) zonder invallers halveren direct de eindvoorraad (rode ruit = stockout)",
        height=318,
        margin_l=56,
        margin_r=56,
        margin_t=68,
        margin_b=66,
    )
    _apply_periode_ticks(fig, periodes)
    fig.update_yaxes(title_text="Bezetting L3 (%)", range=[0, 135], dtick=25, tickformat=".0f", ticksuffix="%", secondary_y=False)
    fig.update_yaxes(title_text="Verzuimuren / Voorraad (st)", range=[0, max_right * 1.18], showgrid=False, secondary_y=True)
    return fig


def build_station_mismatch_plotly(st_df: pd.DataFrame) -> go.Figure:
    """Pagina 4 rechts (compact 1-scherm overzicht): Bezetting (%) vs. Verzuim & Invallers per station L1–L4."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    if st_df.empty:
        return _apply_paac_chrome(fig, "Stations & Inhuur-mismatch")

    df = st_df.sort_values("ProductielijnID").reset_index(drop=True)
    top_id = str(df.sort_values("Bezetting_pct", ascending=False).iloc[0]["ProductielijnID"])
    lbls = [f"<b>{r['ProductielijnID']}</b> · {r['Productielijn']}" for _, r in df.iterrows()]
    bez_cols = [_ROSE_STRONG if str(r["ProductielijnID"]) == top_id else "#CBD5E1" for _, r in df.iterrows()]

    fig.add_trace(
        go.Bar(
            x=lbls,
            y=df["Bezetting_pct"],
            name="Gem. bezetting (%, linkeras)",
            marker_color=bez_cols,
            width=0.38,
            offset=-0.20,
            text=[f"<b>{v:.0f}%</b>" if i == 2 else f"{v:.0f}%" for i, v in enumerate(df["Bezetting_pct"])],
            textposition="outside",
            textfont=dict(size=10.5, color=ui.INK),
            cliponaxis=False,
            hovertemplate="%{x}<br>Gem. bezetting: <b>%{y:.0f}%</b><extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Bar(
            x=lbls,
            y=df["Invaller_uren"],
            name="Ingehuurde invallers (uren, rechteras)",
            marker_color=_BLUE_STRONG,
            width=0.34,
            offset=0.20,
            text=[f"<b>{int(v)}u</b>" for v in df["Invaller_uren"]],
            textposition="outside",
            textfont=dict(size=10.2, color=_BLUE_STRONG),
            cliponaxis=False,
            hovertemplate="%{x}<br>Invallers: <b>%{y:,.0f} uur</b> (€ 28/u)<extra></extra>",
        ),
        secondary_y=True,
    )

    max_inv = max(float(df["Invaller_uren"].max()), 500.0)
    _apply_paac_chrome(
        fig,
        "2 · Inhuur-mismatch: >2.100u invallers op L1/L2, 0u op L3",
        "Roos = knelpunt L3 · Blauw = flex-inhuur op onderbezette lijnen",
        height=318,
        margin_l=50,
        margin_r=52,
        margin_t=68,
        margin_b=66,
    )
    fig.update_yaxes(title_text="Bezetting (%)", range=[0, 115], tickformat=".0f", ticksuffix="%", secondary_y=False)
    fig.update_yaxes(title_text="Invaller-uren", range=[0, max_inv * 1.28], showgrid=False, secondary_y=True)
    return fig


# Behoud backwards-compatible functienamen mochten externe scripts ze aanroepen
def build_station_capacity_plotly(st_df: pd.DataFrame) -> go.Figure:
    return build_station_mismatch_plotly(st_df)


def build_absence_vs_temps_plotly(st_df: pd.DataFrame) -> go.Figure:
    return build_station_mismatch_plotly(st_df)
