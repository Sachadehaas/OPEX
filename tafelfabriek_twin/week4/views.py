"""PAAC (Presenting as a Consultant) Plotly-visualisaties voor Week 4.

Ontwerpprincipes:
- Hoog contrast op tekst & assen (#1C242B / #334155) zodat elk getal en label moeiteloos leesbaar is.
- Rustig grijs (#E2E8F0 / #CBD5E1 / #94A3B8) voor contextreeksen, met 1 zachte pastel-accentkleur
  (#B56576 pastel-roos voor knelpunt/afwijking of #5B7FA6 pastel-leiblauw voor aanbevolen keuze).
- Nul tekstbotsingen: geen zwevende hline/vrect-tekst midden door staven of lijnen, horizontale
  kwartaallabels op tijdsassen, en ruime marges tussen titel, grafiek en onder-legenda.
"""

from __future__ import annotations

from typing import List, Sequence, Tuple

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from shared import ui_theme as ui
from week4.analytics import fmt_nl

_FONT = dict(family="Plus Jakarta Sans, Helvetica, Arial, sans-serif", color=ui.INK, size=12)
_AXIS_INK = "#334155"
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
    """Plaats horizontale, niet-overlappende Nederlandse maandlabels (elke ~3 maanden + eindpunt)."""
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
        tickfont=dict(size=11.5, color=_AXIS_INK),
    )


def _deoverlap_y(items: List[Tuple[str, float, str, bool]], min_gap: float) -> List[Tuple[str, float, str, bool]]:
    """Zorg dat rechterlijnlabels elkaar verticaal nooit raken: [(tekst, y_pos, kleur, bold), ...]."""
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
        txt += f"<br><span style='font-size:12px;color:#475569;font-weight:400'>{sub}</span>"
    return dict(
        text=txt,
        x=0.0,
        xanchor="left",
        y=0.95,
        yanchor="top",
        font=dict(size=14.5, color=ui.INK),
    )


def _apply_paac_chrome(
    fig: go.Figure,
    title: str,
    subtitle: str = "",
    height: int = 395,
    show_legend: bool = True,
    margin_l: int = 60,
    margin_r: int = 48,
    margin_t: int = 84,
    margin_b: int = 74,
) -> go.Figure:
    """Pas heldere consultant-opmaak toe met scherp leesbare assen en vrije witruimte."""
    legend_cfg = dict(
        orientation="h",
        yanchor="top",
        y=-0.20,
        xanchor="left",
        x=0.0,
        font=dict(size=11.5, color=ui.INK),
        bgcolor="rgba(0,0,0,0)",
        itemclick="toggle",
        itemdoubleclick="toggleothers",
    )
    fig.update_layout(
        title=_paac_title(title, subtitle),
        font=_FONT,
        height=height,
        margin=dict(l=margin_l, r=margin_r, t=margin_t, b=margin_b if show_legend else 48),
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
        title_font=dict(size=12, color=_AXIS_INK),
    )
    fig.update_yaxes(
        gridcolor="#ECE9E2",
        zeroline=False,
        tickfont=dict(size=11.5, color=_AXIS_INK),
        title_font=dict(size=12, color=_AXIS_INK),
    )
    return fig


