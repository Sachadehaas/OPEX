"""Design-tokens, CSS en redactionele HTML-componenten voor De Tafelfabriek (tekentafel-stijl)."""

from __future__ import annotations

import html
from typing import Iterable, Tuple

import streamlit as st

# Werkplaats & tekentafel kleurenpalet (aansluitend op Week 3.html)
BG = "#F6F3EE"
SURFACE = "#FFFDF9"
SURFACE_ALT = "#F2ECE3"
BORDER = "#DDD6CC"
GRID = "#EAE3D9"
INK = "#1C242B"
MUTED = "#5E6870"
ACCENT = "#2B4C8C"
SAPPHIRE = "#1E40AF"
BERRY = "#BE185D"
VIOLET = "#6D28D9"
BLUEPRINT = "#1E3A5F"
CRIMSON = "#B91C1C"

# PAAC (Presenting as a Consultant) rustig grijs + pastel-accentpalet (0% groen, 0% oranje)
GREY_LIGHT = "#E2E8F0"
GREY_MID = "#CBD5E1"
GREY_DARK = "#94A3B8"
GREY_INK = "#64748B"
PASTEL_BLUE = "#5B7FA6"
PASTEL_BLUE_DARK = "#3B5B82"
PASTEL_BLUE_SOFT = "#DCE7F3"
PASTEL_ROSE = "#B56576"
PASTEL_ROSE_DARK = "#8E4152"
PASTEL_ROSE_SOFT = "#F3DDE2"
PASTEL_LAVENDER = "#8B7AA8"


