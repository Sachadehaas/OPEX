"""Plotly-visualisaties voor Opdracht 3 in eenduidige werkplaats- & tekentafel-stijl."""

from __future__ import annotations

from typing import Dict, List, Optional

import plotly.graph_objects as go

from opdracht3 import data as d3
from shared import ui_theme as ui

_FONT = dict(family="Plus Jakarta Sans, Helvetica, Arial, sans-serif", color=ui.INK)


def build_board_plotly(board_rows: List[Dict[str, object]], k: int) -> go.Figure:
    """Het bord bij klokstand k: hoeveel orders zijn bezig vs. wachten per stap."""
    steps_rev = [r["Stap"] for r in reversed(board_rows)]
    bezig_vals = [int(r["bezig"]) for r in reversed(board_rows)]
    wacht_vals = [int(r["wachten"]) for r in reversed(board_rows)]
    bezig_txt = [", ".join(r["orders_bezig"]) for r in reversed(board_rows)]
    wacht_txt = [", ".join(r["orders_wachten"]) for r in reversed(board_rows)]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=steps_rev,
            x=bezig_vals,
            name="bezig",
            orientation="h",
            marker_color=ui.SAPPHIRE,
            text=[str(v) if v > 0 else "" for v in bezig_vals],
            textposition="inside",
            customdata=bezig_txt,
            hovertemplate="<b>%{y}</b><br>Bezig: %{x}<br>Orders: %{customdata}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            y=steps_rev,
            x=wacht_vals,
            name="wachten",
            orientation="h",
            marker_color=ui.BERRY,
            text=[str(v) if v > 0 else "" for v in wacht_vals],
            textposition="inside",
            customdata=wacht_txt,
            hovertemplate="<b>%{y}</b><br>Wachten: %{x}<br>Orders: %{customdata}<extra></extra>",
        )
    )

    max_x = max(3, max((int(r["totaal"]) for r in board_rows), default=0) + 1)
    fig.update_layout(
        title=dict(text=f"Het bord bij klokstand {k}", font=dict(size=14, color=ui.INK)),
        font=_FONT,
        barmode="stack",
        height=470,
        margin=dict(l=160, r=20, t=50, b=44),
        plot_bgcolor=ui.SURFACE,
        paper_bgcolor=ui.SURFACE,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        xaxis=dict(title="aantal orders", range=[0, max_x], dtick=1, gridcolor=ui.GRID),
        yaxis=dict(title="", gridcolor=ui.SURFACE_ALT),
    )
    return fig