# ======================================================================
# PAGINA 1 · OVERZICHT
# ======================================================================
def build_overview_trend_plotly(monthly: pd.DataFrame, compare_yoy: bool = True) -> go.Figure:
    """Pagina 1: Duidelijk kleurcontrast tussen 2025 (grijs) en 2026 (leiblauw & dieproze), y-as 0–40% zonder decimalen."""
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
                marker_color="#4A6FA5",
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
                line=dict(color="#475569", width=2.5, dash="dash"),
                marker=dict(size=6, color="#475569"),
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
                line=dict(color="#9E3B52", width=3.4),
                marker=dict(size=7, color="#9E3B52"),
                hovertemplate="<b>%{x} 2026</b><br>Werkelijke marge: %{y:.0f}%<extra></extra>",
            ),
            secondary_y=True,
        )
        _apply_paac_chrome(
            fig,
            "Vergelijking 2026 tegenover 2025 per maand: omzet blijft gelijk, marge daalt",
            "Grijs = 2025 · Leiblauw & dieproze = 2026 · Marge-as 0–40% in gehele procenten",
            height=360,
            margin_l=64,
            margin_r=64,
            margin_t=76,
            margin_b=78,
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
    bar_cols = ["#4A6FA5" if str(p).startswith("2026") else "#CBD5E1" for p in periodes]
    fig.add_trace(
        go.Bar(
            x=periodes,
            y=monthly["Omzet"],
            name="Maandomzet (grijs = 2025, blauw = 2026)",
            marker_color=bar_cols,
            marker_line_width=0,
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
            line=dict(color="#64748B", width=2.2, dash="dash"),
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
            line=dict(color="#9E3B52", width=3.4),
            marker=dict(size=6.5, color="#9E3B52"),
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
        yshift=16,
        xanchor="left",
        bgcolor="rgba(255,255,255,0.90)",
        font=dict(size=11.5, color="#9E3B52"),
    )
    fig.add_annotation(
        x=last_r["Periode"],
        y=float(last_r["Werk_marge_pct"]),
        yref="y2",
        text=f"<b>Nu: {last_r['Werk_marge_pct']:.0f}%</b>",
        showarrow=False,
        yshift=-20,
        xanchor="right",
        bgcolor="rgba(255,255,255,0.90)",
        font=dict(size=11.5, color="#9E3B52"),
    )

    _apply_paac_chrome(
        fig,
        "Werkelijke brutomarge zakt weg onder de vlakke standaardmarge",
        "Grijs = omzet 2025 · Leiblauw = omzet 2026 · Marge-as 0–40% in gehele procenten",
        height=360,
        margin_l=64,
        margin_r=64,
        margin_t=76,
        margin_b=78,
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
# PAGINA 2 · INKOOP & OFFERTES
# ======================================================================
def build_inkoop_price_plotly(price_df: pd.DataFrame) -> go.Figure:
    """Pagina 2 linksboven: 6 stabiele leveranciers in grijs, alleen de prijsschok in pastel-roos."""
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
                line=dict(color=ui.GREY_MID, width=1.8),
                customdata=[[str(sup_lbl), mat]] * len(g),
                hovertemplate="<b>%{customdata[0]}</b> (%{customdata[1]})<br>%{x}: € %{y:.2f} / plank<extra></extra>",
            )
        )
        grey_legend_added = True

    g_cul = price_df[price_df["Leverancier"] == culprit_sup].sort_values("Periode")
    fig.add_trace(
        go.Scatter(
            x=g_cul["Periode"],
            y=g_cul["Prijs_per_plank_EUR"],
            mode="lines+markers",
            name=f"{culprit_sup} ({culprit_mat}: +{culprit_pct:.0f}%)",
            line=dict(color=ui.PASTEL_ROSE, width=3.3),
            marker=dict(size=6, color=ui.PASTEL_ROSE),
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
        font=dict(size=11.5, color=ui.PASTEL_ROSE_DARK),
    )
    if other_ends:
        mid_other = (min(other_ends) + max(other_ends)) / 2.0
        fig.add_annotation(
            x=g_cul["Periode"].iloc[-1],
            y=mid_other,
            text=f"Overig: € {min(other_ends):.0f}–€ {max(other_ends):.0f}",
            showarrow=False,
            xanchor="left",
            xshift=8,
            font=dict(size=10.5, color=_AXIS_INK),
        )

    max_y = float(price_df["Prijs_per_plank_EUR"].max())
    _apply_paac_chrome(
        fig,
        "1 · Prijs per plank: alleen Teak schiet +42% omhoog",
        f"{culprit_sup} ({culprit_mat}) naar € {culprit_end:.0f}; overige 6 vlak",
        height=275,
        margin_l=56,
        margin_r=108,
        margin_t=62,
        margin_b=58,
    )
    _apply_periode_ticks(fig, price_df["Periode"].tolist())
    fig.update_yaxes(title_text="EUR / plank", tickprefix="€ ", range=[0, max_y * 1.18])
    return fig


def build_margin_by_wood_plotly(marge_df: pd.DataFrame) -> go.Figure:
    """Pagina 2 rechtsboven: Eiken & Noten in grijs; alleen Teak in pastel-roos."""
    fig = go.Figure()
    if marge_df.empty:
        return _apply_paac_chrome(fig, "Brutomarge per houtsoort (%)")

    periodes = sorted(marge_df["Periode"].unique().tolist())
    end_margins = {
        str(mat): float(grp.sort_values("Periode")["Marge_pct"].tail(3).mean())
        for mat, grp in marge_df.groupby("Materiaal")
    }
    focus_wood = min(end_margins.keys(), key=lambda k: end_margins[k])
    grey_tones = [ui.GREY_DARK, ui.GREY_MID]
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
                name=f"{mat_s}",
                line=dict(color=col, width=2.1),
                hovertemplate=f"<b>{mat_s}</b><br>%{{x}}: %{{y:.1f}}% marge<extra></extra>",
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
            line=dict(color=ui.PASTEL_ROSE, width=3.3),
            marker=dict(size=6, color=ui.PASTEL_ROSE),
            hovertemplate=f"<b>{focus_wood}</b><br>%{{x}}: %{{y:.1f}}% marge<extra></extra>",
        )
    )
    right_labels.append((f"{focus_wood} {end_val:.0f}%", end_val, "#9E3B52", True))

    last_x = periodes[-1]
    for txt, adj_y, col, is_bold in _deoverlap_y(right_labels, min_gap=3.8):
        fig.add_annotation(
            x=last_x,
            y=adj_y,
            text=f"<b>{txt}</b>" if is_bold else txt,
            showarrow=False,
            xanchor="left",
            xshift=8,
            font=dict(size=11.5 if is_bold else 11, color=col),
        )

    _apply_paac_chrome(
        fig,
        f"2 · Marge per houtsoort: alleen {focus_wood} zakt weg",
        "Eiken & Noten blijven >31%, terwijl Teak halveert naar 13%",
        height=275,
        margin_l=54,
        margin_r=96,
        margin_t=62,
        margin_b=58,
    )
    _apply_periode_ticks(fig, periodes)
    fig.update_yaxes(title_text="Brutomarge (%)", ticksuffix="%", range=[0, 40], dtick=10, tickformat=".0f")
    return fig


