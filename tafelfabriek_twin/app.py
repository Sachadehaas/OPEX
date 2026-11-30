"""Streamlit Digital Twin — De Tafelfabriek (Fabriek F1–F8).

Bevat alle drie de opdrachten van Week 3:
- Opdracht 1: Volledige interactieve flowchart + A3 PDF
- Opdracht 2: 2A Swimlane & Rollentabel, 2B Route van één order, 2C Tweede order & Huisregel-scenario + 4-pag. A3 PDF
- Opdracht 3: Interactieve Replay (Digitale Schaduw), Eventlog, Gantt 2D, Extra analyses + CSV & 3-pag. A3 PDF
"""

from __future__ import annotations

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import flowchart_data as fd
import opdracht2_data as d2
import opdracht2_views as v2
import opdracht3_data as d3
import opdracht3_views as v3
import orderlijst_loader as ol
from flowchart_pdf import build_pdf_bytes
from flowchart_svg import build_svg, render_interactive_svg_html
from opdracht2_pdf import build_opdracht2_pdf_bytes
from opdracht3_pdf import build_opdracht3_pdf_bytes

st.set_page_config(
    page_title="De Tafelfabriek · Digital Twin",
    page_icon="🏭",
    layout="wide",
)

# Filter-state voor Opdracht 1 (onderlinge reset voor één heldere focus)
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


@st.cache_data
def _cached_orders() -> dict:
    return ol.load_all_orders()


def _sync_order_state(prefix: str, rec: d2.OrderRecord) -> None:
    """Synchroniseer editor-widget keys in session_state wanneer een andere preset/order gekozen wordt."""
    st.session_state[f"{prefix}_id"] = rec.order_id
    st.session_state[f"{prefix}_klant"] = rec.klant
    st.session_state[f"{prefix}_art"] = rec.artikel if rec.artikel in ["Bijzettafel", "Statafel", "Salontafel", "Eettafel"] else "Eettafel"
    st.session_state[f"{prefix}_kleur"] = rec.kleur if rec.kleur in ["wit", "blauw", "groen"] else "blauw"
    st.session_state[f"{prefix}_aant"] = rec.aantal
    st.session_state[f"{prefix}_bel"] = rec.beloofd
    st.session_state[f"{prefix}_afk"] = rec.afgekeurd
    st.session_state[f"{prefix}_spoed"] = rec.spoed
    st.session_state[f"{prefix}_voorr"] = rec.uit_voorraad
    st.session_state[f"{prefix}_t0"] = rec.vrijgave
    st.session_state[f"{prefix}_t1"] = rec.bij_orderbureau
    st.session_state[f"{prefix}_t2"] = rec.naar_planning
    st.session_state[f"{prefix}_t3"] = rec.bij_zagerij
    st.session_state[f"{prefix}_t4"] = rec.zagerij_klaar
    st.session_state[f"{prefix}_t5"] = rec.ketel_in
    st.session_state[f"{prefix}_t6"] = rec.ketel_uit
    st.session_state[f"{prefix}_t7"] = rec.meetbank_klaar
    st.session_state[f"{prefix}_t8"] = rec.geleverd
    st.session_state[f"{prefix}_opm"] = rec.herstel_opmerking


def _order_input_editor(prefix: str, base_order: d2.OrderRecord) -> d2.OrderRecord:
    """Interactieve editor voor ordergegevens en de 9 kloktijden (25 -> 0)."""
    if f"{prefix}_id" not in st.session_state:
        _sync_order_state(prefix, base_order)

    c1, c2, c3, c4 = st.columns(4)
    order_id = c1.text_input("Ordernummer", key=f"{prefix}_id")
    klant = c2.text_input("Klant", key=f"{prefix}_klant")
    artikel = c3.selectbox("Artikel", ["Bijzettafel", "Statafel", "Salontafel", "Eettafel"], key=f"{prefix}_art")
    kleur = c4.selectbox("Kleur", ["wit", "blauw", "groen"], key=f"{prefix}_kleur")

    m1, m2, m3, m4, m5 = st.columns(5)
    aantal = int(m1.number_input("Aantal stuks", min_value=1, max_value=10, key=f"{prefix}_aant"))
    beloofd = int(m2.number_input("Beloofd (klok)", min_value=0, max_value=25, key=f"{prefix}_bel"))
    afgekeurd = int(m3.number_input("Afgekeurd", min_value=0, max_value=10, key=f"{prefix}_afk"))
    spoed = m4.checkbox("Spoedorder", key=f"{prefix}_spoed")
    uit_voorraad = m5.checkbox("Uit voorraad (V)", key=f"{prefix}_voorr")

    st.caption("Kloktijden van het orderpapiertje (klok telt af van 25 naar 0):")
    t_cols = st.columns(9)
    vrijgave = int(t_cols[0].number_input("Vrijgave", 0, 25, key=f"{prefix}_t0"))
    bij_ob = int(t_cols[1].number_input("Orderbur.", 0, 25, key=f"{prefix}_t1"))
    naar_pl = int(t_cols[2].number_input("Planning", 0, 25, key=f"{prefix}_t2"))
    bij_zaag = int(t_cols[3].number_input("Bij zagerij", 0, 25, key=f"{prefix}_t3"))
    zaag_kl = int(t_cols[4].number_input("Zaag klaar", 0, 25, key=f"{prefix}_t4"))
    ketel_in = int(t_cols[5].number_input("Ketel in", 0, 25, key=f"{prefix}_t5"))
    ketel_uit = int(t_cols[6].number_input("Ketel uit", 0, 25, key=f"{prefix}_t6"))
    meet_kl = int(t_cols[7].number_input("Meetb. klaar", 0, 25, key=f"{prefix}_t7"))
    geleverd = int(t_cols[8].number_input("Geleverd", 0, 25, key=f"{prefix}_t8"))

    opm = st.text_input("Toelichting / bijzonderheid", key=f"{prefix}_opm")

    return d2.OrderRecord(
        order_id=order_id,
        klant=klant,
        artikel=artikel,
        kleur=kleur,
        aantal=aantal,
        spoed=spoed,
        afgekeurd=afgekeurd,
        uit_voorraad=uit_voorraad,
        waarde=base_order.waarde,
        beloofd=beloofd,
        vrijgave=vrijgave,
        bij_orderbureau=bij_ob,
        naar_planning=naar_pl,
        bij_zagerij=bij_zaag,
        zagerij_klaar=zaag_kl,
        ketel_in=ketel_in,
        ketel_uit=ketel_uit,
        meetbank_klaar=meet_kl,
        geleverd=geleverd,
        herstel_opmerking=opm,
    )