def build_gantt_all_orders_plotly(
    order_rows: List[d3.RoundOrderRow],
    eventlog: List[d3.EventLogRow],
    k: int,
    selected_order: Optional[str] = None,
) -> go.Figure:
    """De Gantt (opdracht 2D): alle orders onder elkaar, blauw=bezig, magenta=wachten, lijn bij klokstand k."""
    fig = go.Figure()
    order_ids = [r.order_id for r in order_rows]
    ev_by_order: Dict[str, List[d3.EventLogRow]] = {}
    for ev in eventlog:
        ev_by_order.setdefault(ev.Order, []).append(ev)

    bezig_leg = False
    wacht_leg = False
    for r in order_rows:
        evs = ev_by_order.get(r.order_id, [])
        is_sel = selected_order == r.order_id
        for ev in evs:
            if ev.Duur <= 0:
                continue
            col = ui.SAPPHIRE if ev.Soort == "bezig" else ui.BERRY
            show_leg = False
            if ev.Soort == "bezig" and not bezig_leg:
                show_leg = True
                bezig_leg = True
            elif ev.Soort == "wachten" and not wacht_leg:
                show_leg = True
                wacht_leg = True
            fig.add_trace(
                go.Bar(
                    y=[r.order_id],
                    x=[-ev.Duur],
                    base=[ev.Begin_klok],
                    orientation="h",
                    name=ev.Soort,
                    legendgroup=ev.Soort,
                    showlegend=show_leg,
                    marker=dict(
                        color=col,
                        opacity=1.0 if (selected_order is None or is_sel) else 0.42,
                        line=dict(color=ui.INK if is_sel else ui.SURFACE, width=1.8 if is_sel else 0.5),
                    ),
                    hovertemplate=(
                        f"<b>{r.order_id}</b> ({r.klant})<br>"
                        f"Stap: <b>{ev.Stap}</b> ({ev.Soort})<br>"
                        f"Klok: {ev.Begin_klok} -> {ev.Eind_klok} ({ev.Duur} min)<extra></extra>"
                    ),
                )
            )
        if not r.heeft_papiertje:
            marker_x = r.vrijgave if r.vrijgave is not None else 10
            fig.add_trace(
                go.Scatter(
                    x=[marker_x],
                    y=[r.order_id],
                    mode="markers+text",
                    text=["geen papiertje"],
                    textposition="middle right",
                    marker=dict(symbol="x", size=8, color=ui.CRIMSON),
                    showlegend=False,
                    hovertemplate=f"<b>{r.order_id}</b> ({r.klant})<br>Geen orderpapiertje gekregen<extra></extra>",
                )
            )
        elif not evs:
            marker_x = r.vrijgave if r.vrijgave is not None else 10
            fig.add_trace(
                go.Scatter(
                    x=[marker_x],
                    y=[r.order_id],
                    mode="markers+text",
                    text=["0 min"],
                    textposition="middle right",
                    marker=dict(symbol="circle", size=7, color=ui.MUTED),
                    showlegend=False,
                    hovertemplate=f"<b>{r.order_id}</b> ({r.klant})<br>Alle stappen duur 0 min<extra></extra>",
                )
            )

    fig.add_vline(
        x=k,
        line_color=ui.BLUEPRINT,
        line_width=2.6,
        annotation_text=f"klok {k}",
        annotation_position="bottom right",
        annotation_font=dict(color=ui.BLUEPRINT, size=11),
    )

    gantt_title = f"De Gantt (2D): uitgelicht {selected_order}" if selected_order else "De Gantt (2D): één rij per order"
    fig.update_layout(
        title=dict(text=gantt_title, font=dict(size=14, color=ui.INK)),
        font=_FONT,
        barmode="overlay",
        height=max(470, 30 * len(order_rows) + 95),
        margin=dict(l=115, r=20, t=50, b=48),
        plot_bgcolor=ui.SURFACE,
        paper_bgcolor=ui.SURFACE,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        xaxis=dict(title="klokstand (telt af)", range=[25.5, -0.5], dtick=5, gridcolor=ui.GRID),
        yaxis=dict(categoryorder="array", categoryarray=list(reversed(order_ids)), gridcolor=ui.SURFACE_ALT),
    )
    return fig


def build_single_order_route_plotly(
    row: d3.RoundOrderRow,
    order_events: List[d3.EventLogRow],
    k: int,
) -> go.Figure:
    """Hele route van één gekozen order met huidige klokstand k gemarkeerd."""
    fig = go.Figure()
    if order_events:
        y_labels = [ev.Stap for ev in order_events]
        bezig_leg = False
        wacht_leg = False
        for ev in order_events:
            col = ui.SAPPHIRE if ev.Soort == "bezig" else ui.BERRY
            show_leg = False
            if ev.Soort == "bezig" and not bezig_leg:
                show_leg = True
                bezig_leg = True
            elif ev.Soort == "wachten" and not wacht_leg:
                show_leg = True
                wacht_leg = True
            dur = ev.Duur
            fig.add_trace(
                go.Bar(
                    y=[ev.Stap],
                    x=[-dur if dur > 0 else -0.15],
                    base=[ev.Begin_klok],
                    orientation="h",
                    name=ev.Soort,
                    legendgroup=ev.Soort,
                    showlegend=show_leg,
                    marker=dict(color=col, opacity=0.94 if dur > 0 else 0.3),
                    text=f"{dur}m" if dur > 0 else "0m",
                    textposition="inside" if dur >= 2 else "outside",
                    hovertemplate=(
                        f"<b>{ev.Stap}</b> ({ev.Rol})<br>"
                        f"{ev.Begin_klok} -> {ev.Eind_klok} ({dur} min, {ev.Soort})<extra></extra>"
                    ),
                )
            )
        fig.update_yaxes(categoryorder="array", categoryarray=list(reversed(y_labels)))

    fig.add_vline(
        x=k,
        line_color=ui.BLUEPRINT,
        line_width=2.3,
        annotation_text=f"nu: {k}",
        annotation_position="top left",
    )
    if row.beloofd is not None:
        fig.add_vline(
            x=row.beloofd,
            line_dash="dash",
            line_color=ui.ACCENT,
            line_width=1.6,
            annotation_text=f"beloofd: {row.beloofd}",
            annotation_position="bottom right",
        )

    fig.update_layout(
        title=dict(text=f"Route van {row.order_id} · {row.aantal}x {row.artikel} {row.kleur}", font=dict(size=13.5, color=ui.INK)),
        font=_FONT,
        barmode="overlay",
        height=340,
        margin=dict(l=160, r=20, t=50, b=44),
        plot_bgcolor=ui.SURFACE,
        paper_bgcolor=ui.SURFACE,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        xaxis=dict(title="klokstand (telt af)", range=[25.5, -0.5], dtick=5, gridcolor=ui.GRID),
        yaxis=dict(gridcolor=ui.SURFACE_ALT),
    )
    return fig