def build_offerte_tco_plotly(tco_df: pd.DataFrame, focus_teak: bool = True) -> go.Figure:
    """Pagina 2 onder (volle breedte):
    - focus_teak=True: alleen Teak-offertes (rood/roos-tinten).
    - focus_teak=False: alle houtsoorten (Teak in rood/roos-tinten, Eiken & Noten in blauwtinten).
    """
    if tco_df.empty:
        return _apply_paac_chrome(go.Figure(), "Offertes op totale jaarkosten (TCO)")

    if focus_teak:
        df = tco_df[tco_df["Houtsoort"] == "Teak"].copy()
        df = df.sort_values("Jaarkosten_TCO_EUR", ascending=True).reset_index(drop=True)
    else:
        wood_order = {"Teak": 2, "Noten": 1, "Eiken": 0}
        df = tco_df.copy()
        df["_w_ord"] = df["Houtsoort"].map(lambda x: wood_order.get(str(x), 9))
        df = df.sort_values(["_w_ord", "Jaarkosten_TCO_EUR"], ascending=[True, True]).reset_index(drop=True)

    short_map = {
        "Westerwald Holzhandel GmbH": "Westerwald",
        "Houtgroothandel Lindeboom B.V.": "Lindeboom",
        "Pacific Timber Trading Inc.": "Pacific Timber (VS)",
        "De Tafelfabriek (zelf)": "Zelf zagen (eigen hal)",
        "Legnami del Friuli S.r.l.": "Legnami (IT)",
        "De Waal Houtimport": "De Waal",
    }

    labels, plank_cols, fixed_cols, texts, y_pos = [], [], [], [], []
    cur_y = 0.0
    prev_wood = None
    group_mids: List[float] = []
    for _, r in df.iterrows():
        cur_wood = str(r["Houtsoort"])
        if prev_wood is not None and cur_wood != prev_wood:
            group_mids.append(cur_y + 0.45)
            cur_y += 1.9  # Extra tussenruimte tussen Eiken, Noten en Teak
        elif prev_wood is not None:
            cur_y += 1.0  # Leveranciers binnen dezelfde houtsoort blijven dicht op elkaar
        prev_wood = cur_wood
        y_pos.append(cur_y)

        raw_sup = str(r["Aanbieder"]).replace("Huidig: ", "")
        clean_sup = short_map.get(raw_sup, raw_sup[:24])
        is_cur = bool(r.get("Is_huidig", False))
        is_rec = bool(r.get("Aanbevolen", False))
        is_teak = cur_wood == "Teak"
        oid_short = "Huidig" if is_cur else str(r["OfferteID"]).replace("OF-2611-", "OF-")
        prefix = "" if focus_teak else f"<b>{cur_wood}</b> · "
        labels.append(f"<b>{prefix}{clean_sup} ({oid_short})</b>" if (is_rec or is_teak) else f"{prefix}{clean_sup} ({oid_short})")

        diff = float(r["Verschil_vs_huidig_EUR"])
        tco_k = float(r["Jaarkosten_TCO_EUR"]) / 1000.0
        if is_teak:
            if is_cur:
                plank_cols.append("#9E3B52")
                fixed_cols.append("#D4A5B0")
                texts.append(f"<b>€ {tco_k:.0f}k  (huidig Teak)</b>")
            elif is_rec:
                plank_cols.append("#C84B5C")
                fixed_cols.append("#ECA8B0")
                texts.append(f"<b>€ {tco_k:.0f}k  (−€ {abs(diff)/1000:.0f}k/jr)</b>")
            else:
                plank_cols.append("#DFC5CB")
                fixed_cols.append("#B89CA3")
                texts.append(f"€ {tco_k:.0f}k")
        else:
            # Eiken & Noten in blauwtinten
            if is_rec:
                plank_cols.append("#4A6FA5")
                fixed_cols.append("#9BB6D6")
                texts.append(f"<b>€ {tco_k:.0f}k  (aanbevolen)</b>")
            elif is_cur:
                plank_cols.append("#7E9EC4")
                fixed_cols.append("#B8CDE6")
                texts.append(f"€ {tco_k:.0f}k (huidig)")
            else:
                plank_cols.append("#CBD9EA")
                fixed_cols.append("#A4B9D4")
                texts.append(f"€ {tco_k:.0f}k")

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=y_pos,
            x=df["Plankkosten_EUR"],
            name="Variabele plankkosten (€/jr)",
            orientation="h",
            width=0.76,
            marker_color=plank_cols,
            customdata=labels,
            hovertemplate="%{customdata}<br>Plankkosten: <b>€ %{x:,.0f} / jaar</b><extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            y=y_pos,
            x=df["Vaste_en_afschrijving_EUR"],
            name="Vaste kosten & afschrijving (€/jr)",
            orientation="h",
            width=0.76,
            marker_color=fixed_cols,
            text=texts,
            textfont=dict(size=11.0 if focus_teak else 10.2, color=ui.INK),
            textposition="outside",
            cliponaxis=False,
            customdata=labels,
            hovertemplate="%{customdata}<br>Vast & afschrijving: <b>€ %{x:,.0f} / jaar</b><extra></extra>",
        )
    )

    if not focus_teak:
        for mid_y in group_mids:
            fig.add_hline(y=mid_y, line_color="#CBD5E1", line_width=1.2, line_dash="dot")

    max_x = float(df["Jaarkosten_TCO_EUR"].max())
    title_txt = (
        "3 · Teak-offertes (3.200 planken/jr): zelf Teak zagen (OF-29) bespaart € 58k/jr"
        if focus_teak
        else "3 · Alle offertes (Teak in rood, Eiken & Noten in blauw): zelf Teak zagen bespaart € 58k/jr"
    )
    _apply_paac_chrome(
        fig,
        title_txt,
        "Gestapeld: variabele plankkosten + vaste afschrijving (excl. € 26k sunk cost)",
        height=230 if focus_teak else 380,
        show_legend=True,
        margin_l=240,
        margin_r=165,
        margin_t=58,
        margin_b=54,
    )
    fig.update_layout(barmode="stack")
    fig.update_xaxes(
        title_text="Jaarkosten TCO (€ / jaar)",
        tickprefix="€ ",
        range=[0, max_x * 1.28],
        showgrid=True,
        gridcolor="#ECE9E2",
    )
    fig.update_yaxes(
        tickmode="array",
        tickvals=y_pos,
        ticktext=labels,
        range=[-0.65, (y_pos[-1] + 0.65) if y_pos else 1.0],
        showgrid=False,
        tickfont=dict(size=11.0 if focus_teak else 10.5, color=ui.INK),
    )
    return fig