def _esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def inject_studio_css() -> None:
    """Injecteer strakke typografie, verborgen sidebar en redactionele component-stijlen."""
    st.markdown(
        f"""
<style>
  @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

  html, body, [class*="css"], p, li, label, h1, h2, h3, h4, summary {{
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    color: {INK};
  }}

  /* Verberg standaard zijbalk voor maximale tekentafel-breedte */
  [data-testid="stSidebar"],
  [data-testid="collapsedControl"],
  [data-testid="stDecoration"] {{
    display: none !important;
  }}

  [data-testid="stHeader"] {{
    background: rgba(246, 243, 238, 0.92) !important;
    backdrop-filter: blur(6px);
  }}

  .stApp {{
    background-color: {BG};
  }}

  .block-container {{
    max-width: 1480px;
    padding-top: 2.6rem !important;
    padding-bottom: 1.5rem;
    padding-left: 1.8rem;
    padding-right: 1.8rem;
  }}

  /* Bovenste masthead */
  .tf-masthead {{
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    border-bottom: 1px solid {BORDER};
    padding-bottom: 0.65rem;
    margin-bottom: 0.75rem;
  }}
  .tf-eyebrow {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.70rem;
    font-weight: 600;
    letter-spacing: 0.10em;
    text-transform: uppercase;
    color: {ACCENT};
    margin-bottom: 0.15rem;
  }}
  .tf-title {{
    font-size: 1.55rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    color: {INK};
    margin: 0;
    line-height: 1.15;
  }}
  .tf-round-pill {{
    display: inline-block;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.74rem;
    font-weight: 600;
    color: {INK};
    background: {SURFACE};
    border: 1px solid {BORDER};
    padding: 0.25rem 0.65rem;
    border-radius: 4px;
  }}

  /* Sectie-eyebrow & kop */
  .tf-sec-head {{
    margin: 0.35rem 0 0.75rem 0;
  }}
  .tf-sec-title {{
    font-size: 1.25rem;
    font-weight: 700;
    letter-spacing: -0.015em;
    color: {INK};
    margin: 0;
    line-height: 1.25;
  }}
  .tf-sec-sub {{
    font-size: 0.88rem;
    color: {MUTED};
    margin-top: 0.2rem;
  }}

  /* Redactionele stat-strook met haarlijnen */
  .tf-stat-strip {{
    display: grid;
    grid-auto-flow: column;
    grid-auto-columns: 1fr;
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 6px;
    overflow: visible;
    margin-bottom: 0.85rem;
  }}
  .tf-tip {{
    position: relative;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: help;
    color: {PASTEL_BLUE_DARK};
    font-size: 0.92em;
    font-weight: 700;
    margin-left: 4px;
    vertical-align: middle;
  }}
  .tf-tip .tf-tip-box {{
    visibility: hidden;
    opacity: 0;
    position: absolute;
    left: 50%;
    top: calc(100% + 6px);
    transform: translateX(-50%);
    width: 280px;
    max-width: 80vw;
    padding: 0.55rem 0.7rem;
    border-radius: 6px;
    background: {INK};
    color: #FFFFFF;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    font-size: 0.74rem;
    font-weight: 400;
    line-height: 1.4;
    text-transform: none;
    letter-spacing: 0;
    box-shadow: 0 6px 18px rgba(15, 23, 42, 0.22);
    z-index: 9999;
    pointer-events: none;
    transition: opacity 0.12s ease;
  }}
  .tf-tip:hover .tf-tip-box {{
    visibility: visible;
    opacity: 1;
  }}
  .tf-stat-cell {{
    padding: 0.72rem 1rem;
    border-right: 1px solid {BORDER};
  }}
  .tf-stat-cell:last-child {{
    border-right: none;
  }}
  .tf-stat-label {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.68rem;
    font-weight: 600;
    letter-spacing: 0.07em;
    text-transform: uppercase;
    color: {MUTED};
    margin-bottom: 0.2rem;
  }}
  .tf-stat-val {{
    font-family: 'IBM Plex Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 1.35rem;
    font-weight: 700;
    color: {INK};
    line-height: 1.15;
  }}
  .tf-stat-note {{
    font-size: 0.76rem;
    color: {MUTED};
    margin-top: 0.18rem;
  }}
  .tf-stat-strip.tf-stat-compact .tf-stat-cell {{
    padding: 0.48rem 0.55rem;
  }}
  .tf-stat-strip.tf-stat-compact .tf-stat-label {{
    font-size: 0.58rem;
  }}
  .tf-stat-strip.tf-stat-compact .tf-stat-val {{
    font-size: 0.96rem;
  }}
  .tf-stat-strip.tf-stat-compact .tf-stat-note {{
    font-size: 0.66rem;
  }}
  .tf-stat-cell.tf-stat-warn .tf-stat-val,
  .tf-stat-cell.tf-stat-warn .tf-stat-note {{
    color: #B45309;
    font-weight: 600;
  }}
  .tf-stat-cell.tf-stat-danger .tf-stat-val,
  .tf-stat-cell.tf-stat-danger .tf-stat-note {{
    color: #B91C1C;
    font-weight: 600;
  }}

  /* Pull-quote voor CEO-zin, conclusies en actieve uitleg */
  .tf-pull-quote {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-left: 4px solid {ACCENT};
    border-radius: 0 6px 6px 0;
    padding: 0.85rem 1.1rem;
    margin: 0.45rem 0 0.9rem 0;
    min-height: 4.3rem;
  }}
  .tf-pull-quote .tf-pq-text {{
    font-size: 0.97rem;
    font-weight: 600;
    color: {INK};
    line-height: 1.45;
  }}
  .tf-pull-quote .tf-pq-sub {{
    font-size: 0.84rem;
    color: {MUTED};
    margin-top: 0.25rem;
    line-height: 1.4;
  }}

  /* Werkplaats-klokdisplay */
  .tf-clock-box {{
    background: {INK};
    color: {SURFACE};
    border-radius: 6px;
    padding: 0.65rem 0.95rem;
    text-align: center;
  }}
  .tf-clock-label {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.64rem;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #C9BEB0;
  }}
  .tf-clock-num {{
    font-family: 'IBM Plex Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 1.75rem;
    font-weight: 700;
    line-height: 1.1;
  }}

  /* Rustige kaartstijl voor Streamlit-elementen + vaste Volledig-scherm balk boven elke Plotly-grafiek */
  [data-testid="stPlotlyChart"] {{
    background: transparent;
    border: none;
    border-radius: 0;
    padding: 2.15rem 0 0 0 !important;
    overflow: visible !important;
  }}
  [data-testid="stPlotlyChart"] > div,
  [data-testid="stPlotlyChart"] .js-plotly-plot,
  [data-testid="stPlotlyChart"] .plot-container.plotly {{
    max-width: 100% !important;
    overflow: visible !important;
  }}
  [data-testid="stPlotlyChart"] .js-plotly-plot .plotly .modebar-container {{
    top: -30px !important;
    right: 2px !important;
    height: 28px !important;
  }}
  [data-testid="stPlotlyChart"] .js-plotly-plot .plotly .modebar {{
    background: transparent !important;
    box-shadow: none !important;
    display: flex !important;
    align-items: center !important;
    justify-content: flex-end !important;
    gap: 4px !important;
  }}
  [data-testid="stPlotlyChart"] .js-plotly-plot .plotly .modebar-group {{
    background: transparent !important;
    display: inline-flex !important;
    align-items: center !important;
    gap: 2px !important;
    padding: 0 !important;
  }}
  [data-testid="stPlotlyChart"] .js-plotly-plot .plotly a.modebar-btn {{
    display: inline-flex !important;
    align-items: center !important;
    padding: 3px 5px !important;
    border-radius: 5px;
  }}
  [data-testid="stPlotlyChart"] .js-plotly-plot .plotly a.modebar-btn svg path {{
    fill: {GREY_INK} !important;
  }}
  [data-testid="stPlotlyChart"] .js-plotly-plot .plotly a.modebar-btn:hover svg path {{
    fill: {INK} !important;
  }}
  /* Duidelijke 'Volledig scherm' knop op elke grafiek */
  [data-testid="stPlotlyChart"] .js-plotly-plot .plotly a.modebar-btn[data-title="Fullscreen"] {{
    gap: 5px;
    background: #F8F7F4 !important;
    border: 1px solid {BORDER} !important;
    padding: 3px 9px !important;
    margin-right: 4px;
    text-decoration: none !important;
  }}
  [data-testid="stPlotlyChart"] .js-plotly-plot .plotly a.modebar-btn[data-title="Fullscreen"]:hover {{
    border-color: {PASTEL_BLUE} !important;
    background: {PASTEL_BLUE_SOFT} !important;
  }}
  [data-testid="stPlotlyChart"] .js-plotly-plot .plotly a.modebar-btn[data-title="Fullscreen"] svg path {{
    fill: {INK} !important;
  }}
  [data-testid="stPlotlyChart"] .js-plotly-plot .plotly a.modebar-btn[data-title="Fullscreen"]::after {{
    content: "Volledig scherm";
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 0.71rem;
    font-weight: 700;
    color: {INK};
    line-height: 1;
  }}
  /* Sluit-knop in volledig-scherm modus */
  [data-testid="stPlotlyChart"] .js-plotly-plot .plotly a.modebar-btn[data-title="Close fullscreen"] {{
    gap: 6px;
    background: {PASTEL_BLUE} !important;
    border: 1px solid {PASTEL_BLUE_DARK} !important;
    padding: 4px 11px !important;
    margin-right: 4px;
    text-decoration: none !important;
  }}
  [data-testid="stPlotlyChart"] .js-plotly-plot .plotly a.modebar-btn[data-title="Close fullscreen"] svg path {{
    fill: #FFFFFF !important;
  }}
  [data-testid="stPlotlyChart"] .js-plotly-plot .plotly a.modebar-btn[data-title="Close fullscreen"]::after {{
    content: "Sluit volledig scherm (Esc)";
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 0.74rem;
    font-weight: 700;
    color: #FFFFFF;
    line-height: 1;
  }}

  /* PAAC Directie-slide kop & besluitkaart */
  .tf-paac-head {{
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 1rem;
    margin: 0.45rem 0 0.85rem 0;
    padding-bottom: 0.6rem;
    border-bottom: 1px solid {BORDER};
  }}
  .tf-paac-title {{
    font-size: 1.32rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    color: {INK};
    margin: 0.1rem 0 0 0;
    line-height: 1.25;
  }}
  .tf-paac-sub {{
    font-size: 0.87rem;
    color: {MUTED};
    margin-top: 0.24rem;
    line-height: 1.4;
  }}
  .tf-paac-pill {{
    flex-shrink: 0;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.71rem;
    font-weight: 600;
    color: {GREY_INK};
    background: {SURFACE};
    border: 1px solid {BORDER};
    padding: 0.28rem 0.65rem;
    border-radius: 999px;
    white-space: nowrap;
  }}
  .tf-paac-action {{
    display: flex;
    align-items: stretch;
    justify-content: space-between;
    gap: 1.25rem;
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-left: 4px solid {PASTEL_BLUE};
    border-radius: 0 8px 8px 0;
    padding: 0.9rem 1.15rem;
    margin: 0.55rem 0 0.75rem 0;
  }}
  .tf-paac-action-main {{
    flex: 1;
  }}
  .tf-paac-action-title {{
    font-size: 0.96rem;
    font-weight: 700;
    color: {INK};
    line-height: 1.4;
  }}
  .tf-paac-action-sub {{
    font-size: 0.84rem;
    color: {MUTED};
    margin-top: 0.22rem;
    line-height: 1.42;
  }}
  .tf-paac-owner {{
    flex-shrink: 0;
    display: flex;
    flex-direction: column;
    justify-content: center;
    border-left: 1px solid {BORDER};
    padding-left: 1.1rem;
    min-width: 195px;
  }}
  .tf-paac-owner-lbl {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.65rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: {GREY_INK};
  }}
  .tf-paac-owner-val {{
    font-size: 0.85rem;
    font-weight: 700;
    color: {INK};
    margin-top: 0.15rem;
  }}

  div[data-testid="stExpander"] {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 6px;
    color: {INK};
  }}
  div[data-testid="stExpander"] summary,
  div[data-testid="stExpander"] summary p {{
    color: {INK} !important;
    font-weight: 600;
  }}

  /* Leesbare KPI-Definitiekaarten & Opschoonlog-tabel (volledige tekstterugloop) */
  .tf-def-grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.9rem;
    margin: 0.5rem 0 1.2rem 0;
  }}
  @media (max-width: 900px) {{
    .tf-def-grid {{
      grid-template-columns: 1fr;
    }}
  }}
  .tf-def-card {{
    background: #FFFFFF;
    border: 1px solid {BORDER};
    border-top: 3px solid {PASTEL_BLUE};
    border-radius: 8px;
    padding: 1rem 1.15rem;
    color: {INK};
  }}
  .tf-def-top {{
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 0.75rem;
    margin-bottom: 0.55rem;
  }}
  .tf-def-kpi {{
    font-size: 1.02rem;
    font-weight: 800;
    color: {INK};
    margin: 0;
  }}
  .tf-def-goal {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.73rem;
    font-weight: 700;
    color: {PASTEL_BLUE_DARK};
    background: {PASTEL_BLUE_SOFT};
    padding: 0.2rem 0.55rem;
    border-radius: 999px;
    white-space: nowrap;
  }}
  .tf-def-formula {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.79rem;
    line-height: 1.45;
    color: {INK};
    background: #F8F7F4;
    border: 1px solid #E5E0D8;
    border-radius: 6px;
    padding: 0.52rem 0.7rem;
    margin-bottom: 0.65rem;
    word-break: break-word;
  }}
  .tf-def-meta {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.45rem 0.9rem;
    font-size: 0.82rem;
    line-height: 1.38;
    color: {INK};
  }}
  .tf-def-meta-lbl {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.66rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: {GREY_INK};
    display: block;
    margin-bottom: 0.08rem;
  }}
  .tf-clean-table-wrap {{
    background: #FFFFFF;
    border: 1px solid {BORDER};
    border-radius: 8px;
    overflow-x: auto;
    margin: 0.45rem 0 1.25rem 0;
  }}
  .tf-clean-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.85rem;
    line-height: 1.45;
    color: {INK};
  }}
  .tf-clean-table th {{
    background: #F1EFEA;
    color: {INK};
    font-weight: 700;
    text-align: left;
    padding: 0.65rem 0.85rem;
    border-bottom: 1px solid {BORDER};
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }}
  .tf-clean-table td {{
    padding: 0.65rem 0.85rem;
    border-bottom: 1px solid #EFECE6;
    vertical-align: top;
    color: {INK};
    white-space: normal;
  }}
  .tf-clean-table tr:nth-child(even) td {{
    background: #FAF9F6;
  }}
  .tf-clean-table tr:last-child td {{
    border-bottom: none;
  }}

  .stButton > button {{
    border-radius: 5px;
    border: 1px solid {BORDER};
    background-color: {SURFACE};
    color: {INK};
    font-weight: 600;
  }}
  .stButton > button:hover {{
    border-color: {ACCENT};
    color: {ACCENT};
  }}

  hr {{
    border-color: {BORDER};
    margin: 1.1rem 0;
  }}
</style>
""",
        unsafe_allow_html=True,
    )


