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


def _esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def inject_studio_css() -> None:
    """Injecteer strakke typografie, verborgen sidebar en redactionele component-stijlen."""
    st.markdown(
        f"""
<style>
  @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

  html, body, [class*="css"] {{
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
    padding-top: 3.8rem !important;
    padding-bottom: 2.5rem;
    padding-left: 2rem;
    padding-right: 2rem;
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
    overflow: hidden;
    margin-bottom: 0.85rem;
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

  /* Rustige kaartstijl voor Streamlit-elementen */
  [data-testid="stPlotlyChart"] {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 6px;
    padding: 0.35rem 0.45rem 0.15rem 0.45rem;
  }}

  div[data-testid="stExpander"] {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 6px;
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


def render_stat_strip(items: Iterable[Tuple[str, str, str]]) -> None:
    """Render een strakke horizontale stat-strook: [(label, waarde, subtekst), ...]."""
    cells = []
    for label, value, note in items:
        note_html = f'<div class="tf-stat-note">{_esc(note)}</div>' if note else ""
        cells.append(
            f'<div class="tf-stat-cell">'
            f'<div class="tf-stat-label">{_esc(label)}</div>'
            f'<div class="tf-stat-val">{_esc(value)}</div>'
            f"{note_html}"
            f"</div>"
        )
    st.markdown(f'<div class="tf-stat-strip">{"".join(cells)}</div>', unsafe_allow_html=True)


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