def build_wait_ranking_plotly(wait_rows: List[Dict[str, object]]) -> go.Figure:
    """Wachttijd per stap over alle orders samen, grootste wachtplek bovenaan (opdracht 2D)."""
    rev = list(reversed(wait_rows))
    fig = go.Figure(
        go.Bar(
            y=[r["Stap"] for r in rev],
            x=[int(r["Wachttijd_min"]) for r in rev],
            orientation="h",
            marker_color=ui.BERRY,
            text=[f"{r['Wachttijd_min']} min ({r['Aandeel_pct']}%)" for r in rev],
            textposition="outside",
            hovertemplate="<b>%{y}</b><br>Totale wachttijd: %{x} min<extra></extra>",
        )
    )
    max_w = max((int(r["Wachttijd_min"]) for r in wait_rows), default=5)
    fig.update_layout(
        title=dict(text="Wachttijd per stap over alle orders (2D)", font=dict(size=13.5, color=ui.INK)),
        font=_FONT,
        height=340,
        margin=dict(l=150, r=76, t=50, b=44),
        plot_bgcolor=ui.SURFACE,
        paper_bgcolor=ui.SURFACE,
        xaxis=dict(title="totale wachtminuten", range=[0, max_w * 1.28 + 2], gridcolor=ui.GRID),
        yaxis=dict(gridcolor=ui.SURFACE_ALT),
    )
    return fig


def build_cfd_plotly(cfd_rows: List[Dict[str, int]], k: int) -> go.Figure:
    """Extra 1: Cumulatieve stroom (orders binnen en geleverd per minuut)."""
    klokken = [r["klok"] for r in cfd_rows]
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=klokken,
            y=[r["binnen"] for r in cfd_rows],
            mode="lines+markers",
            name="Orders binnen",
            line=dict(color=ui.BLUEPRINT, width=2.4),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=klokken,
            y=[r["geleverd"] for r in cfd_rows],
            mode="lines+markers",
            name="Orders geleverd",
            line=dict(color=ui.SAPPHIRE, width=2.4),
            fill="tonexty",
            fillcolor="rgba(190, 24, 93, 0.14)",
        )
    )
    fig.add_vline(x=k, line_color=ui.INK, line_dash="dash", line_width=1.6, annotation_text=f"klok {k}")
    fig.update_layout(
        title=dict(text="Cumulatieve stroom (binnen vs. geleverd)", font=dict(size=13.5, color=ui.INK)),
        font=_FONT,
        height=330,
        margin=dict(l=52, r=20, t=50, b=44),
        plot_bgcolor=ui.SURFACE,
        paper_bgcolor=ui.SURFACE,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        xaxis=dict(title="klokstand (telt af)", range=[25.5, -0.5], dtick=5, gridcolor=ui.GRID),
        yaxis=dict(title="cumulatief aantal orders", dtick=2, gridcolor=ui.SURFACE_ALT),
    )
    return fig