# ======================================================================
# PAGINA 3 · VOORRAAD & ABC
# ======================================================================
def build_abc_pareto_plotly(abc_df: pd.DataFrame) -> go.Figure:
    """Pagina 3 links: A-artikelen in pastel-leiblauw, B & C in rustig grijs, zonder overlappende hline-tekst."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    if abc_df.empty:
        return _apply_paac_chrome(fig, "ABC-omzetverdeling")

    for cls_name, lbl, col in [
        ("A", "A-artikelen (~80% kernomzet)", ui.PASTEL_BLUE),
        ("B", "B-artikelen (15%)", ui.GREY_MID),
        ("C", "C-artikelen (5% staart)", ui.GREY_LIGHT),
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
            y=[80.0] * len(codes),
            mode="lines",
            name="80%-grens (A-klasse)",
            line=dict(color="#64748B", width=1.6, dash="dot"),
            hoverinfo="skip",
        ),
        secondary_y=True,
    )
    fig.add_trace(
        go.Scatter(
            x=codes,
            y=abc_df["Cum_omzet_pct"],
            mode="lines+markers",
            name="Cumulatief (%)",
            line=dict(color=ui.INK, width=2.3),
            marker=dict(size=5.5, color=ui.INK),
            hovertemplate="<b>%{x}</b><br>Cumulatief omzetaandeel: %{y:.1f}%<extra></extra>",
        ),
        secondary_y=True,
    )

    max_rev = float(abc_df["Omzet"].max())
    _apply_paac_chrome(
        fig,
        "ABC-analyse: 5 A-artikelen dragen ~80% omzet",
        "Pastelblauw = A-klasse kern · Grijs = B- en C-artikelen",
        height=315,
        margin_l=56,
        margin_r=48,
        margin_t=62,
        margin_b=78,
    )
    fig.update_layout(legend=dict(y=-0.28))
    fig.update_xaxes(categoryorder="array", categoryarray=codes, tickangle=-25, tickfont=dict(size=10.5, color=ui.INK))
    fig.update_yaxes(title_text="Omzet (€)", range=[0, max_rev * 1.22], gridcolor="#ECE9E2", secondary_y=False)
    fig.update_yaxes(title_text="Cumulatief (%)", ticksuffix="%", range=[0, 110], showgrid=False, secondary_y=True)
    return fig


def build_coverage_plotly(abc_df: pd.DataFrame) -> go.Figure:
    """Pagina 3 rechts: Voorraaddekking gereed product."""
    if abc_df.empty:
        return _apply_paac_chrome(go.Figure(), "Voorraaddekking gereed product")

    df = abc_df.sort_values("Dekking_maanden", ascending=True).reset_index(drop=True)
    y_labels = [f"<b>{r['StockCode']}</b> ({r['ABC_klasse']})" for _, r in df.iterrows()]
    cols = []
    bar_texts = []
    for _, r in df.iterrows():
        m_nul = int(r["Maanden_nul"])
        dek = float(r["Dekking_maanden"])
        dek_s = fmt_nl(dek, 2)
        if m_nul > 0:
            cols.append(ui.PASTEL_ROSE)
            bar_texts.append(f"<b>{dek_s} mnd  ({m_nul}× niet op voorraad)</b>")
        elif dek > 2.2:
            cols.append(ui.GREY_DARK)
            bar_texts.append(f"{dek_s} mnd  (te hoog)")
        else:
            cols.append(ui.GREY_MID)
            bar_texts.append(f"{dek_s} mnd")

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=y_labels,
            x=df["Dekking_maanden"],
            orientation="h",
            marker_color=cols,
            text=bar_texts,
            textfont=dict(size=11.5, color=ui.INK),
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}<br>Voorraaddekking: <b>%{x:.2f} maanden</b><extra></extra>",
            showlegend=False,
        )
    )
    # Duidelijke legenda onderaan
    for leg_lbl, leg_col, leg_border in [
        ("Stockout geweest (voorraad = 0)", ui.PASTEL_ROSE, ui.PASTEL_ROSE),
        ("Geen stockout (overig)", ui.GREY_MID, ui.GREY_MID),
    ]:
        fig.add_trace(
            go.Scatter(
                x=[None],
                y=[None],
                mode="markers",
                marker=dict(size=12, symbol="square", color=leg_col, line=dict(width=1.2, color=leg_border)),
                name=leg_lbl,
            )
        )

    max_x = max(float(df["Dekking_maanden"].max()), 1.8)
    _apply_paac_chrome(
        fig,
        "Dekking gereed product: A-artikel BT-TE viel 3× stil",
        "BT-TE (A) ligt te krap (0,38 mnd), terwijl C-artikel ST-TE (3,65 mnd) te hoog ligt",
        height=315,
        show_legend=True,
        margin_l=92,
        margin_r=160,
        margin_t=62,
        margin_b=76,
    )
    fig.update_layout(bargap=0.24, legend=dict(y=-0.27))
    fig.update_xaxes(
        title_text="Voorraaddekking (maanden)",
        range=[0, max_x * 1.42],
        showgrid=True,
        gridcolor="#ECE9E2",
    )
    fig.update_yaxes(showgrid=False, tickfont=dict(size=10.5, color=ui.INK))
    return fig


def build_planken_weeks_plotly(planken_df: pd.DataFrame) -> go.Figure:
    """Pagina 3 onder: Grondstofdekking in weken vs. maximale levertijd per houtsoort."""
    if planken_df.empty:
        return _apply_paac_chrome(go.Figure(), "Grondstofvoorraad in weken")

    df = planken_df.sort_values("Dekking_weken", ascending=True).reset_index(drop=True)
    y_lbls = [f"<b>{r['Materiaal']}</b> ({r['GrondstofID']})" for _, r in df.iterrows()]
    cols = []
    texts = []
    for _, r in df.iterrows():
        dek_w = float(r["Dekking_weken"])
        lt_w = float(r.get("Levertijd_weken", 0.0))
        if dek_w < lt_w:
            cols.append(ui.PASTEL_ROSE)
            texts.append(f"<b>{dek_w:.1f} wkn  (krap vs. {lt_w:.1f} wkn max. levertijd)</b>")
        else:
            cols.append(ui.GREY_MID)
            texts.append(f"{dek_w:.1f} wkn  (ruim boven {lt_w:.1f} wkn levertijd)")

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=y_lbls,
            x=df["Dekking_weken"],
            name="Huidige plankenvoorraad (weken)",
            orientation="h",
            width=0.52,
            marker_color=cols,
            text=texts,
            textfont=dict(size=11.5, color=ui.INK),
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}<br>Voorraaddekking: <b>%{x:.1f} weken</b><extra></extra>",
        )
    )
    if "Levertijd_weken" in df.columns:
        fig.add_trace(
            go.Scatter(
                y=y_lbls,
                x=df["Levertijd_weken"],
                mode="markers",
                name="Langste levertijd leveranciersbestand (weken)",
                marker=dict(symbol="line-ns-open", size=22, line=dict(width=3.2, color=ui.INK)),
                hovertemplate="%{y}<br>Max. levertijd: <b>%{x:.1f} weken</b><extra></extra>",
            )
        )

    max_x = max(float(df["Dekking_weken"].max()), float(df.get("Levertijd_weken", pd.Series([6.0])).max()), 6.0)
    _apply_paac_chrome(
        fig,
        "Grondstofvoorraad (planken): Noten-buffer (3,7 wkn) dekt VS-levertijd (5,7 wkn) niet",
        "Staaf = huidige voorraad in weken verbruik · Zwart streepje = langste levertijd per houtsoort",
        height=215,
        margin_l=125,
        margin_r=265,
        margin_t=56,
        margin_b=72,
    )
    fig.update_layout(legend=dict(y=-0.46))
    fig.update_xaxes(title_text="Weken", range=[0, max_x * 1.52], showgrid=True, gridcolor="#ECE9E2")
    fig.update_yaxes(showgrid=False, tickfont=dict(size=11.5, color=ui.INK))
    return fig


# ======================================================================
# PAGINA 4 · CAPACITEIT & PERSONEEL
# ======================================================================
def build_station_capacity_plotly(st_df: pd.DataFrame) -> go.Figure:
    """Pagina 4 links: Bezetting per station — 3 stations in grijs, alleen het knelpunt in pastel-roos."""
    if st_df.empty:
        return _apply_paac_chrome(go.Figure(), "Station-bezetting (%)")

    df = st_df.sort_values("ProductielijnID").reset_index(drop=True)
    top_id = str(df.sort_values("Bezetting_pct", ascending=False).iloc[0]["ProductielijnID"])
    lbls = [f"<b>{r['ProductielijnID']}</b> · {r['Productielijn']}" for _, r in df.iterrows()]
    cols = [ui.PASTEL_ROSE if str(r["ProductielijnID"]) == top_id else ui.GREY_MID for _, r in df.iterrows()]
    txts = [
        f"<b>{r['Bezetting_pct']:.1f}%</b>" if str(r["ProductielijnID"]) == top_id else f"{r['Bezetting_pct']:.1f}%"
        for _, r in df.iterrows()
    ]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=lbls,
            y=df["Bezetting_pct"],
            name="Station-bezetting (%)",
            width=0.52,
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
            line=dict(color="#64748B", width=1.7, dash="dot"),
            hoverinfo="skip",
        )
    )
    max_y = max(float(df["Bezetting_pct"].max()), 92.0)
    _apply_paac_chrome(
        fig,
        "1 · Bezetting: alleen L3 Afwerking is knelpunt",
        "Pastel-roos = knelpunt (>80%) · Grijs = ruime overcapaciteit",
        height=305,
        show_legend=True,
        margin_l=58,
        margin_r=28,
        margin_t=60,
        margin_b=72,
    )
    fig.update_layout(legend=dict(y=-0.27))
    fig.update_xaxes(tickfont=dict(size=11.5, color=ui.INK))
    fig.update_yaxes(title_text="Bezetting (%)", ticksuffix="%", range=[0, max_y * 1.24])
    return fig


def build_absence_vs_temps_plotly(st_df: pd.DataFrame) -> go.Figure:
    """Pagina 4 rechts: Afwezigheidsuren (grijs) vs. ingehuurde invaller-uren (pastelblauw) per station."""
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
            marker_color=ui.GREY_MID,
            text=[f"{fmt_nl(v)}u" for v in df["Afwezig_uren"]],
            textfont=dict(size=11.0, color=ui.INK),
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{x}<br>Afwezigheid: <b>%{y:,.0f} uur</b><extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Ingehuurde invallers (uren)",
            x=lbls,
            y=df["Invaller_uren"],
            marker_color=ui.PASTEL_BLUE,
            text=[f"{fmt_nl(v)}u" for v in df["Invaller_uren"]],
            textfont=dict(size=11.0, color=ui.INK),
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{x}<br>Invallers: <b>%{y:,.0f} uur</b> (€ 28/u)<extra></extra>",
        )
    )
    max_y = max(float(df["Afwezig_uren"].max()), float(df["Invaller_uren"].max()), 500.0)
    _apply_paac_chrome(
        fig,
        "2 · Inhuur-mismatch: 0u opvang op L3, wél op L1 & L2",
        "Grijs = verzuimuren · Pastelblauw = ingehuurde flexuren (€ 28/u)",
        height=305,
        margin_l=58,
        margin_r=28,
        margin_t=60,
        margin_b=72,
    )
    fig.update_layout(barmode="group", bargap=0.24, legend=dict(y=-0.27))
    fig.update_xaxes(tickfont=dict(size=11.5, color=ui.INK))
    fig.update_yaxes(title_text="Uren in periode", range=[0, max_y * 1.28])
    return fig


def build_sickness_vs_vacation_ratio_plotly(st_df: pd.DataFrame) -> go.Figure:
    """100%-verhoudingshistogram: Ziekte (%) vs. Vakantie (%) per productielijn."""
    if st_df.empty:
        return _apply_paac_chrome(go.Figure(), "Verhouding Ziekte vs. Vakantie")

    df = st_df.sort_values("ProductielijnID").reset_index(drop=True)
    lbls = [f"<b>{r['ProductielijnID']}</b> · {r['Productielijn']}" for _, r in df.iterrows()]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Ziekte (ongepland %)",
            x=lbls,
            y=df["Ziek_pct"],
            marker_color=ui.PASTEL_ROSE,
            text=[f"{pct:.0f}% ({u:.0f}u)" for pct, u in zip(df["Ziek_pct"], df["Ziek_uren"])],
            textposition="inside",
            insidetextanchor="middle",
            textfont=dict(size=11, color=ui.INK),
            hovertemplate="%{x}<br>Ziekte: <b>%{y:.1f}%</b> (%{customdata:,.0f} u)<extra></extra>",
            customdata=df["Ziek_uren"],
        )
    )
    fig.add_trace(
        go.Bar(
            name="Vakantie (gepland %)",
            x=lbls,
            y=df["Vakantie_pct"],
            marker_color=ui.PASTEL_BLUE,
            text=[f"{pct:.0f}% ({u:.0f}u)" for pct, u in zip(df["Vakantie_pct"], df["Vakantie_uren"])],
            textposition="inside",
            insidetextanchor="middle",
            textfont=dict(size=11, color=ui.INK),
            hovertemplate="%{x}<br>Vakantie: <b>%{y:.1f}%</b> (%{customdata:,.0f} u)<extra></extra>",
            customdata=df["Vakantie_uren"],
        )
    )
    fig.add_hline(
        y=37.0,
        line_dash="dash",
        line_color="#B91C1C",
        line_width=1.8,
        annotation_text="CBS gem. industrie (37% ziekte)",
        annotation_position="top right",
        annotation_font=dict(size=10.5, color="#B91C1C"),
    )
    _apply_paac_chrome(
        fig,
        "4 · Verhouding Ziekte vs. Vakantie: alleen L3 (59%) zit boven 37% CBS-norm",
        "100%-verhouding per lijn (roos = ziekte · blauw = vakantie · rode stippellijn = 37% CBS industrie-gemiddelde)",
        height=315,
        margin_l=54,
        margin_r=24,
        margin_t=60,
        margin_b=72,
    )
    fig.update_layout(barmode="stack", bargap=0.28, legend=dict(y=-0.27))
    fig.update_xaxes(tickfont=dict(size=11.0, color=ui.INK))
    fig.update_yaxes(title_text="Aandeel (%)", ticksuffix="%", range=[0, 105])
    return fig


def build_l3_bottleneck_over_time_plotly(ts_df: pd.DataFrame) -> go.Figure:
    """Pagina 4 onder (volle breedte OVER DE TIJD):
    Verzuimpieken op knelpunt L3 (zonder invallers) duwen bezetting >100% en trekken direct de voorraad leeg.
    """
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    if ts_df.empty:
        return _apply_paac_chrome(fig, "Knelpunt L3 over de tijd")

    periodes = ts_df["Periode"].tolist()
    fig.add_trace(
        go.Bar(
            x=periodes,
            y=ts_df["L3_afwezig_uren"],
            name="Afwezigheid L3 (uren/mnd · 0u inval)",
            marker_color="#D8D2E1",
            opacity=0.75,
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
            line=dict(color="#9E3B52", width=3.2),
            marker=dict(size=6.5, color="#9E3B52"),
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
            line=dict(color="#4A6FA5", width=2.8),
            marker=dict(size=6.0, color="#4A6FA5"),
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
                marker=dict(size=11, symbol="diamond", color="#B91C1C", line=dict(width=1.4, color="#FFFFFF")),
                text=[f"<b>{int(v)} st (stockout)</b>" for v in so_rows["Voorraad_gereed_stuks"]],
                textposition="bottom center",
                textfont=dict(size=10, color="#B91C1C"),
                hovertemplate="<b>%{x} · STOCKOUT</b><br>Voorraad zakt naar %{y:.0f} tafels<extra></extra>",
            ),
            secondary_y=True,
        )

    fig.add_hline(y=100.0, line_dash="dash", line_color="#B91C1C", line_width=1.3, secondary_y=False)

    max_right = max(float(ts_df["L3_afwezig_uren"].max()), float(ts_df["Voorraad_gereed_stuks"].max()), 200.0)
    _apply_paac_chrome(
        fig,
        "3 · Over de tijd: afwezigheidspieken op L3 duwen bezetting >100% en trekken voorraad leeg",
        "Mrt–apr (384u verzuim) en sep (188u verzuim) op L3 zonder invallers halveren direct de eindvoorraad (rode ruit = stockout)",
        height=315,
        margin_l=58,
        margin_r=58,
        margin_t=60,
        margin_b=72,
    )
    fig.update_layout(legend=dict(y=-0.27))
    _apply_periode_ticks(fig, periodes)
    fig.update_yaxes(title_text="Bezetting L3 (%)", range=[0, 135], dtick=25, tickformat=".0f", ticksuffix="%", secondary_y=False)
    fig.update_yaxes(title_text="Verzuimuren / Voorraad (st)", range=[0, max_right * 1.18], showgrid=False, secondary_y=True)
    return fig
