"""Plotly-visualisaties voor Opdracht 3 (Bord, Gantt 2D, Order-route, Wachttijd-ranking 2D en 4 Extra's)."""

from __future__ import annotations

from typing import Dict, List, Optional

import plotly.graph_objects as go

import opdracht3_data as d3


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
            marker_color="#2E9E5B",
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
            marker_color="#F59E0B",
            text=[str(v) if v > 0 else "" for v in wacht_vals],
            textposition="inside",
            customdata=wacht_txt,
            hovertemplate="<b>%{y}</b><br>Wachten: %{x}<br>Orders: %{customdata}<extra></extra>",
        )
    )

    max_x = max(3, max((int(r["totaal"]) for r in board_rows), default=0) + 1)
    fig.update_layout(
        title=dict(text=f"Het bord bij klokstand {k}: waar staan de orders?", font=dict(size=15, color="#0F172A")),
        barmode="stack",
        height=470,
        margin=dict(l=165, r=24, t=54, b=46),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        xaxis=dict(title="aantal orders", range=[0, max_x], dtick=1, gridcolor="#E2E8F0"),
        yaxis=dict(title="", gridcolor="#F1F5F9"),
    )
    return fig


def build_gantt_all_orders_plotly(
    order_rows: List[d3.RoundOrderRow],
    eventlog: List[d3.EventLogRow],
    k: int,
    selected_order: Optional[str] = None,
) -> go.Figure:
    """De Gantt (opdracht 2D): alle orders onder elkaar, groen=bezig, oranje=wachten, lijn bij klokstand k."""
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
            col = "#2E9E5B" if ev.Soort == "bezig" else "#F59E0B"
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
                        opacity=1.0 if (selected_order is None or is_sel) else 0.65,
                        line=dict(color="#0F172A" if is_sel else "#FFFFFF", width=1.4 if is_sel else 0.6),
                    ),
                    hovertemplate=(
                        f"<b>{r.order_id}</b> ({r.klant})<br>"
                        f"Stap: <b>{ev.Stap}</b> ({ev.Soort})<br>"
                        f"Klok: {ev.Begin_klok} -> {ev.Eind_klok} ({ev.Duur} min)<extra></extra>"
                    ),
                )
            )
        if not r.heeft_papiertje:
            # Order zonder papiertje toch in de Gantt tonen (op klok Afgeven)
            marker_x = r.vrijgave if r.vrijgave is not None else 10
            fig.add_trace(
                go.Scatter(
                    x=[marker_x],
                    y=[r.order_id],
                    mode="markers+text",
                    text=["geen papiertje"],
                    textposition="middle right",
                    marker=dict(symbol="x", size=9, color="#DC2626"),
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
                    marker=dict(symbol="circle", size=7, color="#64748B"),
                    showlegend=False,
                    hovertemplate=f"<b>{r.order_id}</b> ({r.klant})<br>Alle stappen duur 0 min<extra></extra>",
                )
            )

    fig.add_vline(
        x=k,
        line_color="#1D4ED8",
        line_width=2.8,
        annotation_text=f"klokstand {k}",
        annotation_position="bottom right",
        annotation_font=dict(color="#1D4ED8", size=11),
    )

    fig.update_layout(
        title=dict(text="De Gantt (2D): één rij per order, groen bezig, oranje wachten", font=dict(size=15, color="#0F172A")),
        barmode="overlay",
        height=max(470, 32 * len(order_rows) + 100),
        margin=dict(l=120, r=24, t=54, b=52),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        xaxis=dict(title="klokstand (telt af)", range=[25.5, -0.5], dtick=5, gridcolor="#E2E8F0"),
        yaxis=dict(categoryorder="array", categoryarray=list(reversed(order_ids)), gridcolor="#F1F5F9"),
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
            col = "#2E9E5B" if ev.Soort == "bezig" else "#F59E0B"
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
                    marker=dict(color=col, opacity=0.92 if dur > 0 else 0.3),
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
        line_color="#1D4ED8",
        line_width=2.5,
        annotation_text=f"nu: {k}",
        annotation_position="top left",
    )
    if row.beloofd is not None:
        fig.add_vline(
            x=row.beloofd,
            line_dash="dash",
            line_color="#0F172A",
            line_width=1.6,
            annotation_text=f"beloofd: {row.beloofd}",
            annotation_position="bottom right",
        )

    fig.update_layout(
        title=dict(text=f"Route van {row.order_id} · {row.aantal}x {row.artikel} {row.kleur} ({row.klant})", font=dict(size=14, color="#0F172A")),
        barmode="overlay",
        height=350,
        margin=dict(l=165, r=24, t=54, b=46),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        xaxis=dict(title="klokstand (telt af)", range=[25.5, -0.5], dtick=5, gridcolor="#E2E8F0"),
        yaxis=dict(gridcolor="#F1F5F9"),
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
            marker_color="#F59E0B",
            text=[f"{r['Wachttijd_min']} min ({r['Aandeel_pct']}%)" for r in rev],
            textposition="outside",
            hovertemplate="<b>%{y}</b><br>Totale wachttijd: %{x} min<extra></extra>",
        )
    )
    max_w = max((int(r["Wachttijd_min"]) for r in wait_rows), default=5)
    fig.update_layout(
        title=dict(text="Wachttijd per stap over alle orders samen (2D)", font=dict(size=14, color="#0F172A")),
        height=350,
        margin=dict(l=155, r=80, t=54, b=46),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        xaxis=dict(title="totale wachtminuten", range=[0, max_w * 1.28 + 2], gridcolor="#E2E8F0"),
        yaxis=dict(gridcolor="#F1F5F9"),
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
            name="Orders binnen (met papiertje)",
            line=dict(color="#1D4ED8", width=2.6),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=klokken,
            y=[r["geleverd"] for r in cfd_rows],
            mode="lines+markers",
            name="Orders geleverd",
            line=dict(color="#2E9E5B", width=2.6),
            fill="tonexty",
            fillcolor="rgba(245, 158, 11, 0.18)",
        )
    )
    fig.add_vline(x=k, line_color="#0F172A", line_dash="dash", line_width=1.8, annotation_text=f"klok {k}")
    fig.update_layout(
        title=dict(text="Extra 1 · Cumulatieve stroom (binnen vs. geleverd = onderhanden werk)", font=dict(size=13.5, color="#0F172A")),
        height=330,
        margin=dict(l=55, r=20, t=54, b=46),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        xaxis=dict(title="klokstand (telt af)", range=[25.5, -0.5], dtick=5, gridcolor="#E2E8F0"),
        yaxis=dict(title="cumulatief aantal orders", dtick=2, gridcolor="#F1F5F9"),
    )
    return fig