def render_stat_strip(items: Iterable[tuple], compact: bool = False) -> None:
    """Render een strakke horizontale stat-strook: [(label, waarde, subtekst[, tooltip[, tone]]), ...]."""
    cells = []
    for item in items:
        label, value, note = item[0], item[1], item[2]
        tooltip = item[3] if len(item) > 3 else ""
        tone = item[4] if len(item) > 4 else ""
        tip_html = (
            f' <span class="tf-tip">&#9432;<span class="tf-tip-box">{_esc(tooltip)}</span></span>'
            if tooltip
            else ""
        )
        note_html = f'<div class="tf-stat-note">{_esc(note)}</div>' if note else ""
        if tone == "danger":
            cell_cls = "tf-stat-cell tf-stat-danger"
        elif tone == "warn":
            cell_cls = "tf-stat-cell tf-stat-warn"
        else:
            cell_cls = "tf-stat-cell"
        cells.append(
            f'<div class="{cell_cls}">'
            f'<div class="tf-stat-label">{_esc(label)}{tip_html}</div>'
            f'<div class="tf-stat-val">{_esc(value)}</div>'
            f"{note_html}"
            f"</div>"
        )
    strip_cls = "tf-stat-strip tf-stat-compact" if compact else "tf-stat-strip"
    st.markdown(f'<div class="{strip_cls}">{"".join(cells)}</div>', unsafe_allow_html=True)


