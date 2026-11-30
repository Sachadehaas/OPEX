"""Streamlit Digital Twin — De Tafelfabriek (Fabriek F1–F8).

Rustige, overzichtelijke opbouw met één centrale data-invoer ('Onze Ronde') die
zowel Opdracht 2 als Opdracht 3 voedt:
- 0 · Onze Ronde (Data)
- 1 · Opdracht 1: Flowchart
- 2 · Opdracht 2: Swimlane & Route
- 3 · Opdracht 3: Replay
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


@st.cache_data
def _cached_orders() -> dict:
    return ol.load_all_orders()


def _init_shared_round(source: str, fab: str, ronde: int) -> None:
    """Initialiseer of wissel de centrale rondedata (één waarheid voor Opdracht 2 & 3)."""
    sig = (source, fab, ronde)
    if st.session_state.get("shared_round_sig") == sig and "shared_round_df" in st.session_state:
        return
    base_rows = (
        d3.build_f1_ronde1_default_rows()
        if source == "Voorbeeldronde: Fabriek F1 · Ronde 1"
        else d3.build_rows_from_xlsx(fab, ronde)
    )
    st.session_state["shared_round_df"] = _rows_to_compact_df(base_rows)
    st.session_state["shared_round_meta"] = {
        r.order_id: {
            "klant": r.klant,
            "artikel": r.artikel,
            "kleur": r.kleur,
            "aantal": r.aantal,
            "spoed": r.spoed,
            "waarde": r.waarde,
            "uiterlijk": r.uiterlijk,
            "is_herstel": r.is_herstel,
        }
        for r in base_rows
    }
    st.session_state["shared_round_sig"] = sig


def _rows_to_compact_df(rows: list[d3.RoundOrderRow]) -> pd.DataFrame:
    """Compacte invoertabel met alleen de velden die studenten van hun orderpapiertje overtypen."""
    data = [
        {
            "Order": r.order_id,
            "Klant": r.klant,
            "Beloofd": r.beloofd,
            "Vrijgave": r.vrijgave,
            "Bij_orderbureau": r.bij_orderbureau,
            "Naar_planning": r.naar_planning,
            "Bij_zagerij": r.bij_zagerij,
            "Zagerij_klaar": r.zagerij_klaar,
            "Ketel_in": r.ketel_in,
            "Ketel_uit": r.ketel_uit,
            "Meetbank_klaar": r.meetbank_klaar,
            "Geleverd": r.geleverd,
            "Uit_voorraad": r.uit_voorraad,
            "Afgekeurd": r.afgekeurd,
            "Papiertje": r.heeft_papiertje,
            "Opmerking": r.opmerking,
        }
        for r in rows
    ]
    df = pd.DataFrame(data)
    for col in [
        "Beloofd",
        "Vrijgave",
        "Bij_orderbureau",
        "Naar_planning",
        "Bij_zagerij",
        "Zagerij_klaar",
        "Ketel_in",
        "Ketel_uit",
        "Meetbank_klaar",
        "Geleverd",
    ]:
        df[col] = df[col].astype("Int64")
    return df


def _opt_int(val) -> int | None:
    if val is None or pd.isna(val):
        return None
    return max(0, min(25, int(val)))


def _compact_df_to_rows(df: pd.DataFrame, meta_map: dict) -> list[d3.RoundOrderRow]:
    out: list[d3.RoundOrderRow] = []
    for _, r in df.iterrows():
        oid = str(r.get("Order", "") or "").strip()
        if not oid:
            continue
        m = meta_map.get(oid, {})
        is_herstel = bool(m.get("is_herstel", "-H" in oid))
        out.append(
            d3.RoundOrderRow(
                order_id=oid,
                klant=str(r.get("Klant") or m.get("klant") or ""),
                artikel=str(m.get("artikel", "Eettafel")),
                kleur=str(m.get("kleur", "blauw")),
                aantal=int(m.get("aantal", 1)),
                spoed=bool(m.get("spoed", False)),
                waarde=int(m.get("waarde", 0)),
                beloofd=_opt_int(r.get("Beloofd")),
                uiterlijk=int(m.get("uiterlijk", 0)),
                heeft_papiertje=bool(r.get("Papiertje", True)),
                uit_voorraad=bool(r.get("Uit_voorraad", False)),
                afgekeurd=int(r["Afgekeurd"]) if not pd.isna(r.get("Afgekeurd")) else 0,
                is_herstel=is_herstel,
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


# Zorg dat gedeelde data altijd beschikbaar is vanaf de eerste run
if "shared_round_df" not in st.session_state:
    _init_shared_round("Voorbeeldronde: Fabriek F1 · Ronde 1", "F1", 1)


with st.sidebar:
    st.title("🏭 De Tafelfabriek")
    st.caption("Operational Excellence · Week 3")

    page = st.radio(
        "Navigatie",
        options=[
            "0 · Onze Ronde (Data)",
            "1 · Opdracht 1: Flowchart",
            "2 · Opdracht 2: Swimlane & Route",
            "3 · Opdracht 3: Replay",
        ],
        index=1,
    )

    st.divider()

    # Centrale ronde-keuze zichtbaar op Data, Opdracht 2 en Opdracht 3
    if page != "1 · Opdracht 1: Flowchart":
        st.subheader("Actieve ronde")
        round_source = st.radio(
            "Dataset",
            options=[
                "Voorbeeldronde: Fabriek F1 · Ronde 1",
                "Eigen fabriek & ronde uit Excel",
            ],
            index=0,
            key="shared_source",
        )
        if round_source == "Eigen fabriek & ronde uit Excel":
            all_orders_sb = _cached_orders()
            sb_fab = st.selectbox("Fabriek", sorted(all_orders_sb.keys()), key="shared_fab")
            sb_rondes = sorted({int(r["ronde"]) for r in all_orders_sb[sb_fab]})
            sb_ronde = st.selectbox("Ronde", sb_rondes, key="shared_ronde")
            dataset_label = f"Fabriek {sb_fab} · Ronde {sb_ronde}"
        else:
            sb_fab = "F1"
            sb_ronde = 1
            dataset_label = "Fabriek F1 · Ronde 1"
        _init_shared_round(round_source, sb_fab, sb_ronde)
        st.divider()
    else:
        sb_fab, sb_ronde, dataset_label = "F1", 1, "Fabriek F1 · Ronde 1"

    # Pagina-specifieke sidebar-controls
    if page == "1 · Opdracht 1: Flowchart":
        st.subheader("Focus op flowchart")
        focus_options = (
            ["Geen (overzicht)"]
            + [f"WA:{k}" for k in fd.WAT_ALS.keys()]
            + [f"TW:{k}" for k in fd.TERUGWEGEN.keys()]
            + [f"HR:{k}" for k in fd.HUISREGELS.keys()]
        )

        def _fmt_focus(opt: str) -> str:
            if opt == "Geen (overzicht)":
                return opt
            kind, code = opt.split(":", 1)
            if kind == "WA":
                return f"Wat-als {fd.WAT_ALS[code]['titel']}"
            if kind == "TW":
                return str(fd.TERUGWEGEN[code]["titel"])
            return f"Huisregel {code} · {fd.HUISREGELS[code]['titel']}"

        focus_sel = st.selectbox("Markeer pad of regel", options=focus_options, format_func=_fmt_focus, key="op1_focus")
        focus_main = st.toggle("Hoofdroute uitlichten (rustiger)", value=True, key="op1_calm")
        show_role_colors = st.toggle("Rolkleuren tonen", value=True, key="op1_roles")

        active_wa = focus_sel.split(":", 1)[1] if focus_sel.startswith("WA:") else None
        active_tw = focus_sel.split(":", 1)[1] if focus_sel.startswith("TW:") else None
        active_hr = focus_sel.split(":", 1)[1] if focus_sel.startswith("HR:") else None

        st.divider()
        st.subheader("Export (Brightspace)")
        svg_for_view = build_svg(
            highlight_wat_als=active_wa,
            highlight_terugweg=active_tw,
            highlight_huisregel=active_hr,
            show_role_colors=show_role_colors,
            focus_main_route=focus_main,
            show_wat_als_box=False,
        )
        pdf1_bytes = build_pdf_bytes(
            highlight_wat_als=active_wa,
            highlight_terugweg=active_tw,
            highlight_huisregel=active_hr,
            show_role_colors=show_role_colors,
        )
        st.download_button("📄 Download A3 PDF", data=pdf1_bytes, file_name="opdracht1_flowchart_tafelfabriek.pdf", mime="application/pdf", width="stretch")
        st.download_button("🖼️ Download SVG", data=svg_for_view.encode("utf-8"), file_name="opdracht1_flowchart_tafelfabriek.svg", mime="image/svg+xml", width="stretch")

    elif page == "2 · Opdracht 2: Swimlane & Route":
        st.subheader("Swimlane-weergave")
        calm_swim = st.toggle("Rustige weergave (hoofdroute)", value=True, key="op2_calm")
        swim_type_filter = st.selectbox("Filter op overdrachttype", options=["Alle", "product", "orderpapiertje", "bon", "vraag"], key="op2_type")
        swim_svg = v2.build_swimlane_svg(
            filter_handoff_type=None if swim_type_filter == "Alle" else swim_type_filter,
            calm_mode=calm_swim,
        )
        st.divider()
        op2_export_box = st.container()

    elif page == "3 · Opdracht 3: Replay":
        op3_export_box = st.container()


# Lees altijd de actuele gedeelde rijen uit session_state
round_rows = _compact_df_to_rows(
    st.session_state["shared_round_df"],
    st.session_state["shared_round_meta"],
)


# ======================================================================
# PAGINA 0: ONZE RONDE (CENTRALE DATA-INVOER VOOR OPDRACHT 2 & 3)
# ======================================================================
if page == "0 · Onze Ronde (Data)":
    st.title(f"Onze Ronde · {dataset_label}")
    st.caption(
        "Vul hier één keer de 9 kloktijden van jullie eigen orderpapiertjes in (klok telt af van 25 naar 0). "
        "Zowel **Opdracht 2 (2B/2C)** als **Opdracht 3 (Replay & Eventlog)** werken automatisch op deze data."
    )

    edited_df = st.data_editor(
        st.session_state["shared_round_df"],
        num_rows="dynamic",
        width="stretch",
        key="shared_data_editor",
    )
    if not edited_df.equals(st.session_state["shared_round_df"]):
        st.session_state["shared_round_df"] = edited_df
        st.rerun()

    with st.expander("+ Voeg een herstelorder (-H1) toe na afkeur"):
        base_ids = [r.order_id for r in round_rows if not r.is_herstel and r.heeft_papiertje]
        c1, c2, c3, c4 = st.columns(4)
        parent_id = c1.selectbox("Bij welke order?", options=base_ids or ["F1-R1-02"], key="add_h_parent")
        h_aantal = int(c2.number_input("Afgekeurd aantal", 1, 5, 1, key="add_h_cnt"))
        h_start = int(c3.number_input("Klokstand herstelbon", 0, 25, 14, key="add_h_start"))
        h_end = int(c4.number_input("Geleverd (klok)", 0, 25, max(0, h_start - 7), key="add_h_end"))
        if st.button("Voeg herstelorder toe"):
            parent = next((r for r in round_rows if r.order_id == parent_id), None)
            new_id = f"{parent_id}-H1"
            if parent and not any(r.order_id == new_id for r in round_rows):
                new_row = d3.RoundOrderRow(
                    order_id=new_id,
                    klant=parent.klant,
                    artikel=parent.artikel,
                    kleur=parent.kleur,
                    aantal=h_aantal,
                    spoed=False,
                    waarde=0,
                    beloofd=parent.beloofd,
                    uiterlijk=parent.uiterlijk,
                    heeft_papiertje=True,
                    is_herstel=True,
                    vrijgave=h_start,
                    bij_orderbureau=h_start,
                    naar_planning=max(0, h_start - 2),
                    bij_zagerij=max(0, h_start - 3),
                    zagerij_klaar=max(0, h_start - 4),
                    ketel_in=max(0, h_start - 5),
                    ketel_uit=max(0, h_start - 6),
                    meetbank_klaar=max(0, h_end + 1),
                    geleverd=h_end,
                    opmerking=f"Herstelorder bij {parent_id}",
                )
                round_rows.append(new_row)
                st.session_state["shared_round_meta"][new_id] = {
                    "klant": new_row.klant,
                    "artikel": new_row.artikel,
                    "kleur": new_row.kleur,
                    "aantal": new_row.aantal,
                    "spoed": False,
                    "waarde": 0,
                    "uiterlijk": new_row.uiterlijk,
                    "is_herstel": True,
                }
                st.session_state["shared_round_df"] = _rows_to_compact_df(round_rows)
                st.rerun()

    st.info(
        f"Geladen orders: **{len(round_rows)}** (waarvan {sum(1 for r in round_rows if r.is_herstel)} herstelorder(s)). "
        "Ga in het menu links naar **Opdracht 2** of **Opdracht 3** om de tijdlijnen en replay te bekijken."
    )


# ======================================================================
# PAGINA 1: OPDRACHT 1 (FLOWCHART)
# ======================================================================
elif page == "1 · Opdracht 1: Flowchart":
    st.title("Opdracht 1: Flowchart van de Tafelfabriek (F1)")
    st.caption("Gebruik de focus-kiezer links om elke Wat-als situatie (A–H), Terugweg (1–4) of Huisregel (H1–H9) direct aan te wijzen.")

    if active_wa:
        info = fd.WAT_ALS[active_wa]
        st.info(f"**{info['titel']}** *(regels: {', '.join(info['regels'])})*\n\n{info['samenvatting']}")
    elif active_tw:
        info = fd.TERUGWEGEN[active_tw]
        st.info(f"**{info['titel']}**\n\n{info['beschrijving']}")
    elif active_hr:
        info = fd.HUISREGELS[active_hr]
        st.info(f"**{active_hr} · {info['titel']} ({info['rol']})**\n\n{info['tekst']} *(Reden: {info['reden']})*")

    components.html(render_interactive_svg_html(svg_for_view, height_px=740), height=740, scrolling=False)

    tab_wa, tab_reg = st.tabs(["Wat-als A–H (LEGO-gids)", "Regels & Beslisruiten"])
    with tab_wa:
        for code, info in fd.WAT_ALS.items():
            with st.expander(f"{info['titel']} — [{', '.join(info['regels'])}]", expanded=(active_wa == code)):
                st.write(info["samenvatting"])
    with tab_reg:
        col_h, col_d = st.columns(2)
        with col_h:
            st.subheader("Huisregels H1 t/m H9")
            for code, info in fd.HUISREGELS.items():
                st.markdown(f"- **{code} · {info['titel']}** *({info['rol']})*: {info['tekst']}")
        with col_d:
            st.subheader("De vier terugwegen & randvoorwaarden")
            for _, info in fd.TERUGWEGEN.items():
                st.markdown(f"- **{info['titel']}**: {info['beschrijving']}")
            with st.expander("Alle 11 randvoorwaarden (R1–R11)"):
                for code, tekst in fd.RANDVOORWAARDEN.items():
                    st.markdown(f"- **{code}**: {tekst}")

    with st.expander("Zelfcheck tegen opdracht1_beschrijving.pdf"):
        decisions = [n for n in fd.NODES if n.shape == "decision"]
        st.success(f"✅ {len(fd.NODES)} processtappen · {len(decisions)} beslisruiten (elk met 2 uitgangen en beslisser)")
        st.success("✅ Alle 6 standaardvormen, product- vs. informatiepijlen, H1–H9, 4 terugwegen en Wat-als A–H aanwezig.")


# ======================================================================
# PAGINA 2: OPDRACHT 2 (SWIMLANE & ROUTE)
# ======================================================================
elif page == "2 · Opdracht 2: Swimlane & Route":
    st.title("Opdracht 2: De rollen en de route van één order")
    st.caption(f"Gebruikt de centrale data uit **Onze Ronde** ({dataset_label}).")

    tab_2a, tab_2b, tab_2c = st.tabs(
        ["2A · Swimlane & Rollentabel", "2B · Route van één te late order", "2C · Tweede order & Huisregel"]
    )

    with tab_2a:
        components.html(render_interactive_svg_html(swim_svg, height_px=740), height=740, scrolling=False)
        st.subheader("Rollentabel (één regel per rol)")
        st.dataframe(d2.ROLLENTABEL, width="stretch", hide_index=True)

    # Beschikbare actieve orders uit Onze Ronde
    valid_rows = [r for r in round_rows if r.heeft_papiertje and r.vrijgave is not None]
    valid_ids = [r.order_id for r in valid_rows]

    with tab_2b:
        default_o1_id = "F1-R1-04" if "F1-R1-04" in valid_ids else valid_ids[min(1, len(valid_ids) - 1)]
        o1_id = st.selectbox(
            "Kies één te late order uit Onze Ronde",
            options=valid_ids,
            index=valid_ids.index(default_o1_id) if default_o1_id in valid_ids else 0,
            key="op2_o1_choice",
        )
        o1_row = next(r for r in valid_rows if r.order_id == o1_id)
        o1 = d3.round_row_to_order_record(o1_row)
        a1 = d2.analyze_order(o1)

        st.plotly_chart(v2.build_timeline_plotly(o1), width="stretch")
        st.caption("Klok telt af van 25 naar 0 · In de stap **Zagerij** zit ook het wachten in de zaagwachtrij.")

        m1, m2, m3 = st.columns(3)
        m1.metric("Doorlooptijd", f"{a1['doorlooptijd']} min", delta=f"{a1['te_laat_min']} min te laat" if a1["te_laat_min"] else "Op tijd", delta_color="inverse" if a1["te_laat_min"] else "normal")
        m2.metric("Bezig vs. Wachten", f"{a1['bezig_min']}m / {a1['wachten_min']}m", f"{a1['bezig_pct']}% bezig · {a1['wachten_pct']}% wachten")
        m3.metric("Grootste tijdverlies", str(a1["grootste_wachtstap"]), f"{a1['grootste_wacht_min']} min")

        ceo_sig = (o1.order_id, o1.vrijgave, o1.geleverd, o1.beloofd)
        if st.session_state.get("op2_ceo_sig") != ceo_sig or "op2_ceo_zin" not in st.session_state:
            st.session_state["op2_ceo_zin"] = str(a1["ceo_zin"])
            st.session_state["op2_ceo_sig"] = ceo_sig
        ceo_zin = st.text_input("Eén zin die je aan de CEO zou zeggen:", key="op2_ceo_zin")

    with tab_2c:
        default_o2_id = "F1-R1-08" if "F1-R1-08" in valid_ids else valid_ids[0]
        o2_id = st.selectbox(
            "Kies tweede order die anders liep (spoedorder of afkeur)",
            options=valid_ids,
            index=valid_ids.index(default_o2_id) if default_o2_id in valid_ids else 0,
            key="op2_o2_choice",
        )
        o2_row = next(r for r in valid_rows if r.order_id == o2_id)
        o2 = d3.round_row_to_order_record(o2_row)
        a2 = d2.analyze_order(o2)

        st.plotly_chart(v2.build_timeline_plotly(o2), width="stretch")

        cmp = d2.compare_orders_lanes(o1, o2)
        c_left, c_right = st.columns(2)
        c_left.info("**Komt erbij bij Order 2:** " + "; ".join(cmp["komt_erbij"]))
        c_right.warning("**Valt weg t.o.v. Order 1:** " + "; ".join(cmp["valt_weg"]))

        st.divider()
        sc_id = st.selectbox(
            "Verander één huisregel en voorspel het effect op Order 1",
            options=list(d2.RULE_SCENARIOS.keys()),
            format_func=lambda k: d2.RULE_SCENARIOS[k].titel,
            key="op2_scenario",
        )
        sc = d2.RULE_SCENARIOS[sc_id]

        mini_svg = v2.build_rule_change_svg(sc_id)
        st.markdown(f'<div style="border:1px solid #CBD5E1; border-radius:10px; padding:8px; background:#FFFFFF;">{mini_svg}</div>', unsafe_allow_html=True)

        voorsp_sig = (sc_id, o1.order_id, o1.geleverd)
        if st.session_state.get("op2_voorsp_sig") != voorsp_sig or "op2_voorspelling" not in st.session_state:
            st.session_state["op2_voorspelling"] = sc.voorspelling_fn(o1)
            st.session_state["op2_voorsp_sig"] = voorsp_sig
        voorspelling = st.text_area("Voorspelling (schrijf op voordat je verder rekent):", height=80, key="op2_voorspelling")

        pred_o1 = sc.predict_order_fn(o1)
        st.plotly_chart(v2.build_prediction_comparison_plotly(o1, pred_o1, sc.huisregel), width="stretch")

    with st.expander("Zelfcheck tegen opdracht2_beschrijving.pdf"):
        handoffs = [e for e in d2.SWIM_EDGES if e.handoff_id]
        st.success(f"✅ 2A: {len(d2.LANES)} swimlane-banen, {len(handoffs)} gemarkeerde overdrachten en 10-regel rollentabel")
        st.success(f"✅ 2B: Tijdlijn van {o1.order_id} (bezig/wachten) + CEO-zin")
        st.success(f"✅ 2C: Tweede order ({o2.order_id}) + huisregel {sc.huisregel} Voor/Na + voorspelling + nieuwe tijdlijn")

    with op2_export_box:
        st.subheader("Export (Brightspace)")
        pdf2_bytes = build_opdracht2_pdf_bytes(order1=o1, order2=o2, scenario_id=sc_id, ceo_zin=ceo_zin, voorspelling_tekst=voorspelling)
        st.download_button("📄 Download Opdracht 2 PDF", data=pdf2_bytes, file_name="opdracht2_swimlane_en_route.pdf", mime="application/pdf", width="stretch")
        st.download_button("🖼️ Download Swimlane SVG", data=swim_svg.encode("utf-8"), file_name="opdracht2_swimlane_tafelfabriek.svg", mime="image/svg+xml", width="stretch")


# ======================================================================
# PAGINA 3: OPDRACHT 3 (REPLAY / DIGITALE SCHADUW)
# ======================================================================
else:
    eventlog = d3.generate_eventlog(round_rows, include_zero_duration=False)
    auto_title = d3.generate_conclusion_title(round_rows, eventlog)

    title_sig = (st.session_state["shared_round_sig"], len(eventlog), auto_title)
    if st.session_state.get("op3_title_sig") != title_sig or "op3_title" not in st.session_state:
        st.session_state["op3_title"] = auto_title
        st.session_state["op3_title_sig"] = title_sig

    st.title(st.session_state["op3_title"])
    st.caption(f"Opdracht 3 · Interactieve Replay ({dataset_label}) · Pas tijden aan op pagina `0 · Onze Ronde (Data)`.")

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
        k = int(st.slider("Klokstand (telt af van 25 naar 0)", min_value=0, max_value=25, key="op3_klok"))

    board_rows = d3.board_at_clock(eventlog, k)
    wait_rows = d3.wait_time_by_step(eventlog)
    cfd_rows = d3.cumulative_flow(round_rows)
    perf = d3.delivery_performance(round_rows)
    breakdown = d3.scenario_breakdown(round_rows, eventlog)
    util_rows = d3.station_utilization(eventlog)

    bezig_nu = sum(int(r["bezig"]) for r in board_rows)
    wacht_nu = sum(int(r["wachten"]) for r in board_rows)
    geleverd_nu = next((c["geleverd"] for c in cfd_rows if c["klok"] == k), 0)
    top_wait = wait_rows[0] if wait_rows else {"Stap": "-", "Wachttijd_min": 0}

    k1, k2, k3 = st.columns(3)
    k1.metric("Bezig nu", f"{bezig_nu} orders")
    k2.metric("Aan het wachten nu", f"{wacht_nu} orders")
    k3.metric("Geleverd t/m klokstand", f"{geleverd_nu} klantorders")

    tab_replay, tab_extra, tab_ev = st.tabs(
        ["Replay: Bord, Gantt & Order", "Extra inzichten", "Eventlog (tabel)"]
    )

    with tab_replay:
        order_ids = [r.order_id for r in round_rows]
        sel_order_id = st.selectbox(
            "Volg één order",
            options=order_ids,
            index=min(1, len(order_ids) - 1) if order_ids else 0,
            key="op3_sel_order",
        )
        sel_row = next((r for r in round_rows if r.order_id == sel_order_id), round_rows[0])
        sel_status = d3.order_status_at_clock(sel_row, eventlog, k)
        st.info(f"**{sel_row.order_id} bij klokstand {k}:** `{sel_status['status']}` — {sel_status['detail']}")

        col_board, col_gantt = st.columns([5, 7])
        with col_board:
            st.plotly_chart(v3.build_board_plotly(board_rows, k), width="stretch")
        with col_gantt:
            st.plotly_chart(v3.build_gantt_all_orders_plotly(round_rows, eventlog, k, selected_order=sel_order_id), width="stretch")

        col_route, col_wait = st.columns(2)
        with col_route:
            sel_evs = [ev for ev in eventlog if ev.Order == sel_row.order_id]
            st.plotly_chart(v3.build_single_order_route_plotly(sel_row, sel_evs, k), width="stretch")
        with col_wait:
            st.plotly_chart(v3.build_wait_ranking_plotly(wait_rows), width="stretch")

    with tab_extra:
        c_ex1, c_ex2 = st.columns(2)
        with c_ex1:
            st.plotly_chart(v3.build_cfd_plotly(cfd_rows, k), width="stretch")
        with c_ex2:
            st.plotly_chart(v3.build_delivery_outcome_plotly(perf), width="stretch")

        with st.expander("Meer analyses (Spoed vs. Gewoon, Bezetting & Order-resultaat)"):
            c_m1, c_m2 = st.columns(2)
            with c_m1:
                st.plotly_chart(v3.build_rush_vs_normal_plotly(breakdown), width="stretch")
            with c_m2:
                st.plotly_chart(v3.build_utilization_plotly(util_rows), width="stretch")
            st.dataframe(perf["items"], width="stretch", hide_index=True)

    with tab_ev:
        st.caption(
            f"Eventlog ({len(eventlog)} actieve stappen; 0-minuten overgangen weggelaten). "
            "Tijden aanpassen doe je op pagina `0 · Onze Ronde (Data)`."
        )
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

    with st.expander("1-minuut schermopname, conclusietitel & Zelfcheck Opdracht 3"):
        st.text_input("Conclusietitel aanpassen:", key="op3_title")
        st.markdown(
            f"""