def build_delivery_outcome_plotly(perf: Dict[str, object]) -> go.Figure:
    """Extra 2: Leverprestatie (op tijd, te laat, niet geleverd, geen papiertje)."""
    counts = perf["counts"]
    labels = ["Op tijd", "Te laat", "Niet geleverd (boete 25%)", "Geen papiertje"]
    vals = [int(counts[lbl]) for lbl in labels]
    cols = ["#2E9E5B", "#F59E0B", "#DC2626", "#94A3B8"]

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
            text=f"Extra 2 · Op tijd vs. te laat (Netto € {perf['netto']:.0f} = omzet € {perf['omzet']:.0f} - boetes € {perf['boetes']:.0f})",
            font=dict(size=13.0, color="#0F172A"),
        ),
        height=330,
        margin=dict(l=50, r=20, t=54, b=46),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        yaxis=dict(title="aantal klantorders", range=[0, max(3, max(vals) + 2)], dtick=1, gridcolor="#E2E8F0"),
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
            marker_color="#1B4965",
            text=[f"{r['Gem_doorlooptijd']}m" for r in breakdown_rows],
            textposition="outside",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Gem. wachttijd (min)",
            x=cats,
            y=[float(r["Gem_wachttijd"]) for r in breakdown_rows],
            marker_color="#F59E0B",
            text=[f"{r['Gem_wachttijd']}m" for r in breakdown_rows],
            textposition="outside",
        )
    )
    max_y = max([float(r["Gem_doorlooptijd"]) for r in breakdown_rows] + [5.0])
    fig.update_layout(
        title=dict(text="Extra 3 · Spoed vs. Gewoon vs. Afkeur/Herstel (doorlooptijd & wachten)", font=dict(size=13.5, color="#0F172A")),
        barmode="group",
        height=330,
        margin=dict(l=50, r=20, t=54, b=46),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        yaxis=dict(title="minuten per order", range=[0, max_y * 1.28 + 2], gridcolor="#E2E8F0"),
    )
    return fig


def build_utilization_plotly(util_rows: List[Dict[str, object]]) -> go.Figure:
    """Extra 4: Bezetting per station uit de momentopnames (Bezig / Wachten / Leeg %)."""
    rev = list(reversed(util_rows))
    stations = [r["Station"] for r in rev]
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=stations,
            x=[float(r["Bezig_pct"]) for r in rev],
            name="Bezig (%)",
            orientation="h",
            marker_color="#2E9E5B",
        )
    )
    fig.add_trace(
        go.Bar(
            y=stations,
            x=[float(r["Wachten_pct"]) for r in rev],
            name="Wachten (%)",
            orientation="h",
            marker_color="#F59E0B",
        )
    )
    fig.add_trace(
        go.Bar(
            y=stations,
            x=[float(r["Leeg_pct"]) for r in rev],
            name="Leeg (%)",
            orientation="h",
            marker_color="#E2E8F0",
        )
    )
    fig.update_layout(
        title=dict(text="Extra 4 · Bezetting per station uit momentopnames (25 minuten)", font=dict(size=13.5, color="#0F172A")),
        barmode="stack",
        height=330,
        margin=dict(l=155, r=20, t=54, b=46),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        xaxis=dict(title="% van de 25 minuten", range=[0, 100], gridcolor="#E2E8F0"),
        yaxis=dict(gridcolor="#F1F5F9"),
    )
    return fig
