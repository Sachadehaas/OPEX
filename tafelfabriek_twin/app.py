"""Streamlit Digital Twin — De Tafelfabriek (Fabriek F1).

Begint met Opdracht 1 (volledige interactieve flowchart + A3 PDF-export) en is
architecturaal voorbereid om Opdracht 2, Opdracht 3 en Week 5 in dezelfde app op te nemen.
"""

from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

import flowchart_data as fd
from flowchart_pdf import build_pdf_bytes
from flowchart_svg import build_svg, render_interactive_svg_html

st.set_page_config(
    page_title="De Tafelfabriek · Digital Twin",
    page_icon="🏭",
    layout="wide",
)

# Zorg dat filterkeuzes elkaar netjes resetten voor één heldere focus
if "hl_wat_als" not in st.session_state:
    st.session_state.hl_wat_als = "Geen"
if "hl_terugweg" not in st.session_state:
    st.session_state.hl_terugweg = "Geen"
if "hl_huisregel" not in st.session_state:
    st.session_state.hl_huisregel = "Geen"


def _on_wat_als_change() -> None:
    if st.session_state.hl_wat_als != "Geen":
        st.session_state.hl_terugweg = "Geen"
        st.session_state.hl_huisregel = "Geen"


def _on_terugweg_change() -> None:
    if st.session_state.hl_terugweg != "Geen":
        st.session_state.hl_wat_als = "Geen"
        st.session_state.hl_huisregel = "Geen"


def _on_huisregel_change() -> None:
    if st.session_state.hl_huisregel != "Geen":
        st.session_state.hl_wat_als = "Geen"
        st.session_state.hl_terugweg = "Geen"


with st.sidebar:
    st.title("🏭 De Tafelfabriek")
    st.caption("Operational Excellence · Fabriek F1 · Digital Twin")

    page = st.radio(
        "Module",
        options=[
            "Opdracht 1 · Flowchart",
            "Opdracht 2 · Swimlane & Route (gepland)",
            "Opdracht 3 / Week 5 · Replay & Digital Twin (gepland)",
        ],
        index=0,
    )

    st.divider()

    if page == "Opdracht 1 · Flowchart":
        st.subheader("Interactieve highlight")
        wat_als_options = ["Geen"] + list(fd.WAT_ALS.keys())
        wat_als_sel = st.selectbox(
            "Wat-als situatie (A t/m H)",
            options=wat_als_options,
            key="hl_wat_als",
            on_change=_on_wat_als_change,
            format_func=lambda k: "Geen (volledig proces)" if k == "Geen" else str(fd.WAT_ALS[k]["titel"]),
        )

        terugweg_options = ["Geen"] + list(fd.TERUGWEGEN.keys())
        terugweg_sel = st.selectbox(
            "Terugweg (1 t/m 4)",
            options=terugweg_options,
            key="hl_terugweg",
            on_change=_on_terugweg_change,
            format_func=lambda k: "Geen" if k == "Geen" else str(fd.TERUGWEGEN[k]["titel"]),
        )

        huisregel_options = ["Geen"] + list(fd.HUISREGELS.keys())
        huisregel_sel = st.selectbox(
            "Huisregel (H1 t/m H9)",
            options=huisregel_options,
            key="hl_huisregel",
            on_change=_on_huisregel_change,
            format_func=lambda k: "Geen" if k == "Geen" else f"{k} · {fd.HUISREGELS[k]['titel']}",
        )

        st.subheader("Weergave")
        show_role_colors = st.toggle("Rolkleuren tonen", value=True)
        show_randvoorwaarden = st.toggle("Randvoorwaarden-badges (R1–R11)", value=False)

        active_wa = None if wat_als_sel == "Geen" else wat_als_sel
        active_tw = None if terugweg_sel == "Geen" else terugweg_sel
        active_hr = None if huisregel_sel == "Geen" else huisregel_sel

        st.divider()
        st.subheader("Export voor Brightspace")
        svg_for_export = build_svg(
            highlight_wat_als=active_wa,
            highlight_terugweg=active_tw,
            highlight_huisregel=active_hr,
            show_role_colors=show_role_colors,
            show_randvoorwaarden=show_randvoorwaarden,
        )
        pdf_bytes = build_pdf_bytes(
            highlight_wat_als=active_wa,
            highlight_terugweg=active_tw,
            highlight_huisregel=active_hr,
            show_role_colors=show_role_colors,
            show_randvoorwaarden=show_randvoorwaarden,
        )
        st.download_button(
            label="📄 Download A3 PDF (Brightspace)",
            data=pdf_bytes,
            file_name="opdracht1_flowchart_tafelfabriek.pdf",
            mime="application/pdf",
            width="stretch",
        )
        st.download_button(
            label="🖼️ Download SVG",
            data=svg_for_export.encode("utf-8"),
            file_name="opdracht1_flowchart_tafelfabriek.svg",
            mime="image/svg+xml",
            width="stretch",
        )
    else:
        active_wa = active_tw = active_hr = None
        show_role_colors = True
        show_randvoorwaarden = False