def render_pull_quote(eyebrow: str, text: str, sub: str = "", border_color: str = ACCENT) -> None:
    """Render een redactioneel citaat-/conclusieblok."""
    sub_html = f'<div class="tf-pq-sub">{_esc(sub)}</div>' if sub else ""
    st.markdown(
        f'<div class="tf-pull-quote" style="border-left-color:{border_color};">'
        f'<div class="tf-eyebrow" style="color:{border_color};">{_esc(eyebrow)}</div>'
        f'<div class="tf-pq-text">{_esc(text)}</div>'
        f"{sub_html}"
        f"</div>",
        unsafe_allow_html=True,
    )


def render_section_head(eyebrow: str, title: str, subtitle: str = "") -> None:
    sub_html = f'<div class="tf-sec-sub">{_esc(subtitle)}</div>' if subtitle else ""
    st.markdown(
        f'<div class="tf-sec-head">'
        f'<div class="tf-eyebrow">{_esc(eyebrow)}</div>'
        f'<h2 class="tf-sec-title">{_esc(title)}</h2>'
        f"{sub_html}"
        f"</div>",
        unsafe_allow_html=True,
    )


def render_paac_header(eyebrow: str, action_title: str, subtitle: str = "", pill: str = "", tooltip: str = "") -> None:
    """Render een PAAC (Presenting as a Consultant) conclusie-kop met optionele scope-badge en tooltip."""
    sub_html = f'<div class="tf-paac-sub">{_esc(subtitle)}</div>' if subtitle else ""
    pill_html = f'<div class="tf-paac-pill">{_esc(pill)}</div>' if pill else ""
    tip_html = (
        f' <span class="tf-tip">&#9432;<span class="tf-tip-box">{_esc(tooltip)}</span></span>'
        if tooltip
        else ""
    )
    st.markdown(
        f'<div class="tf-paac-head">'
        f'<div>'
        f'<div class="tf-eyebrow" style="color:{PASTEL_BLUE_DARK};">{_esc(eyebrow)}</div>'
        f'<h2 class="tf-paac-title">{_esc(action_title)}{tip_html}</h2>'
        f"{sub_html}"
        f"</div>"
        f"{pill_html}"
        f"</div>",
        unsafe_allow_html=True,
    )


