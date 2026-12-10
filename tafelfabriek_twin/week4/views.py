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
def build_overview_trend_plotly(monthly: pd.DataFrame, compare_yoy: bool = False) -> go.Figure:
    """Pagina 1: Omzet en standaardmarge in rustig grijs; alleen werkelijke brutomarge in pastel-roos.
    Bij compare_yoy=True: maand-op-maand vergelijking tussen 2025 en 2026.
    """
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    if monthly.empty:
        return _apply_paac_chrome(fig, "Geen maanddata in huidige selectie")

    if compare_yoy:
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
                marker_color=ui.GREY_LIGHT,
                hovertemplate="<b>%{x} 2025</b><br>Omzet: € %{y:,.0f}<extra></extra>",
            ),
            secondary_y=False,
        )
        fig.add_trace(
            go.Bar(
                x=x_lbls,
                y=omz_26,
                name="Omzet 2026 (€)",
                marker_color=ui.PASTEL_BLUE_SOFT,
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
                line=dict(color=ui.GREY_DARK, width=2.2, dash="dash"),
                marker=dict(size=5.5, color=ui.GREY_DARK),
                hovertemplate="<b>%{x} 2025</b><br>Werkelijke marge: %{y:.1f}%<extra></extra>",
            ),
            secondary_y=True,
        )
        fig.add_trace(
            go.Scatter(
                x=x_lbls,
                y=mrg_26,
                mode="lines+markers",
                name="Werkelijke marge 2026 (%)",
                line=dict(color=ui.PASTEL_ROSE, width=3.4),
                marker=dict(size=6.5, color=ui.PASTEL_ROSE),
                hovertemplate="<b>%{x} 2026</b><br>Werkelijke marge: %{y:.1f}%<extra></extra>",
            ),
            secondary_y=True,
        )
        _apply_paac_chrome(
            fig,
            "Vergelijking 2026 vs 2025 per maand: omzet blijft gelijk, marge daalt",
            "Klik op een item in de legenda om lijnen of staven aan/uit te zetten",
            height=425,
            margin_l=64,
            margin_r=64,
            margin_t=84,
            margin_b=92,
        )
        fig.update_layout(barmode="group")
        fig.update_yaxes(title_text="Omzet (€)", gridcolor="#ECE9E2", secondary_y=False)
        fig.update_yaxes(title_text="Brutomarge (%)", range=[14, 41], ticksuffix="%", showgrid=False, secondary_y=True)
        return fig

    periodes = monthly["Periode"].tolist()
    fig.add_trace(
        go.Bar(
            x=periodes,
            y=monthly["Omzet"],
            name="Maandomzet (€)",
            marker_color=ui.GREY_LIGHT,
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
            line=dict(color=ui.GREY_DARK, width=2.1, dash="dash"),
            hovertemplate="<b>%{x}</b><br>Standaardmarge: %{y:.1f}%<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.add_trace(
        go.Scatter(
            x=periodes,
            y=monthly["Werk_marge_pct"],
            mode="lines+markers",
            name="Werkelijke brutomarge (%) — focus",
            line=dict(color=ui.PASTEL_ROSE, width=3.4),
            marker=dict(size=6.5, color=ui.PASTEL_ROSE),
            hovertemplate="<b>%{x}</b><br>Werkelijke marge: %{y:.1f}%<extra></extra>",
        ),
        secondary_y=True,
    )

    first_r = monthly.iloc[0]
    last_r = monthly.iloc[-1]
    fig.add_annotation(
        x=first_r["Periode"],
        y=float(first_r["Werk_marge_pct"]),
        yref="y2",
        text=f"<b>Start: {first_r['Werk_marge_pct']:.1f}%</b>",
        showarrow=False,
        yshift=-20,
        xanchor="left",
        bgcolor="rgba(255,255,255,0.88)",
        font=dict(size=11.5, color=ui.PASTEL_ROSE_DARK),
    )
    fig.add_annotation(
        x=last_r["Periode"],
        y=float(last_r["Werk_marge_pct"]),
        yref="y2",
        text=f"<b>Nu: {last_r['Werk_marge_pct']:.1f}%</b>",
        showarrow=False,
        yshift=-20,
        xanchor="right",
        bgcolor="rgba(255,255,255,0.88)",
        font=dict(size=11.5, color=ui.PASTEL_ROSE_DARK),
    )

    _apply_paac_chrome(
        fig,
        "Werkelijke brutomarge zakt weg onder de vlakke standaardmarge",
        "Omzet in lichtgrijs (linker-as) · Werkelijke en standaard brutomarge % op rechter-as (klik in legenda om aan/uit te zetten)",
        height=420,
        margin_l=64,
        margin_r=64,
        margin_t=84,
        margin_b=92,
    )
    _apply_periode_ticks(fig, periodes)
    fig.update_yaxes(title_text="Omzet (€)", gridcolor="#ECE9E2", secondary_y=False)
    fig.update_yaxes(title_text="Brutomarge (%)", range=[14, 41], ticksuffix="%", showgrid=False, secondary_y=True)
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
        "Prijs per plank: één leverancier schiet +42% omhoog",
        f"{culprit_sup} ({culprit_mat}) drijft de inkoop op; overige 6 blijven vlak",
        height=395,
        margin_l=58,
        margin_r=115,
        margin_t=84,
        margin_b=76,
    )
    _apply_periode_ticks(fig, price_df["Periode"].tolist())
    fig.update_yaxes(title_text="EUR per plank", tickprefix="€ ", range=[0, max_y * 1.18])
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
    right_labels.append((f"{focus_wood} {end_val:.1f}%", end_val, ui.PASTEL_ROSE_DARK, True))

    last_x = periodes[-1]
    for txt, adj_y, col, is_bold in _deoverlap_y(right_labels, min_gap=3.6):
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
        f"Marge per houtsoort: alleen {focus_wood} zakt weg",
        "Eiken en Noten blijven op 31–33%, terwijl Teak halveert naar ~13%",
        height=395,
        margin_l=56,
        margin_r=102,
        margin_t=84,
        margin_b=76,
    )
    _apply_periode_ticks(fig, periodes)
    fig.update_yaxes(title_text="Brutomarge (%)", ticksuffix="%", range=[0, 42])
    return fig