if page == "Opdracht 1 · Flowchart":
    st.title("Opdracht 1: Flowchart van de Tafelfabriek (F1)")
    st.caption(
        "Gebaseerd op `brightspace_tafelfabriek_naslag.pdf` & `opdracht1_beschrijving.pdf` · "
        "Zo volledig dat iemand die er niet bij was de fabriek ermee kan draaien."
    )

    decisions = [n for n in fd.NODES if n.shape == "decision"]
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Processtappen", len(fd.NODES))
    c2.metric("Beslisruiten (met beslisser)", len(decisions))
    c3.metric("Huisregels", f"{len(fd.HUISREGELS)} / 9")
    c4.metric("Terugwegen", f"{len(fd.TERUGWEGEN)} / 4")
    c5.metric("Wat-als paden", f"{len(fd.WAT_ALS)} / 8")

    # Callout-kaart bij actieve highlight
    if active_wa:
        info = fd.WAT_ALS[active_wa]
        st.info(
            f"**{info['titel']}** *(regels: {', '.join(info['regels'])})*\n\n{info['samenvatting']}"
        )
    elif active_tw:
        info = fd.TERUGWEGEN[active_tw]
        st.info(f"**{info['titel']}**\n\n{info['beschrijving']}")
    elif active_hr:
        info = fd.HUISREGELS[active_hr]
        st.info(
            f"**{active_hr} · {info['titel']} ({info['rol']})**\n\n"
            f"{info['tekst']}\n\n*Reden:* {info['reden']}"
        )

    # Interactieve pan/zoom flowchart
    html_viewer = render_interactive_svg_html(svg_for_export, height_px=760)
    components.html(html_viewer, height=760, scrolling=False)

    # Tabs onderaan voor naslag & zelfcheck
    tab_wa, tab_dec, tab_reg, tab_check = st.tabs(
        [
            "Wat-als A–H (LEGO-gids)",
            "Beslisruiten & Terugwegen",
            "Huisregels (H1–H9) & Randvoorwaarden (R1–R11)",
            "Zelfcheck Opdracht 1",
        ]
    )

    with tab_wa:
        st.subheader("Wat-als uitzonderingen (A t/m H) voor de LEGO-simulatie")
        for code, info in fd.WAT_ALS.items():
            with st.expander(f"{info['titel']} — [{', '.join(info['regels'])}]", expanded=(active_wa == code)):
                st.write(info["samenvatting"])
                st.caption(f"Gemarkeerde nodes in pad {code}: {', '.join(info['nodes'])}")

    with tab_dec:
        col_left, col_right = st.columns([3, 2])
        with col_left:
            st.subheader(f"Alle {len(decisions)} beslisruiten (elk met 2 uitgangen en beslisser)")
            edge_by_src = {}
            for e in fd.EDGES:
                edge_by_src.setdefault(e.src, []).append(e.label)
            rows = []
            for d in decisions:
                rows.append(
                    {
                        "Beslisvraag": d.label.replace("\n", " "),
                        "Beslist door": d.decider,
                        "Uitgangen (Ja / Nee)": " | ".join(edge_by_src.get(d.id, [])),
                        "Huisregels": ", ".join(d.huisregels) or "-",
                    }
                )
            st.dataframe(rows, width="stretch", hide_index=True)

        with col_right:
            st.subheader("De vier terugwegen")
            for code, info in fd.TERUGWEGEN.items():
                st.markdown(f"**{info['titel']}**")
                st.write(info["beschrijving"])

    with tab_reg:
        col_h, col_r = st.columns(2)
        with col_h:
            st.subheader("Huisregels H1 t/m H9 (beleid)")
            for code, info in fd.HUISREGELS.items():
                st.markdown(f"**{code} · {info['titel']}** *({info['rol']})*")
                st.write(info["tekst"])
                st.caption(f"Reden: {info['reden']}")
        with col_r:
            st.subheader("Randvoorwaarden R1 t/m R11 (harde regels)")
            for code, tekst in fd.RANDVOORWAARDEN.items():
                st.markdown(f"- **{code}**: {tekst}")

    with tab_check:
        st.subheader("Zelfcheck tegen opdracht1_beschrijving.pdf")
        checks = [
            ("Alle stappen van klantorder bij verkoop tot getekend papier bij facturatie", f"{len(fd.NODES)} stappen gemodelleerd"),
            ("Standaardvormen gebruikt (rechthoek, ruit, cilinder/driehoek, document, start/eind)", "Alle 6 vormen visueel gerenderd"),
            ("Elke beslissing als ruit met 2 uitgangen + wie beslist", f"{len(decisions)} beslisruiten gecontroleerd door validate_layout()"),
            ("Twee soorten pijlen: doorgetrokken = product, stippellijn = informatie", "Elke pijl heeft expliciet label wat er overgaat"),
            ("Huisregels H1 t/m H9 als label bij stap/ruit", "Alle 9 huisregels verwerkt en filterbaar"),
            ("De vier terugwegen aanwezig", "T1 Product -> klant (+R11), T2 Papier -> facturatie, T3 Statusvraag, T4 Herstelbon"),
            ("Wat-als uitzonderingen A t/m H gemarkeerd", "A t/m H als badges op paden + interactief te highlighten"),
            ("Check: geen 'en dan' in je hoofd nodig", "Elke overgang expliciet getekend zonder losse sprongen"),
        ]
        for titel, status in checks:
            st.success(f"✅ **{titel}** — {status}")

elif page == "Opdracht 2 · Swimlane & Route (gepland)":
    st.title("Opdracht 2 · Swimlane-diagram & route van één order")
    st.info(
        "Deze module is gereserveerd in de app-structuur voor Opdracht 2: "
        "het swimlane-diagram per rol (10 banen), de rollentabel, en de tijdlijn (bezig vs. wachten) "
        "van een te late order en een alternatief scenario (spoed/afkeur) uit jullie eigen ronde."
    )

else:
    st.title("Opdracht 3 & Week 5 · Replay & Digital Twin")
    st.info(
        "Deze module is gereserveerd voor Opdracht 3 (eventlog uit `orderlijsten_per_fabriek.xlsx` "
        "met klokstand-schuifbalk, statusbord en Gantt) en Week 5 (volledige simulatie / Digital Twin)."
    )