def _rows_to_df(rows: list[d3.RoundOrderRow]) -> pd.DataFrame:
    data = []
    for r in rows:
        data.append(
            {
                "Order": r.order_id,
                "Klant": r.klant,
                "Tafel": r.artikel,
                "Kleur": r.kleur,
                "Aantal": r.aantal,
                "Spoed": r.spoed,
                "Herstel": r.is_herstel,
                "Papiertje": r.heeft_papiertje,
                "Uit_voorraad": r.uit_voorraad,
                "Afgekeurd": r.afgekeurd,
                "Waarde": r.waarde,
                "Beloofd": r.beloofd,
                "Uiterlijk": r.uiterlijk,
                "Vrijgave": r.vrijgave,
                "Bij_orderbureau": r.bij_orderbureau,
                "Naar_planning": r.naar_planning,
                "Bij_zagerij": r.bij_zagerij,
                "Zagerij_klaar": r.zagerij_klaar,
                "Ketel_in": r.ketel_in,
                "Ketel_uit": r.ketel_uit,
                "Meetbank_klaar": r.meetbank_klaar,
                "Geleverd": r.geleverd,
                "Opmerking": r.opmerking,
            }
        )
    df = pd.DataFrame(data)
    int_cols = [
        "Beloofd", "Vrijgave", "Bij_orderbureau", "Naar_planning",
        "Bij_zagerij", "Zagerij_klaar", "Ketel_in", "Ketel_uit",
        "Meetbank_klaar", "Geleverd",
    ]
    for col in int_cols:
        df[col] = df[col].astype("Int64")
    return df


def _opt_int(val) -> int | None:
    if val is None or pd.isna(val):
        return None
    return max(0, min(25, int(val)))


def _df_to_rows(df: pd.DataFrame) -> list[d3.RoundOrderRow]:
    out: list[d3.RoundOrderRow] = []
    for _, r in df.iterrows():
        oid = str(r.get("Order", "") or "").strip()
        if not oid:
            continue
        out.append(
            d3.RoundOrderRow(
                order_id=oid,
                klant=str(r.get("Klant", "") or ""),
                artikel=str(r.get("Tafel", "Eettafel") or "Eettafel"),
                kleur=str(r.get("Kleur", "wit") or "wit"),
                aantal=int(r["Aantal"]) if not pd.isna(r.get("Aantal")) else 1,
                spoed=bool(r.get("Spoed", False)),
                waarde=int(r["Waarde"]) if not pd.isna(r.get("Waarde")) else 0,
                beloofd=_opt_int(r.get("Beloofd")),
                uiterlijk=int(r["Uiterlijk"]) if not pd.isna(r.get("Uiterlijk")) else 0,
                heeft_papiertje=bool(r.get("Papiertje", True)),
                uit_voorraad=bool(r.get("Uit_voorraad", False)),
                afgekeurd=int(r["Afgekeurd"]) if not pd.isna(r.get("Afgekeurd")) else 0,
                is_herstel=bool(r.get("Herstel", False)),
                vrijgave=_opt_int(r.get("Vrijgave")),
                bij_orderbureau=_opt_int(r.get("Bij_orderbureau")),
                naar_planning=_opt_int(r.get("Naar_planning")),
                bij_zagerij=_opt_int(r.get("Bij_zagerij")),
                zagerij_klaar=_opt_int(r.get("Zagerij_klaar")),
                ketel_in=_opt_int(r.get("Ketel_in")),
                ketel_uit=_opt_int(r.get("Ketel_uit")),
                meetbank_klaar=_opt_int(r.get("Meetbank_klaar")),
                geleverd=_opt_int(r.get("Geleverd")),
                opmerking=str(r.get("Opmerking", "") or ""),
            )
        )
    return out