def build_offerte_tco_plotly(tco_df: pd.DataFrame) -> go.Figure:
    """Pagina 2 onder: Duidelijke horizontale TCO-vergelijking met scheidingslijnen per houtsoort."""
    if tco_df.empty:
        return _apply_paac_chrome(go.Figure(), "Offertes op totale jaarkosten (TCO)")

    wood_order = {"Teak": 0, "Noten": 1, "Eiken": 2}
    df = tco_df.copy()
    df["_w_ord"] = df["Houtsoort"].map(lambda x: wood_order.get(str(x), 9))
    df = df.sort_values(["_w_ord", "Jaarkosten_TCO_EUR"], ascending=[False, False]).reset_index(drop=True)

    short_map = {
        "Westerwald Holzhandel GmbH": "Westerwald",
        "Houtgroothandel Lindeboom B.V.": "Lindeboom",
        "Pacific Timber Trading Inc.": "Pacific Timber (VS)",
        "De Tafelfabriek (zelf)": "Zelf zagen (eigen hal)",
        "Legnami del Friuli S.r.l.": "Legnami (IT)",
        "De Waal Houtimport": "De Waal",
    }

    labels = []
    colors = []
    texts = []
    for _, r in df.iterrows():
        raw_sup = str(r["Aanbieder"]).replace("Huidig: ", "")
        clean_sup = short_map.get(raw_sup, raw_sup[:22])
        is_cur = bool(r.get("Is_huidig", False))
        is_rec = bool(r.get("Aanbevolen", False))
        oid_short = "Huidig" if is_cur else str(r["OfferteID"]).replace("OF-2611-", "OF-")
        labels.append(f"<b>{r['Houtsoort']}</b> · {clean_sup} ({oid_short})")

        diff = float(r["Verschil_vs_huidig_EUR"])
        tco_k = float(r["Jaarkosten_TCO_EUR"]) / 1000.0
        if is_rec:
            colors.append(ui.PASTEL_BLUE)
            if diff < -500:
                texts.append(f"<b>€ {tco_k:.1f}k  (bespaart € {abs(diff)/1000:.1f}k/jr)</b>")
            else:
                texts.append(f"<b>€ {tco_k:.1f}k  (aanbevolen · laagste TCO)</b>")
        elif is_cur:
            colors.append(ui.GREY_DARK)
            texts.append(f"€ {tco_k:.1f}k  (huidig)")
        else:
            colors.append(ui.GREY_LIGHT)
            texts.append(f"€ {tco_k:.1f}k")

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=labels,
            x=df["Jaarkosten_TCO_EUR"],
            orientation="h",
            marker_color=colors,
            text=texts,
            textfont=dict(size=11.5, color=ui.INK),
            textposition="outside",
            cliponaxis=False,
            customdata=df[["Staffelprijs_EUR", "Vaste_en_afschrijving_EUR", "Capaciteit_opmerking"]],
            hovertemplate=(
                "%{y}<br>Totale TCO: <b>€ %{x:,.0f} / jaar</b><br>"
                "Prijs/plank: € %{customdata[0]:.2f} · Vast+afschr.: € %{customdata[1]:,.0f}/jr<br>"
                "%{customdata[2]}<extra></extra>"
            ),
            showlegend=False,
        )
    )
    # Duidelijke legenda-swatches onderaan
    for leg_lbl, leg_col in [
        ("Aanbevolen keuze (laagste TCO)", ui.PASTEL_BLUE),
        ("Huidig contract", ui.GREY_DARK),
        ("Overige offertes", ui.GREY_LIGHT),
    ]:
        fig.add_trace(
            go.Scatter(
                x=[None],
                y=[None],
                mode="markers",
                marker=dict(size=12, symbol="square", color=leg_col),
                name=leg_lbl,
            )
        )

    # Subtiele scheidingslijnen tussen Eiken, Noten en Teak
    woods = df["Houtsoort"].tolist()
    for i in range(1, len(woods)):
        if woods[i] != woods[i - 1]:
            fig.add_hline(y=i - 0.5, line_color="#CBD5E1", line_width=1.2, line_dash="dot")

    max_x = float(df["Jaarkosten_TCO_EUR"].max())
    _apply_paac_chrome(
        fig,
        "Totale jaarkosten (TCO) per houtsoort: zelf Teak zagen bespaart € 57,5k/jr",
        "Inclusief staffelkorting, kwalificatie en afschrijving · Exclusief € 26.000 reeds uitgegeven sunk cost",
        height=490,
        show_legend=True,
        margin_l=255,
        margin_r=210,
        margin_t=84,
        margin_b=74,
    )
    fig.update_layout(bargap=0.26)
    fig.update_xaxes(
        title_text="Jaarkosten TCO (€ / jaar)",
        tickprefix="€ ",
        range=[0, max_x * 1.36],
        showgrid=True,
        gridcolor="#ECE9E2",
    )
    fig.update_yaxes(showgrid=False, tickfont=dict(size=12, color=ui.INK))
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
        height=410,
        margin_l=60,
        margin_r=54,
        margin_t=84,
        margin_b=80,
    )
    fig.update_xaxes(categoryorder="array", categoryarray=codes, tickangle=-25, tickfont=dict(size=11.5, color=ui.INK))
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
        height=410,
        show_legend=True,
        margin_l=96,
        margin_r=175,
        margin_t=92,
        margin_b=80,
    )
    fig.update_layout(bargap=0.26)
    fig.update_xaxes(
        title_text="Voorraaddekking (maanden)",
        range=[0, max_x * 1.42],
        showgrid=True,
        gridcolor="#ECE9E2",
    )
    fig.update_yaxes(showgrid=False, tickfont=dict(size=12, color=ui.INK))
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
        height=285,
        margin_l=125,
        margin_r=265,
        margin_t=82,
        margin_b=70,
    )
    fig.update_xaxes(title_text="Weken", range=[0, max_x * 1.52], showgrid=True, gridcolor="#ECE9E2")
    fig.update_yaxes(showgrid=False, tickfont=dict(size=12, color=ui.INK))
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
        "Bezetting: alleen L3 Afwerking is knelpunt",
        "Pastel-roos = knelpunt (>80%) · Grijs = ruime overcapaciteit",
        height=395,
        show_legend=True,
        margin_l=58,
        margin_r=28,
        margin_t=84,
        margin_b=74,
    )
    fig.update_xaxes(tickfont=dict(size=12, color=ui.INK))
    fig.update_yaxes(title_text="Bezetting (%)", ticksuffix="%", range=[0, max_y * 1.22])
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
            textfont=dict(size=11.5, color=ui.INK),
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
            textfont=dict(size=11.5, color=ui.INK),
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{x}<br>Invallers: <b>%{y:,.0f} uur</b> (€ 28/u)<extra></extra>",
        )
    )
    max_y = max(float(df["Afwezig_uren"].max()), float(df["Invaller_uren"].max()), 500.0)
    _apply_paac_chrome(
        fig,
        "Inhuur-mismatch: 0u opvang op L3, wél op L1 & L2",
        "Grijs = verzuimuren · Pastelblauw = ingehuurde flexuren (€ 28/u)",
        height=395,
        margin_l=58,
        margin_r=28,
        margin_t=84,
        margin_b=74,
    )
    fig.update_layout(barmode="group", bargap=0.24)
    fig.update_xaxes(tickfont=dict(size=12, color=ui.INK))
    fig.update_yaxes(title_text="Uren in periode", range=[0, max_y * 1.26])
    return fig