def render_paac_action(
    wat_nu: str,
    waarom_sub: str,
    eigenaar: str,
    ritme: str = "Maandelijks",
    accent_color: str = PASTEL_BLUE,
) -> None:
    """Render een rustige directie-besluitkaart: Wat nu + Waarom links, Eigenaar & Ritme rechts."""
    st.markdown(
        f'<div class="tf-paac-action" style="border-left-color:{accent_color};">'
        f'<div class="tf-paac-action-main">'
        f'<div class="tf-eyebrow" style="color:{accent_color};">WAT NU · DIRECTIEBESLUIT</div>'
        f'<div class="tf-paac-action-title">{_esc(wat_nu)}</div>'
        f'<div class="tf-paac-action-sub">{_esc(waarom_sub)}</div>'
        f"</div>"
        f'<div class="tf-paac-owner">'
        f'<div class="tf-paac-owner-lbl">Eigenaar</div>'
        f'<div class="tf-paac-owner-val">{_esc(eigenaar)}</div>'
        f'<div class="tf-paac-owner-lbl" style="margin-top:0.38rem;">Opvolging</div>'
        f'<div class="tf-paac-sub" style="margin-top:0.08rem;">{_esc(ritme)}</div>'
        f"</div>"
        f"</div>",
        unsafe_allow_html=True,
    )