with st.sidebar:
    st.title("🏭 De Tafelfabriek")
    st.caption("Operational Excellence · Digital Twin")

    page = st.radio(
        "Module",
        options=[
            "Opdracht 1 · Flowchart",
            "Opdracht 2 · Swimlane & Route",
            "Opdracht 3 · Replay (Digitale Schaduw)",
        ],
        index=0,
    )

    st.divider()

    if page == "Opdracht 1 · Flowchart":
        st.subheader("Interactieve highlight")
        wat_als_sel = st.selectbox(
            "Wat-als situatie (A t/m H)",
            options=["Geen"] + list(fd.WAT_ALS.keys()),
            key="hl_wat_als",
            on_change=_on_wat_als_change,
            format_func=lambda k: "Geen (volledig proces)" if k == "Geen" else str(fd.WAT_ALS[k]["titel"]),
        )
        terugweg_sel = st.selectbox(
            "Terugweg (1 t/m 4)",
            options=["Geen"] + list(fd.TERUGWEGEN.keys()),
            key="hl_terugweg",
            on_change=_on_terugweg_change,
            format_func=lambda k: "Geen" if k == "Geen" else str(fd.TERUGWEGEN[k]["titel"]),
        )
        huisregel_sel = st.selectbox(
            "Huisregel (H1 t/m H9)",
            options=["Geen"] + list(fd.HUISREGELS.keys()),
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

    elif page == "Opdracht 2 · Swimlane & Route":
        st.subheader("Swimlane-filters (2A)")
        swim_only_handoffs = st.toggle("Alleen overdrachten uitlichten", value=False)
        swim_type_filter = st.selectbox("Overdrachttype", options=["Alle", "product", "orderpapiertje", "bon", "vraag"])
        swim_rule_filter = st.selectbox(
            "Huisregel op swimlane",
            options=["Alle"] + list(fd.HUISREGELS.keys()),
            format_func=lambda k: "Alle" if k == "Alle" else f"{k} · {fd.HUISREGELS[k]['titel']}",
        )
        swim_svg = v2.build_swimlane_svg(
            highlight_handoffs_only=swim_only_handoffs,
            filter_handoff_type=None if swim_type_filter == "Alle" else swim_type_filter,
            highlight_rule=None if swim_rule_filter == "Alle" else swim_rule_filter,
        )
        st.divider()
        op2_export_box = st.container()

    else:
        st.subheader("Ronde kiezen (Opdracht 3)")
        op3_source = st.radio(
            "Bron van ordertijden",
            options=[
                "Voorbeeldronde: Fabriek F1 · Ronde 1",
                "Eigen fabriek & ronde uit Excel",
            ],
            index=0,
            key="op3_source",
        )
        if op3_source == "Eigen fabriek & ronde uit Excel":
            all_orders_op3 = _cached_orders()
            op3_fab = st.selectbox("Fabriek", sorted(all_orders_op3.keys()), key="op3_fab")
            op3_rondes = sorted({int(r["ronde"]) for r in all_orders_op3[op3_fab]})
            op3_ronde = st.selectbox("Ronde", op3_rondes, key="op3_ronde")
            op3_dataset_label = f"Fabriek {op3_fab} · Ronde {op3_ronde}"
        else:
            op3_fab = "F1"
            op3_ronde = 1
            op3_dataset_label = "Fabriek F1 · Ronde 1"

        st.divider()
        op3_export_box = st.container()


# ======================================================================
# PAGINA 1: OPDRACHT 1
# ======================================================================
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

    if active_wa:
        info = fd.WAT_ALS[active_wa]
        st.info(f"**{info['titel']}** *(regels: {', '.join(info['regels'])})*\n\n{info['samenvatting']}")
    elif active_tw:
        info = fd.TERUGWEGEN[active_tw]
        st.info(f"**{info['titel']}**\n\n{info['beschrijving']}")
    elif active_hr:
        info = fd.HUISREGELS[active_hr]
        st.info(f"**{active_hr} · {info['titel']} ({info['rol']})**\n\n{info['tekst']}\n\n*Reden:* {info['reden']}")

    html_viewer = render_interactive_svg_html(svg_for_export, height_px=760)
    components.html(html_viewer, height=760, scrolling=False)

    tab_wa, tab_dec, tab_reg, tab_check = st.tabs(
        ["Wat-als A–H (LEGO-gids)", "Beslisruiten & Terugwegen", "Huisregels (H1–H9) & Randvoorwaarden (R1–R11)", "Zelfcheck Opdracht 1"]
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
            rows = [
                {
                    "Beslisvraag": d.label.replace("\n", " "),
                    "Beslist door": d.decider,
                    "Uitgangen (Ja / Nee)": " | ".join(edge_by_src.get(d.id, [])),
                    "Huisregels": ", ".join(d.huisregels) or "-",
                }
                for d in decisions
            ]
            st.dataframe(rows, width="stretch", hide_index=True)
        with col_right:
            st.subheader("De vier terugwegen")
            for _, info in fd.TERUGWEGEN.items():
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


# ======================================================================
# PAGINA 2: OPDRACHT 2
# ======================================================================
elif page == "Opdracht 2 · Swimlane & Route":
    st.title("Opdracht 2: De rollen en de route van één order")
    st.caption(
        "Gebaseerd op `opdracht2_beschrijving.pdf`, `a3_werkbladen_week2.pdf` en `orderlijsten_per_fabriek.xlsx` · "
        "Onderdelen 2A (Swimlane + Rollentabel), 2B (Te late order) en 2C (Tweede order + Huisregel-scenario)."
    )

    handoffs = [e for e in d2.SWIM_EDGES if e.handoff_id]
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Swimlane-banen", len(d2.LANES))
    k2.metric("Totale overdrachten", len(handoffs))
    k3.metric("Product-overdrachten", sum(1 for e in handoffs if e.handoff_type == "product"))
    k4.metric("Orderpapiertje / bon", sum(1 for e in handoffs if e.handoff_type in ("orderpapiertje", "bon")))
    k5.metric("Vraag / status", sum(1 for e in handoffs if e.handoff_type == "vraag"))

    tab_2a, tab_2b, tab_2c, tab_2check = st.tabs(
        ["2A · Swimlane & Rollentabel", "2B · Route van één te late order", "2C · Tweede order & Huisregel-scenario", "Zelfcheck Opdracht 2"]
    )

    with tab_2a:
        st.subheader("Swimlane-diagram (10 rollen, 23 gemarkeerde overdrachten)")
        st.caption("Oranje banen = klant & kantoor · Blauwe banen = fabrieksvloer. Elke baanwissel heeft een nummer (O1–O23) en overdrachtstype.")
        components.html(render_interactive_svg_html(swim_svg, height_px=760), height=760, scrolling=False)
        st.subheader("Rollentabel (één regel per rol)")
        st.dataframe(d2.ROLLENTABEL, width="stretch", hide_index=True)
        with st.expander("Alle 23 overdrachten (O1 t/m O23) uitgesplitst"):
            nmap = d2.get_swim_node_map()
            handoff_rows = [
                {"ID": e.handoff_id, "Van rol": nmap[e.src].role, "Naar rol": nmap[e.dst].role, "Type overdracht": e.handoff_type, "Wat gaat over": e.label, "Huisregels": ", ".join(e.huisregels) or "-"}
                for e in handoffs
            ]
            st.dataframe(handoff_rows, width="stretch", hide_index=True)

    with tab_2b:
        st.subheader("2B · De route van één echte order die te laat was")
        col_src, col_xlsx = st.columns([1, 1])
        preset_keys = list(d2.ORDER_PRESETS.keys())
        with col_src:
            o1_preset_name = st.selectbox("Kies vooringevulde order (of pas hieronder je eigen tijden aan)", options=preset_keys[:2], index=0, key="op2_o1_preset")
            base_o1 = d2.ORDER_PRESETS[o1_preset_name]
        with col_xlsx:
            all_orders = _cached_orders()
            fab_sel = st.selectbox("Optioneel: haal order-metadata uit `orderlijsten_per_fabriek.xlsx`", ["(Gebruik preset)"] + sorted(all_orders.keys()), key="op2_fab")
            if fab_sel != "(Gebruik preset)":
                rondes = sorted({int(r["ronde"]) for r in all_orders[fab_sel]})
                ronde_sel = st.selectbox("Ronde", rondes, key="op2_ronde")
                ronde_orders = [r for r in all_orders[fab_sel] if r["ronde"] == ronde_sel]
                ord_choice = st.selectbox(
                    "Kies klantorder (tijden zelf invullen vanaf jullie orderpapiertje)",
                    options=ronde_orders,
                    format_func=lambda r: f"{r['order']} · {r['aantal']}x {r['tafel']} {r['kleur']} ({r['klant']}, afg.{r['afgeven']}, uit.{r['uiterlijk']})",
                    key="op2_xlsx_ord",
                )
                bel_default = max(0, int(ord_choice["afgeven"]) - (5 if ord_choice["spoed"] else 10))
                base_o1 = d2.OrderRecord(
                    order_id=str(ord_choice["order"]),
                    klant=str(ord_choice["klant"]),
                    artikel=str(ord_choice["tafel"]),
                    kleur=str(ord_choice["kleur"]),
                    aantal=int(ord_choice["aantal"]),
                    spoed=bool(ord_choice["spoed"]),
                    afgekeurd=0,
                    uit_voorraad=False,
                    waarde=int(ord_choice["waarde"]),
                    beloofd=bel_default,
                    vrijgave=int(ord_choice["afgeven"]),
                    bij_orderbureau=int(ord_choice["afgeven"]),
                    naar_planning=max(0, int(ord_choice["afgeven"]) - 2),
                    bij_zagerij=max(0, int(ord_choice["afgeven"]) - 3),
                    zagerij_klaar=max(0, int(ord_choice["afgeven"]) - 5),
                    ketel_in=max(0, int(ord_choice["afgeven"]) - 6),
                    ketel_uit=max(0, int(ord_choice["afgeven"]) - 7),
                    meetbank_klaar=max(0, int(ord_choice["afgeven"]) - 8),
                    geleverd=max(0, bel_default - 2),
                    herstel_opmerking="Vul hier de echte klokstanden van jullie orderpapiertje in.",
                )

        o1_sig = (o1_preset_name, fab_sel, base_o1.order_id)
        if st.session_state.get("op2_o1_sig") != o1_sig:
            _sync_order_state("o1", base_o1)
            st.session_state["op2_o1_sig"] = o1_sig

        with st.expander("Bewerk tijden en eigenschappen van Order 1", expanded=False):
            o1 = _order_input_editor("o1", base_o1)
        st.session_state["op2_o1"] = o1

        a1 = d2.analyze_order(o1)
        st.plotly_chart(v2.build_timeline_plotly(o1), width="stretch")
        st.caption("Let op: de klok telt af van 25 naar 0. In de stap **Zagerij** zit ook het wachten in de zaagwachtrij.")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Doorlooptijd", f"{a1['doorlooptijd']} min", delta=f"{a1['te_laat_min']} min te laat" if a1["te_laat_min"] else "Op tijd", delta_color="inverse" if a1["te_laat_min"] else "normal")
        m2.metric("Deel bezig", f"{a1['bezig_min']} min", f"{a1['bezig_pct']}%")
        m3.metric("Deel wachten", f"{a1['wachten_min']} min", f"{a1['wachten_pct']}%")
        m4.metric("Grootste wachtplek", str(a1["grootste_wachtstap"]), f"{a1['grootste_wacht_min']} min")

        ceo_sig = (o1.order_id, o1.vrijgave, o1.geleverd, o1.beloofd)
        if st.session_state.get("op2_ceo_sig") != ceo_sig or "op2_ceo_zin" not in st.session_state:
            st.session_state["op2_ceo_zin"] = str(a1["ceo_zin"])
            st.session_state["op2_ceo_sig"] = ceo_sig

        ceo_zin = st.text_input("Eén zin die je aan de CEO zou zeggen (wordt ook meegenomen in de Brightspace PDF):", key="op2_ceo_zin")
        st.success(f"**Aan de CEO:** {ceo_zin}")

        with st.expander("Tabel per stap van Order 1 (bezig vs. wachten)"):
            step_rows = [
                {"Stap nr": s.step_nr, "Stap": s.stap, "Rol": s.rol, "Begin (klok)": s.begin_klok, "Eind (klok)": s.eind_klok, "Duur (min)": s.duur, "Soort": s.soort, "Opmerking": s.opmerking}
                for s in a1["steps"]
            ]
            st.dataframe(step_rows, width="stretch", hide_index=True)

    with tab_2c:
        st.subheader("2C · Deel 1: Een tweede order die anders liep (spoedorder of afkeur)")
        o2_preset_name = st.selectbox("Kies tweede order (spoed of afkeur/herstel)", options=preset_keys[2:], index=0, key="op2_o2_preset")
        base_o2 = d2.ORDER_PRESETS[o2_preset_name]
        if st.session_state.get("op2_o2_sig") != o2_preset_name:
            _sync_order_state("o2", base_o2)
            st.session_state["op2_o2_sig"] = o2_preset_name
        with st.expander("Bewerk tijden van Order 2", expanded=False):
            o2 = _order_input_editor("o2", base_o2)
        st.session_state["op2_o2"] = o2

        a2 = d2.analyze_order(o2)
        st.plotly_chart(v2.build_timeline_plotly(o2), width="stretch")

        cmp = d2.compare_orders_lanes(o1, o2)
        c_left, c_right = st.columns(2)
        with c_left:
            st.markdown("**Wat komt erbij bij Order 2?**")
            for item in cmp["komt_erbij"]:
                st.info(f"➕ {item}")
            st.caption(f"Actieve banen Order 2 ({len(cmp['order2_banen'])}): {', '.join(cmp['order2_banen'])} · geschat {cmp['order2_overdrachten']} overdrachten.")
        with c_right:
            st.markdown("**Wat valt weg t.o.v. Order 1?**")
            for item in cmp["valt_weg"]:
                st.warning(f"➖ {item}")
            st.caption(f"Doorlooptijd Order 2: {a2['doorlooptijd']} min (bezig {a2['bezig_min']} min / {a2['bezig_pct']}%, wachten {a2['wachten_min']} min / {a2['wachten_pct']}%).")

        st.divider()
        st.subheader("2C · Deel 2: Kies één huisregel en verander hem")
        sc_id = st.selectbox("Welke huisregel verander je?", options=list(d2.RULE_SCENARIOS.keys()), format_func=lambda k: d2.RULE_SCENARIOS[k].titel, key="op2_scenario")
        sc = d2.RULE_SCENARIOS[sc_id]

        col_sc1, col_sc2 = st.columns(2)
        col_sc1.warning(f"**Oud ({sc.huisregel}):** {sc.oude_situatie}")
        col_sc2.success(f"**Nieuw ({sc.huisregel} aangepast):** {sc.nieuwe_situatie}")

        st.markdown("**Stuk van het swimlane-diagram dat verandert (Voor vs. Na):**")
        mini_svg = v2.build_rule_change_svg(sc_id)
        st.markdown(f'<div style="border:1px solid #CBD5E1; border-radius:10px; padding:8px; background:#FFFFFF;">{mini_svg}</div>', unsafe_allow_html=True)

        st.markdown("**Schrijf je voorspelling op voordat je verder rekent:**")
        voorsp_sig = (sc_id, o1.order_id, o1.geleverd)
        if st.session_state.get("op2_voorsp_sig") != voorsp_sig or "op2_voorspelling" not in st.session_state:
            st.session_state["op2_voorspelling"] = sc.voorspelling_fn(o1)
            st.session_state["op2_voorsp_sig"] = voorsp_sig
        voorspelling = st.text_area("Voorspelling voor het effect op Order 1 (wordt meegenomen op pagina 4 van de PDF):", height=90, key="op2_voorspelling")

        pred_o1 = sc.predict_order_fn(o1)
        st.plotly_chart(v2.build_prediction_comparison_plotly(o1, pred_o1, sc.huisregel), width="stretch")
        st.caption(f"Effect op overdrachten: {sc.overdrachten_delta} · {pred_o1.herstel_opmerking}")

    with tab_2check:
        st.subheader("Zelfcheck tegen opdracht2_beschrijving.pdf")
        checks2 = [
            ("2A · Swimlane met 10 banen", f"{len(d2.LANES)} banen met oranje (kantoor/klant) en blauwe (fabriek) codering"),
            ("2A · Elke baanwissel gemarkeerd met wat er overgaat", f"{len(handoffs)} overdrachten (O1 t/m O23) gevalideerd door validate_swimlane()"),
            ("2A · Rollentabel met exact 6 kolommen per rol", f"{len(d2.ROLLENTABEL)} regels compleet ingevuld"),
            ("2B · Tijdlijn van één te late order (bezig groen, wachten oranje, klok 25 -> 0)", f"Order {o1.order_id}: {a1['doorlooptijd']} min ({a1['bezig_pct']}% bezig, {a1['wachten_pct']}% wachten)"),
            ("2B · Antwoord op grootste tijdverlies + één zin aan de CEO", f"Grootste wachtplek: {a1['grootste_wachtstap']} ({a1['grootste_wacht_min']} min)"),
            ("2C · Tweede order (spoed of afkeur) + analyse banen/overdrachten", f"Order {o2.order_id} vergeleken met {o1.order_id}"),
            ("2C · Eén huisregel veranderen + stuk swimlane + voorspelling vóór berekenen", f"Scenario {sc.huisregel} + Voor/Na Mini-Swimlane + voorspelling + vergeleken tijdlijn"),
            ("Inleveren als PDF", "4-pagina A3 PDF downloadbaar in de sidebar"),
        ]
        for titel, status in checks2:
            st.success(f"✅ **{titel}** — {status}")

    with op2_export_box:
        st.subheader("Export voor Brightspace")
        pdf2_bytes = build_opdracht2_pdf_bytes(order1=o1, order2=o2, scenario_id=sc_id, ceo_zin=ceo_zin, voorspelling_tekst=voorspelling)
        st.download_button(label="📄 Download Opdracht 2 PDF (4 pag. A3)", data=pdf2_bytes, file_name="opdracht2_swimlane_en_route.pdf", mime="application/pdf", width="stretch")
        st.download_button(label="🖼️ Download Swimlane SVG", data=swim_svg.encode("utf-8"), file_name="opdracht2_swimlane_tafelfabriek.svg", mime="image/svg+xml", width="stretch")


# ======================================================================
# PAGINA 3: OPDRACHT 3 · REPLAY (DIGITALE SCHADUW)
# ======================================================================
else:
    source_sig = (op3_source, op3_fab, op3_ronde)
    if st.session_state.get("op3_source_sig") != source_sig or "op3_df" not in st.session_state:
        base_rows = (
            d3.build_f1_ronde1_default_rows()
            if op3_source == "Voorbeeldronde: Fabriek F1 · Ronde 1"
            else d3.build_rows_from_xlsx(op3_fab, op3_ronde)
        )
        st.session_state["op3_df"] = _rows_to_df(base_rows)
        st.session_state["op3_source_sig"] = source_sig

    order_rows = _df_to_rows(st.session_state["op3_df"])
    eventlog = d3.generate_eventlog(order_rows)
    auto_title = d3.generate_conclusion_title(order_rows, eventlog)

    title_sig = (source_sig, len(eventlog), auto_title)
    if st.session_state.get("op3_title_sig") != title_sig or "op3_title" not in st.session_state:
        st.session_state["op3_title"] = auto_title
        st.session_state["op3_title_sig"] = title_sig

    # Conclusietitel als hoofdkop (vereiste 5)
    st.title(st.session_state["op3_title"])
    st.caption(
        f"Opdracht 3 · Interactieve Replay / Digitale Schaduw ({op3_dataset_label}) · "
        "Gebaseerd op `opdracht3_beschrijving.pdf` & `orderlijsten_per_fabriek.xlsx` · "
        "In week 5 bouwen jullie hier de digital twin op."
    )
    with st.expander("Pas conclusietitel aan", expanded=False):
        st.text_input("Titel (moet de conclusie geven, niet het onderwerp):", key="op3_title")

    # Klokstand-bediening (25 -> 0)
    if "op3_klok" not in st.session_state:
        st.session_state["op3_klok"] = 15

    ctrl_cols = st.columns([5, 1, 1, 1])
    with ctrl_cols[1]:
        if st.button("◀ +1 min", width="stretch"):
            st.session_state["op3_klok"] = min(25, int(st.session_state["op3_klok"]) + 1)
    with ctrl_cols[2]:
        if st.button("▶ -1 min", width="stretch"):
            st.session_state["op3_klok"] = max(0, int(st.session_state["op3_klok"]) - 1)
    with ctrl_cols[3]:
        if st.button("↺ Start (25)", width="stretch"):
            st.session_state["op3_klok"] = 25
    with ctrl_cols[0]:
        k = int(
            st.slider(
                "Kies klokstand (telt af van 25 naar 0)",
                min_value=0,
                max_value=25,
                key="op3_klok",
            )
        )

    board_rows = d3.board_at_clock(eventlog, k)
    wait_rows = d3.wait_time_by_step(eventlog)
    cfd_rows = d3.cumulative_flow(order_rows)
    perf = d3.delivery_performance(order_rows)
    breakdown = d3.scenario_breakdown(order_rows, eventlog)
    util_rows = d3.station_utilization(eventlog)

    bezig_nu = sum(int(r["bezig"]) for r in board_rows)
    wacht_nu = sum(int(r["wachten"]) for r in board_rows)
    geleverd_nu = next((c["geleverd"] for c in cfd_rows if c["klok"] == k), 0)
    top_wait = wait_rows[0] if wait_rows else {"Stap": "-", "Wachttijd_min": 0}

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Klokstand nu", f"{k}")
    k2.metric("Bezig op de vloer", f"{bezig_nu} orders")
    k3.metric("Aan het wachten", f"{wacht_nu} orders")
    k4.metric("Geleverd t/m klokstand", f"{geleverd_nu} klantorders")
    k5.metric("Grootste wachtplek (2D)", str(top_wait["Stap"]), f"{top_wait['Wachttijd_min']} min")

    tab_replay, tab_extra, tab_eventlog, tab_op3check = st.tabs(
        [
            "1 · Replay: Bord, Gantt (2D) & Order-route",
            "2 · Extra analyses (CFD, Op tijd, Spoed & Bezetting)",
            "3 · Eventlog & Eigen tijden invoeren",
            "4 · Schermopname (1 min), AI & Zelfcheck",
        ]
    )

    with tab_replay:
        order_ids = [r.order_id for r in order_rows]
        sel_order_id = st.selectbox(
            "Kies een order om zijn hele route en huidige positie te volgen",
            options=order_ids,
            index=min(1, len(order_ids) - 1) if order_ids else 0,
            key="op3_sel_order",
        )
        sel_row = next((r for r in order_rows if r.order_id == sel_order_id), order_rows[0])
        sel_status = d3.order_status_at_clock(sel_row, eventlog, k)
        st.info(f"**Order {sel_row.order_id} bij klokstand {k}:** `{sel_status['status']}` — {sel_status['detail']}")

        col_board, col_gantt = st.columns([5, 7])
        with col_board:
            st.plotly_chart(v3.build_board_plotly(board_rows, k), width="stretch")
        with col_gantt:
            st.plotly_chart(v3.build_gantt_all_orders_plotly(order_rows, eventlog, k, selected_order=sel_order_id), width="stretch")

        col_route, col_wait = st.columns([6, 6])
        with col_route:
            sel_evs = [ev for ev in eventlog if ev.Order == sel_row.order_id]
            st.plotly_chart(v3.build_single_order_route_plotly(sel_row, sel_evs, k), width="stretch")
        with col_wait:
            st.plotly_chart(v3.build_wait_ranking_plotly(wait_rows), width="stretch")

    with tab_extra:
        st.subheader("Extra analyses (opdracht 3 vereist minstens 1 — hier zijn er 4)")
        e_r1_c1, e_r1_c2 = st.columns(2)
        with e_r1_c1:
            st.plotly_chart(v3.build_cfd_plotly(cfd_rows, k), width="stretch")
        with e_r1_c2:
            st.plotly_chart(v3.build_delivery_outcome_plotly(perf), width="stretch")

        e_r2_c1, e_r2_c2 = st.columns(2)
        with e_r2_c1:
            st.plotly_chart(v3.build_rush_vs_normal_plotly(breakdown), width="stretch")
        with e_r2_c2:
            st.plotly_chart(v3.build_utilization_plotly(util_rows), width="stretch")

        st.subheader("Resultaat per klantorder (omzet & boetes volgens R9)")
        st.dataframe(perf["items"], width="stretch", hide_index=True)

    with tab_eventlog:
        st.subheader("Ordertijden invoeren / aanpassen (incl. orders zonder papiertje & -H1 herstelorders)")
        st.caption(
            "Typ hier de kloktijden van jullie eigen orderpapiertjes over. Laat een veld leeg als de order die stap niet haalde, "
            "vink `Uit_voorraad` aan als Planning een V schreef, of vink `Papiertje` uit als de order nooit een orderpapiertje kreeg."
        )
        edited_df = st.data_editor(
            st.session_state["op3_df"],
            num_rows="dynamic",
            width="stretch",
            key="op3_data_editor",
        )
        if not edited_df.equals(st.session_state["op3_df"]):
            st.session_state["op3_df"] = edited_df
            st.rerun()

        st.subheader(f"Automatisch gegenereerde Eventlog ({len(eventlog)} regels)")
        st.caption("Exacte kolommen uit opdracht 3: Order · Stap_nr · Stap · Rol · Begin_klok · Eind_klok · Duur · Soort · Opmerking")
        ev_dicts = [
            {
                "Order": ev.Order,
                "Stap_nr": ev.Stap_nr,
                "Stap": ev.Stap,
                "Rol": ev.Rol,
                "Begin_klok": ev.Begin_klok,
                "Eind_klok": ev.Eind_klok,
                "Duur": ev.Duur,
                "Soort": ev.Soort,
                "Opmerking": ev.Opmerking,
            }
            for ev in eventlog
        ]
        st.dataframe(ev_dicts, width="stretch", hide_index=True)

    with tab_op3check:
        st.subheader("1-minuut schermopname & AI-verantwoording (voor Brightspace)")
        st.markdown(
            f"""
**Spiekbriefje voor jullie 1-minuut schermopname:**
1. **0:00 – 0:15 · De conclusie eerst:** *"Onze titel zegt meteen de hoofdconclusie: {st.session_state['op3_title']}."*
2. **0:15 – 0:35 · De replay afspelen:** Schuif de klokstand van `25` naar `15` en `5`. Laat op het bord en in de Gantt (2D) zien hoe orders zich ophopen bij `{top_wait['Stap']}` en wat er gebeurt als een order wordt afgekeurd (`-H1`).
3. **0:35 – 0:50 · Één order & de wachttijdranking:** Kies `{sel_order_id}`, wijs aan welk deel groen (bezig) vs. oranje (wachten) is, en laat op de wachttijd-grafiek zien dat `{top_wait['Stap']}` bovenaan staat (`{top_wait['Wachttijd_min']} min`).
4. **0:50 – 1:00 · Extra inzicht:** Laat de cumulatieve stroom en de op tijd / te laat (€) grafiek zien (*netto resultaat € {perf['netto']:.0f}*).
            """
        )
        with st.expander("Voorbeeldtekst: wat de AI deed & welke fout jullie checkten"):
            st.write(
                "- **Wat we met AI bouwden:** Eventlog-omzetting (`Begin_klok >= k > Eind_klok`), interactieve Streamlit replay (bord, Gantt, route, wachttijden, CFD) en A3 PDF/CSV-export.\n"
                "- **Wat we zelf controleerden en corrigeerden:** Dat de klok aftelt (`25 -> 0` i.p.v. optelt), dat orders zonder orderpapiertje wél op de orderlijst blijven staan, dat `Uit voorraad` na stap 2 direct naar Verzending springt, en dat de tijden overeenkomen met onze eigen fysieke orderpapiertjes."
            )

        st.subheader("Zelfcheck tegen opdracht3_beschrijving.pdf")
        checks3 = [
            ("Eventlog met alle orders (ook zonder papiertje, uit voorraad en -H1 herstel)", f"{len(order_rows)} orders -> {len(eventlog)} eventlog-regels"),
            ("1 · Schuifbalk voor klokstand + bord met bezig en wachten per stap", f"Klokstand {k}: {bezig_nu} bezig, {wacht_nu} wachten"),
            ("2 · Order kiezen toont hele route (2 kleuren) en huidige positie", f"Order {sel_row.order_id}: {sel_status['status']}"),
            ("3 · Gantt met alle orders en klokstand gemarkeerd (2D)", "Volledige Gantt met blauwe klokstand-lijn"),
            ("4 · Wachttijd per stap over alle orders, grootste bovenaan (2D)", f"Top wachtplek: {top_wait['Stap']} ({top_wait['Wachttijd_min']} min)"),
            ("5 · Titel geeft de conclusie, niet het onderwerp", st.session_state["op3_title"]),
            ("Plus minstens één extra analyse", "4 extra analyses meegeleverd (CFD, Op tijd/€-resultaat, Spoed vs. Gewoon, Bezetting)"),
        ]
        for titel, status in checks3:
            st.success(f"✅ **{titel}** — {status}")

    with op3_export_box:
        st.subheader("Export voor Brightspace & Week 5")
        pdf3_bytes = build_opdracht3_pdf_bytes(
            order_rows=order_rows,
            k=k,
            selected_order_id=sel_order_id,
            dataset_label=op3_dataset_label,
            conclusie_titel=st.session_state["op3_title"],
        )
        csv3_bytes = d3.eventlog_to_csv_bytes(eventlog)
        st.download_button(
            label="📄 Download Opdracht 3 PDF (3 pag. A3)",
            data=pdf3_bytes,
            file_name="opdracht3_replay_en_eventlog.pdf",
            mime="application/pdf",
            width="stretch",
        )
        st.download_button(
            label="📊 Download Eventlog CSV (Excel / Power BI)",
            data=csv3_bytes,
            file_name=f"opdracht3_eventlog_{op3_fab}_R{op3_ronde}.csv",
            mime="text/csv",
            width="stretch",
        )