def build_delivery_outcome_plotly(perf: Dict[str, object]) -> go.Figure:
    """Extra 2: Leverprestatie (op tijd, te laat, niet geleverd, geen papiertje)."""
    counts = perf["counts"]
    labels = ["Op tijd", "Te laat", "Niet geleverd (boete 25%)", "Geen papiertje"]
    vals = [int(counts[lbl]) for lbl in labels]
    cols = [ui.SAPPHIRE, ui.BERRY, ui.CRIMSON, "#9CA3AF"]

    fig = go.Figure(
        go.Bar(
            x=labels,
            y=vals,
            marker_color=cols,
            text=[str(v) for v in vals],
            textposition="outside",
        )
    )
    fig.update_layout(
        title=dict(
            text=f"Op tijd vs. te laat (Netto € {perf['netto']:.0f} = omzet € {perf['omzet']:.0f} - boetes € {perf['boetes']:.0f})",
            font=dict(size=13.0, color=ui.INK),
        ),
        font=_FONT,
        height=330,
        margin=dict(l=48, r=20, t=50, b=44),
        plot_bgcolor=ui.SURFACE,
        paper_bgcolor=ui.SURFACE,
        yaxis=dict(title="aantal klantorders", range=[0, max(3, max(vals) + 2)], dtick=1, gridcolor=ui.GRID),
    )
    return fig


def build_rush_vs_normal_plotly(breakdown_rows: List[Dict[str, object]]) -> go.Figure:
    """Extra 3: Spoed vs. Gewoon vs. Met afkeur & herstel."""
    cats = [r["Categorie"] for r in breakdown_rows]
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Gem. doorlooptijd (min)",
            x=cats,
            y=[float(r["Gem_doorlooptijd"]) for r in breakdown_rows],
            marker_color=ui.BLUEPRINT,
            text=[f"{r['Gem_doorlooptijd']}m" for r in breakdown_rows],
            textposition="outside",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Gem. wachttijd (min)",
            x=cats,
            y=[float(r["Gem_wachttijd"]) for r in breakdown_rows],
            marker_color=ui.BERRY,
            text=[f"{r['Gem_wachttijd']}m" for r in breakdown_rows],
            textposition="outside",
        )
    )
    max_y = max([float(r["Gem_doorlooptijd"]) for r in breakdown_rows] + [5.0])
    fig.update_layout(
        title=dict(text="Spoed vs. Gewoon vs. Afkeur/Herstel", font=dict(size=13.5, color=ui.INK)),
        font=_FONT,
        barmode="group",
        height=320,
        margin=dict(l=48, r=20, t=50, b=44),
        plot_bgcolor=ui.SURFACE,
        paper_bgcolor=ui.SURFACE,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        yaxis=dict(title="minuten per order", range=[0, max_y * 1.28 + 2], gridcolor=ui.GRID),
    )
    return fig


def build_utilization_plotly(util_rows: List[Dict[str, object]]) -> go.Figure:
    """Extra 4: Bezetting per station uit de momentopnames (Bezig / Wachten / Leeg %)."""
    rev = list(reversed(util_rows))
    stations = [r["Station"] for r in rev]
    fig = go.Figure()
    fig.add_trace(go.Bar(y=stations, x=[float(r["Bezig_pct"]) for r in rev], name="Bezig (%)", orientation="h", marker_color=ui.SAPPHIRE))
    fig.add_trace(go.Bar(y=stations, x=[float(r["Wachten_pct"]) for r in rev], name="Wachten (%)", orientation="h", marker_color=ui.BERRY))
    fig.add_trace(go.Bar(y=stations, x=[float(r["Leeg_pct"]) for r in rev], name="Leeg (%)", orientation="h", marker_color=ui.GRID))
    fig.update_layout(
        title=dict(text="Bezetting per station (25 minuten)", font=dict(size=13.5, color=ui.INK)),
        font=_FONT,
        barmode="stack",
        height=320,
        margin=dict(l=150, r=20, t=50, b=44),
        plot_bgcolor=ui.SURFACE,
        paper_bgcolor=ui.SURFACE,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        xaxis=dict(title="% van de 25 minuten", range=[0, 100], gridcolor=ui.GRID),
        yaxis=dict(gridcolor=ui.SURFACE_ALT),
    )
    return fig