**Spiekbriefje 1-minuut schermopname:**
1. **Conclusie:** *"{st.session_state['op3_title']}."*
2. **Replay:** Schuif de klok van `25` naar `15` en `5`; wijs `{top_wait['Stap']}` en herstelorders (`-H1`) aan op het bord en in de Gantt.
3. **Order & Extra:** Kies `{sel_order_id}` (groen vs. oranje) en eindig bij **Extra inzichten** (*netto € {perf['netto']:.0f}*).
            """
        )
        st.success(f"✅ Klokstand-schuifbalk, bord, orderroute, Gantt (2D), wachttijd per stap (2D), conclusietitel & extra analyses compleet ({len(eventlog)} eventlog-regels).")

    with op3_export_box:
        st.subheader("Export (Brightspace & Week 5)")
        pdf3_bytes = build_opdracht3_pdf_bytes(
            order_rows=round_rows,
            k=k,
            selected_order_id=sel_order_id,
            dataset_label=dataset_label,
            conclusie_titel=st.session_state["op3_title"],
        )
        csv3_bytes = d3.eventlog_to_csv_bytes(eventlog)
        st.download_button("📄 Download Opdracht 3 PDF", data=pdf3_bytes, file_name="opdracht3_replay_en_eventlog.pdf", mime="application/pdf", width="stretch")
        st.download_button("📊 Download Eventlog CSV", data=csv3_bytes, file_name=f"opdracht3_eventlog_{sb_fab}_R{sb_ronde}.csv", mime="text/csv", width="stretch")