def render_definition_cards(cards: Iterable[dict]) -> None:
    """Render de KPI-definitiekaarten als een scherp leesbaar 2-koloms kaartenraster."""
    items_html = []
    for d in cards:
        items_html.append(
            f'<div class="tf-def-card">'
            f'<div class="tf-def-top">'
            f'<div class="tf-def-kpi">{_esc(d.get("KPI", ""))}</div>'
            f'<span class="tf-def-goal">Doel: {_esc(d.get("Doel", ""))}</span>'
            f"</div>"
            f'<div class="tf-def-formula">{_esc(d.get("Formule", ""))}</div>'
            f'<div class="tf-def-meta">'
            f'<div><span class="tf-def-meta-lbl">Bronnen</span>{_esc(d.get("Bronnen", ""))}</div>'
            f'<div><span class="tf-def-meta-lbl">Detailniveau</span>{_esc(d.get("Detailniveau", ""))}</div>'
            f'<div><span class="tf-def-meta-lbl">Eigenaar</span>{_esc(d.get("Eigenaar", ""))}</div>'
            f'<div><span class="tf-def-meta-lbl">Verversing</span>{_esc(d.get("Verversing", ""))}</div>'
            f"</div>"
            f"</div>"
        )
    st.markdown(f'<div class="tf-def-grid">{"".join(items_html)}</div>', unsafe_allow_html=True)


def render_clean_table(rows: Iterable[dict], columns: list[tuple[str, str]]) -> None:
    """Render een scherp leesbare HTML-tabel met automatische tekstterugloop."""
    ths = "".join(f"<th>{_esc(lbl)}</th>" for _, lbl in columns)
    trs = []
    for r in rows:
        tds = []
        for c_i, (k, _) in enumerate(columns):
            val = _esc(r.get(k, ""))
            style = ' style="font-weight:700;white-space:nowrap;"' if c_i == 0 else ""
            tds.append(f"<td{style}>{val}</td>")
        trs.append(f"<tr>{''.join(tds)}</tr>")
    st.markdown(
        f'<div class="tf-clean-table-wrap"><table class="tf-clean-table">'
        f"<thead><tr>{ths}</tr></thead><tbody>{''.join(trs)}</tbody></table></div>",
        unsafe_allow_html=True,
    )


def render_clean_df(df) -> None:
    """Render een pandas DataFrame als een rustige, hoog-contrasterende HTML-tabel."""
    cols = [(str(c), str(c).replace("_", " ")) for c in df.columns]
    recs = []
    for _, row in df.iterrows():
        d = {}
        for c in df.columns:
            v = row[c]
            if isinstance(v, float):
                if "EUR" in str(c) or c in ("Omzet",):
                    d[str(c)] = f"€ {v:,.0f}" if abs(v) >= 100 else f"€ {v:,.2f}"
                elif "pct" in str(c).lower():
                    d[str(c)] = f"{v:.1f}%"
                else:
                    d[str(c)] = f"{v:,.2f}" if (v % 1 != 0) else f"{int(v):,}"
            else:
                d[str(c)] = str(v)
        recs.append(d)
    render_clean_table(recs, cols)


PLOTLY_CONFIG = {
    "displayModeBar": True,
    "displaylogo": False,
    "modeBarButtonsToRemove": [
        "lasso2d",
        "select2d",
        "pan2d",
        "autoScale2d",
        "hoverClosestCartesian",
        "hoverCompareCartesian",
        "toggleSpikelines",
    ],
    "toImageButtonOptions": {
        "format": "png",
        "scale": 2,
    },
}


def render_plotly(fig, key: str | None = None) -> None:
    """Render een Plotly-grafiek met altijd zichtbare 'Volledig scherm'-knop, zoom/reset en PNG-export."""
    st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG, key=key)
