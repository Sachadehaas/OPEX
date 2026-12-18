#cd "C:\Users\jimre\OneDrive\Documenten\GitHub\OPEX\tafelfabriek_twin" Jim als ik (Sacha) dit doe werkt t niet. gwn streamlit run tafelfabriek_twin/app.py                                                                 
#>> python -m streamlit run app.py



"""Streamlit Tekentafel & Digital Twin — De Tafelfabriek (Fabriek F1–F8).

Werkplaats- & tekentafel-opmaak zonder zijbalk, zonder emoji-ruis en met
horizontale top-navigatie, directe pill-filters en één gedeelde ronde-invoer.
"""

from __future__ import annotations

from dataclasses import asdict
import json

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from opdracht1 import data as fd
from opdracht1.pdf import build_pdf_bytes
from opdracht1.svg import build_svg, render_interactive_svg_html
from opdracht2 import data as d2, views as v2
from opdracht2.pdf import build_opdracht2_pdf_bytes
from opdracht3 import data as d3, views as v3
from opdracht3.pdf import build_opdracht3_pdf_bytes
from shared import orderlijst_loader as ol, ui_theme as ui
from week4 import analytics as w4a, loader as w4l, pdf as w4p, views as w4v
from week5.page import render_week5_view
from week6.page import render_week6_view

st.set_page_config(
    page_title="De Tafelfabriek · Tekentafel",
    layout="wide",
    initial_sidebar_state="collapsed",
)
ui.inject_studio_css()


@st.cache_data
def _cached_orders() -> dict:
    return ol.load_all_orders()


@st.cache_data
def _cached_pdf_op1(
    highlight_wat_als: str | None,
    highlight_terugweg: str | None,
    highlight_huisregel: str | None,
    show_role_colors: bool,
) -> bytes:
    return build_pdf_bytes(
        highlight_wat_als=highlight_wat_als,
        highlight_terugweg=highlight_terugweg,
        highlight_huisregel=highlight_huisregel,
        show_role_colors=show_role_colors,
    )


@st.cache_data
def _cached_pdf_op2(
    o1_json: str,
    o2_json: str,
    scenario_id: str,
    ceo_zin: str,
    voorspelling_tekst: str,
) -> bytes:
    o1 = d2.OrderRecord(**json.loads(o1_json))
    o2 = d2.OrderRecord(**json.loads(o2_json))
    return build_opdracht2_pdf_bytes(
        order1=o1,
        order2=o2,
        scenario_id=scenario_id,
        ceo_zin=ceo_zin,
        voorspelling_tekst=voorspelling_tekst,
    )


@st.cache_data
def _cached_pdf_op3(
    rows_json: str,
    k: int,
    selected_order_id: str,
    dataset_label: str,
    conclusie_titel: str,
) -> bytes:
    rows = [d3.RoundOrderRow(**item) for item in json.loads(rows_json)]
    return build_opdracht3_pdf_bytes(
        order_rows=rows,
        k=k,
        selected_order_id=selected_order_id,
        dataset_label=dataset_label,
        conclusie_titel=conclusie_titel,
    )


@st.cache_data
def _cached_w4_dataset() -> w4l.CleanDataset:
    return w4l.load_and_clean_dataset()


@st.cache_data
def _cached_w4_pdf(periodes_key: tuple[str, ...], prod_key: tuple[str, ...], n_kal: int) -> bytes:
    ds = _cached_w4_dataset()
    return w4p.build_week4_pdf_bytes(
        ds,
        periodes=list(periodes_key) if periodes_key else None,
        productgroepen=list(prod_key) if prod_key else None,
    )


def _rows_to_compact_df(rows: list[d3.RoundOrderRow]) -> pd.DataFrame:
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
                is_herstel=bool(m.get("is_herstel", "-H" in oid)),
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


def _init_shared_round(source: str, fab: str, ronde: int) -> None:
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


# Basis-initialisatie
if "shared_source" not in st.session_state:
    st.session_state["shared_source"] = "Voorbeeldronde: Fabriek F1 · Ronde 1"
if "shared_fab" not in st.session_state:
    st.session_state["shared_fab"] = "F1"
if "shared_ronde" not in st.session_state:
    st.session_state["shared_ronde"] = 1
_init_shared_round(st.session_state["shared_source"], st.session_state["shared_fab"], int(st.session_state["shared_ronde"]))

if "nav_last" not in st.session_state:
    st.session_state["nav_last"] = "01 Flowchart"
if "sub2_last" not in st.session_state:
    st.session_state["sub2_last"] = "2A · Swimlane & Rollen"
if "sub3_last" not in st.session_state:
    st.session_state["sub3_last"] = "Order & Wachttijden"
if "op1_wa_pill" not in st.session_state:
    st.session_state["op1_wa_pill"] = None
if "op1_tw_sel" not in st.session_state:
    st.session_state["op1_tw_sel"] = "Geen"
if "op1_hr_sel" not in st.session_state:
    st.session_state["op1_hr_sel"] = "Geen"
if "op3_klok" not in st.session_state:
    st.session_state["op3_klok"] = 15


def _on_wa_pill() -> None:
    if st.session_state.get("op1_wa_pill") is not None:
        st.session_state["op1_tw_sel"] = "Geen"
        st.session_state["op1_hr_sel"] = "Geen"


def _on_tw_sel() -> None:
    if st.session_state.get("op1_tw_sel") != "Geen":
        st.session_state["op1_wa_pill"] = None
        st.session_state["op1_hr_sel"] = "Geen"


def _on_hr_sel() -> None:
    if st.session_state.get("op1_hr_sel") != "Geen":
        st.session_state["op1_wa_pill"] = None
        st.session_state["op1_tw_sel"] = "Geen"


round_rows = _compact_df_to_rows(st.session_state["shared_round_df"], st.session_state["shared_round_meta"])
dataset_label = (
    "Fabriek F1 · Ronde 1"
    if st.session_state["shared_source"] == "Voorbeeldronde: Fabriek F1 · Ronde 1"
    else f"Fabriek {st.session_state['shared_fab']} · Ronde {st.session_state['shared_ronde']}"
)

def _step_clock(delta: int) -> None:
    cur = int(st.session_state.get("op3_klok", 15))
    st.session_state["op3_klok"] = max(0, min(25, cur + delta))


def _set_clock(val: int) -> None:
    st.session_state["op3_klok"] = max(0, min(25, val))


def _sync_seg(widget_key: str, last_key: str) -> None:
    val = st.session_state.get(widget_key)
    if val is None:
        st.session_state[widget_key] = st.session_state[last_key]
    else:
        st.session_state[last_key] = val


# ======================================================================
# TOP MASTHEAD & HORIZONTALE NAVIGATIE
# ======================================================================
m_left, m_mid = st.columns([2.5, 7.5], vertical_alignment="center")
if st.session_state.get("nav_last") == "05 Digital Twin (W5)":
    st.session_state["nav_last"] = "05 W5 IST"
elif st.session_state.get("nav_last") == "06 CEO Advies (W6)":
    st.session_state["nav_last"] = "06 W6 SOLL"
if st.session_state.get("top_nav") == "05 Digital Twin (W5)":
    st.session_state["top_nav"] = "05 W5 IST"
elif st.session_state.get("top_nav") == "06 CEO Advies (W6)":
    st.session_state["top_nav"] = "06 W6 SOLL"

with m_left:
    if st.session_state["nav_last"] == "06 W6 SOLL":
        eyebrow_txt = "Operational Excellence · Week 6"
        pill_txt = "Groep 19 · Opzet 3 · SOLL Twin"
    elif st.session_state["nav_last"] == "05 W5 IST":
        eyebrow_txt = "Operational Excellence · Week 5"
        pill_txt = "Groep 19 · Opzet 3 · IST Twin"
    elif st.session_state["nav_last"] == "04 Directiedashboard (W4)":
        eyebrow_txt = "Operational Excellence · Week 4"
        pill_txt = "Groep 19 · Dataset"
    else:
        eyebrow_txt = "Operational Excellence · Week 3"
        pill_txt = dataset_label
    st.markdown(
        f'<div class="tf-eyebrow">{eyebrow_txt}</div>'
        f'<div class="tf-title">De Tafelfabriek '
        f'<span class="tf-round-pill">{pill_txt}</span></div>',
        unsafe_allow_html=True,
    )
with m_mid:
    if st.session_state.get("top_nav") is None:
        st.session_state["top_nav"] = st.session_state["nav_last"]
    st.segmented_control(
        "Navigatie",
        options=[
            "01 Flowchart",
            "02 Swimlane & Route",
            "03 Replay",
            "04 Directiedashboard (W4)",
            "05 W5 IST",
            "06 W6 SOLL",
            "Ronde-data",
        ],
        label_visibility="collapsed",
        key="top_nav",
        on_change=_sync_seg,
        args=("top_nav", "nav_last"),
    )
    active_page = st.session_state["nav_last"]

st.markdown('<hr style="margin: 0.45rem 0 1.0rem 0;"/>', unsafe_allow_html=True)


# ======================================================================
# VIEW 1 · OPDRACHT 1: FLOWCHART
# ======================================================================
@st.fragment
def _frag_export_op1(
    active_wa: str | None,
    active_tw: str | None,
    active_hr: str | None,
    show_roles: bool,
    svg_view: str,
) -> None:
    pdf1_bytes = _cached_pdf_op1(active_wa, active_tw, active_hr, show_roles)
    st.download_button(
        "A3 PDF (Brightspace)",
        data=pdf1_bytes,
        file_name="opdracht1_flowchart_tafelfabriek.pdf",
        mime="application/pdf",
        on_click="ignore",
        width="stretch",
    )
    st.download_button(
        "SVG-bestand",
        data=svg_view.encode("utf-8"),
        file_name="opdracht1_flowchart_tafelfabriek.svg",
        mime="image/svg+xml",
        on_click="ignore",
        width="stretch",
    )


@st.fragment
def _view_flowchart() -> None:
    f_left, f_filt, f_exp = st.columns([6.8, 1.8, 1.4], vertical_alignment="center")
    with f_left:
        wa_pick = st.pills(
            "Wat-als situatie markeren (A t/m H)",
            options=list(fd.WAT_ALS.keys()),
            selection_mode="single",
            format_func=lambda k: f"{k} · {fd.WAT_ALS[k]['titel'].split(' · ', 1)[-1][:26]}",
            key="op1_wa_pill",
            on_change=_on_wa_pill,
        )
    with f_filt:
        with st.popover("Filters & lagen", width="stretch"):
            tw_pick = st.selectbox(
                "Terugweg (1 t/m 4)",
                options=["Geen"] + list(fd.TERUGWEGEN.keys()),
                key="op1_tw_sel",
                on_change=_on_tw_sel,
                format_func=lambda k: "Geen" if k == "Geen" else str(fd.TERUGWEGEN[k]["titel"]),
            )
            hr_pick = st.selectbox(
                "Huisregel (H1 t/m H9)",
                options=["Geen"] + list(fd.HUISREGELS.keys()),
                key="op1_hr_sel",
                on_change=_on_hr_sel,
                format_func=lambda k: "Geen" if k == "Geen" else f"{k} · {fd.HUISREGELS[k]['titel']}",
            )
            focus_main = st.toggle("Hoofdroute benadrukken", value=True, key="op1_calm")
            show_roles = st.toggle("Rolkleuren tonen", value=True, key="op1_roles")

    active_wa = wa_pick
    active_tw = None if tw_pick == "Geen" else tw_pick
    active_hr = None if hr_pick == "Geen" else hr_pick

    if active_wa:
        info = fd.WAT_ALS[active_wa]
        ui.render_pull_quote(
            f"Wat-als {active_wa} · {', '.join(info['regels'])}",
            str(info["titel"]).split(" · ", 1)[-1],
            str(info["samenvatting"]),
            border_color=ui.CRIMSON if active_wa == "D" else ui.BERRY,
        )
    elif active_tw:
        info = fd.TERUGWEGEN[active_tw]
        ui.render_pull_quote("Terugweg", str(info["titel"]), str(info["beschrijving"]), border_color=ui.SAPPHIRE)
    elif active_hr:
        info = fd.HUISREGELS[active_hr]
        ui.render_pull_quote(
            f"Huisregel {active_hr} · {info['rol']}",
            info["titel"],
            f"{info['tekst']} (Reden: {info['reden']})",
            border_color=ui.VIOLET,
        )
    else:
        ui.render_pull_quote(
            "Overzicht · Alle processtappen",
            "Standaardproces (hoofdroute + alle zijtakken)",
            "Kies hierboven A t/m H of open 'Filters & lagen' om een uitzondering, terugweg of huisregel scherp te markeren.",
            border_color=ui.ACCENT,
        )

    svg_view = build_svg(
        highlight_wat_als=active_wa,
        highlight_terugweg=active_tw,
        highlight_huisregel=active_hr,
        show_role_colors=show_roles,
        focus_main_route=focus_main,
        show_wat_als_box=False,
    )
    with f_exp:
        with st.popover("Exporteren", width="stretch"):
            _frag_export_op1(active_wa, active_tw, active_hr, show_roles, svg_view)

    components.html(render_interactive_svg_html(svg_view, height_px=710), height=710, scrolling=False)

    with st.expander("Naslag: Huisregels (H1–H9), Terugwegen, Randvoorwaarden & Zelfcheck"):
        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("**Huisregels H1 t/m H9**")
            for code, info in fd.HUISREGELS.items():
                st.markdown(f"- **{code} · {info['titel']}** *({info['rol']})*: {info['tekst']}")
        with col_b:
            st.markdown("**Vier terugwegen**")
            for _, info in fd.TERUGWEGEN.items():
                st.markdown(f"- **{info['titel']}**: {info['beschrijving']}")
            st.markdown("**Randvoorwaarden R1 t/m R11**")
            for code, tekst in fd.RANDVOORWAARDEN.items():
                st.markdown(f"- **{code}**: {tekst}")
        decisions = [n for n in fd.NODES if n.shape == "decision"]
        st.caption(f"Modeldekking: {len(fd.NODES)} stappen · {len(decisions)} beslisruiten (elk 2 uitgangen + beslisser) · H1–H9 · A–H · 4 terugwegen.")


# ======================================================================
# VIEW 2 · OPDRACHT 2: SWIMLANE & ROUTE
# ======================================================================
@st.fragment
def _frag_export_op2(
    o1: d2.OrderRecord,
    valid_rows: list[d3.RoundOrderRow],
    default_o2: str,
    swim_svg: str,
) -> None:
    o2_id_now = st.session_state.get("op2_o2_choice", default_o2)
    o2_row_now = next((r for r in valid_rows if r.order_id == o2_id_now), valid_rows[0])
    o2_now = d3.round_row_to_order_record(o2_row_now)
    sc_id_now = st.session_state.get("op2_scenario", "H2_geen_stapel")
    pdf2_bytes = _cached_pdf_op2(
        json.dumps(asdict(o1), sort_keys=True),
        json.dumps(asdict(o2_now), sort_keys=True),
        sc_id_now,
        st.session_state["op2_ceo_zin"],
        st.session_state["op2_voorspelling"],
    )
    st.download_button(
        "Opdracht 2 PDF (4 pag. A3)",
        data=pdf2_bytes,
        file_name="opdracht2_swimlane_en_route.pdf",
        mime="application/pdf",
        on_click="ignore",
        width="stretch",
    )
    st.download_button(
        "Swimlane SVG",
        data=swim_svg.encode("utf-8"),
        file_name="opdracht2_swimlane_tafelfabriek.svg",
        mime="image/svg+xml",
        on_click="ignore",
        width="stretch",
    )


@st.fragment
def _frag_op2_2c_part1(
    valid_ids: list[str],
    valid_rows: list[d3.RoundOrderRow],
    o1: d2.OrderRecord,
    default_o2: str,
) -> None:
    ui.render_section_head("Onderdeel 2C · Deel 1", "Een tweede order die anders liep (spoedorder of afkeur)")
    if st.session_state.get("op2_o2_choice") not in valid_ids:
        st.session_state["op2_o2_choice"] = default_o2
    c2_left, c2_right = st.columns([7, 4], gap="large")
    with c2_left:
        o2_id = st.selectbox(
            "Kies tweede order uit Ronde-data",
            options=valid_ids,
            key="op2_o2_choice",
        )
        o2_row = next(r for r in valid_rows if r.order_id == o2_id)
        o2 = d3.round_row_to_order_record(o2_row)
        ui.render_plotly(v2.build_timeline_plotly(o2, height=340))
    with c2_right:
        a2 = d2.analyze_order(o2)
        cmp = d2.compare_orders_lanes(o1, o2)
        ui.render_stat_strip(
            [
                ("Doorlooptijd", f"{a2['doorlooptijd']} min", f"{a2['bezig_pct']}% bezig"),
                ("Overdrachten", f"{cmp['order2_overdrachten']}", f"vs {cmp['order1_overdrachten']} bij {o1.order_id}"),
            ]
        )
        ui.render_pull_quote("Wat komt erbij?", "; ".join(cmp["komt_erbij"]), border_color=ui.SAPPHIRE)
        ui.render_pull_quote("Wat valt weg t.o.v. Order 1?", "; ".join(cmp["valt_weg"]), border_color=ui.BERRY)


@st.fragment
def _frag_op2_2c_part2(o1: d2.OrderRecord) -> None:
    ui.render_section_head("Onderdeel 2C · Deel 2", "Verander één huisregel en voorspel het effect op Order 1")
    sc_keys = list(d2.RULE_SCENARIOS.keys())
    if st.session_state.get("op2_scenario") not in sc_keys:
        st.session_state["op2_scenario"] = sc_keys[0]
    sc_id = st.selectbox(
        "Kies huisregel om te veranderen",
        options=sc_keys,
        format_func=lambda k: d2.RULE_SCENARIOS[k].titel,
        key="op2_scenario",
    )
    sc = d2.RULE_SCENARIOS[sc_id]
    voorsp_sig = (sc_id, o1.order_id, o1.geleverd)
    if st.session_state.get("op2_voorsp_sig") != voorsp_sig or "op2_voorspelling" not in st.session_state:
        st.session_state["op2_voorspelling"] = sc.voorspelling_fn(o1)
        st.session_state["op2_voorsp_sig"] = voorsp_sig

    mini_svg = v2.build_rule_change_svg(sc_id)
    st.markdown(f'<div style="border:1px solid {ui.BORDER}; border-radius:6px; padding:10px; background:{ui.SURFACE}; margin-bottom:0.8rem;">{mini_svg}</div>', unsafe_allow_html=True)

    p_left, p_right = st.columns([4, 7], gap="large")
    with p_left:
        ui.render_pull_quote(f"Voorspelling ({sc.huisregel}) vóór het rekenen", st.session_state["op2_voorspelling"], sc.overdrachten_delta, border_color=ui.BLUEPRINT)
        st.text_area("Bewerk voorspelling:", height=95, key="op2_voorspelling")
    with p_right:
        pred_o1 = sc.predict_order_fn(o1)
        ui.render_plotly(v2.build_prediction_comparison_plotly(o1, pred_o1, sc.huisregel))


@st.fragment
def _view_opdracht2(round_rows: list[d3.RoundOrderRow], dataset_label: str) -> None:
    n2_left, n2_exp = st.columns([8.5, 1.5], vertical_alignment="center")
    with n2_left:
        if st.session_state.get("op2_sub_nav") is None:
            st.session_state["op2_sub_nav"] = st.session_state["sub2_last"]
        st.segmented_control(
            "Onderdeel Opdracht 2",
            options=["2A · Swimlane & Rollen", "2B · Te late order", "2C · Tweede order & Huisregel"],
            label_visibility="collapsed",
            key="op2_sub_nav",
            on_change=_sync_seg,
            args=("op2_sub_nav", "sub2_last"),
        )
        active_sub2 = st.session_state["sub2_last"]

    valid_rows = [r for r in round_rows if r.heeft_papiertje and r.vrijgave is not None]
    valid_ids = [r.order_id for r in valid_rows]
    default_o1 = "F1-R1-04" if "F1-R1-04" in valid_ids else valid_ids[min(1, len(valid_ids) - 1)]
    default_o2 = "F1-R1-08" if "F1-R1-08" in valid_ids else valid_ids[0]

    o1_id = st.session_state.get("op2_o1_choice", default_o1)
    if o1_id not in valid_ids:
        o1_id = default_o1
    sc_id = st.session_state.get("op2_scenario", "H2_geen_stapel")

    o1_row = next(r for r in valid_rows if r.order_id == o1_id)
    o1 = d3.round_row_to_order_record(o1_row)
    a1 = d2.analyze_order(o1)
    sc = d2.RULE_SCENARIOS[sc_id]

    ceo_sig = (o1.order_id, o1.vrijgave, o1.geleverd, o1.beloofd)
    if st.session_state.get("op2_ceo_sig") != ceo_sig or "op2_ceo_zin" not in st.session_state:
        st.session_state["op2_ceo_zin"] = str(a1["ceo_zin"])
        st.session_state["op2_ceo_sig"] = ceo_sig

    voorsp_sig = (sc_id, o1.order_id, o1.geleverd)
    if st.session_state.get("op2_voorsp_sig") != voorsp_sig or "op2_voorspelling" not in st.session_state:
        st.session_state["op2_voorspelling"] = sc.voorspelling_fn(o1)
        st.session_state["op2_voorsp_sig"] = voorsp_sig

    calm_swim = st.session_state.get("op2_calm", True)
    type_pill = st.session_state.get("op2_type_pill")
    swim_svg = v2.build_swimlane_svg(filter_handoff_type=type_pill, calm_mode=calm_swim)

    if active_sub2 == "2A · Swimlane & Rollen":
        s_left, s_right = st.columns([7.5, 2.5], vertical_alignment="center")
        with s_left:
            type_pill = st.pills(
                "Filter overdrachten",
                options=["product", "orderpapiertje", "bon", "vraag"],
                selection_mode="single",
                key="op2_type_pill",
            )
        with s_right:
            calm_swim = st.toggle("Rustige hoofdroute", value=True, key="op2_calm")

        swim_svg = v2.build_swimlane_svg(filter_handoff_type=type_pill, calm_mode=calm_swim)
        components.html(render_interactive_svg_html(swim_svg, height_px=700), height=700, scrolling=False)

        ui.render_section_head("Onderdeel 2A", "Rollentabel (10 rollen · 6 vaste kolommen)")
        st.dataframe(d2.ROLLENTABEL, width="stretch", hide_index=True)

    elif active_sub2 == "2B · Te late order":
        ui.render_section_head("Onderdeel 2B", f"Route van één te late order ({dataset_label})", "De klok telt af van 25 naar 0 · In de stap Zagerij zit ook het wachten in de zaagwachtrij.")
        c_main, c_side = st.columns([7, 4], gap="large")
        with c_main:
            if st.session_state.get("op2_o1_choice") not in valid_ids:
                st.session_state["op2_o1_choice"] = default_o1
            st.selectbox(
                "Kies te late order uit Ronde-data",
                options=valid_ids,
                key="op2_o1_choice",
            )
            ui.render_plotly(v2.build_timeline_plotly(o1, height=380))

        with c_side:
            ui.render_stat_strip(
                [
                    ("Doorlooptijd", f"{a1['doorlooptijd']} min", f"{a1['te_laat_min']} min te laat" if a1["te_laat_min"] else "Op tijd"),
                    ("Bezig / Wachten", f"{a1['bezig_min']}m / {a1['wachten_min']}m", f"{a1['bezig_pct']}% · {a1['wachten_pct']}%"),
                    ("Grootste verlies", str(a1["grootste_wachtstap"]), f"{a1['grootste_wacht_min']} min"),
                ]
            )
            ui.render_pull_quote("Eén zin aan de CEO", st.session_state["op2_ceo_zin"])
            st.text_input("Bewerk CEO-zin:", key="op2_ceo_zin")

    else:
        _frag_op2_2c_part1(valid_ids, valid_rows, o1, default_o2)
        st.divider()
        _frag_op2_2c_part2(o1)

    with n2_exp:
        with st.popover("Exporteren", width="stretch"):
            _frag_export_op2(o1, valid_rows, default_o2, swim_svg)


# ======================================================================
# VIEW 3 · OPDRACHT 3: REPLAY (DIGITALE SCHADUW)
# ======================================================================
@st.fragment
def _frag_export_op3(
    round_rows: list[d3.RoundOrderRow],
    eventlog: list[d3.EventLogRow],
    k: int,
    default_order_id: str,
    dataset_label: str,
) -> None:
    sel_now = st.session_state.get("op3_sel_order", default_order_id)
    rows_json = json.dumps([asdict(r) for r in round_rows], sort_keys=True)
    pdf3_bytes = _cached_pdf_op3(
        rows_json,
        int(st.session_state.get("op3_klok", k)),
        sel_now,
        dataset_label,
        st.session_state["op3_title"],
    )
    st.download_button(
        "Opdracht 3 PDF (3 pag. A3)",
        data=pdf3_bytes,
        file_name="opdracht3_replay_en_eventlog.pdf",
        mime="application/pdf",
        on_click="ignore",
        width="stretch",
    )
    csv3_bytes = d3.eventlog_to_csv_bytes(eventlog)
    st.download_button(
        "Eventlog CSV (Excel / Power BI)",
        data=csv3_bytes,
        file_name=f"opdracht3_eventlog_{st.session_state['shared_fab']}_R{st.session_state['shared_ronde']}.csv",
        mime="text/csv",
        on_click="ignore",
        width="stretch",
    )


@st.fragment
def _frag_op3_verdieping(
    round_rows: list[d3.RoundOrderRow],
    eventlog: list[d3.EventLogRow],
    k: int,
    wait_rows: list[dict],
    cfd_rows: list[dict],
    perf: dict,
    breakdown: list[dict],
    util_rows: list[dict],
    default_order_id: str,
) -> None:
    order_ids = [r.order_id for r in round_rows]
    if st.session_state.get("op3_sub_nav") is None:
        st.session_state["op3_sub_nav"] = st.session_state["sub3_last"]
    st.segmented_control(
        "Verdieping",
        options=["Order & Wachttijden", "Extra inzichten", "Eventlog"],
        label_visibility="collapsed",
        key="op3_sub_nav",
        on_change=_sync_seg,
        args=("op3_sub_nav", "sub3_last"),
    )
    active_sub3 = st.session_state["sub3_last"]

    if active_sub3 == "Order & Wachttijden":
        sel_order_id = default_order_id if default_order_id in order_ids else (order_ids[0] if order_ids else "")
        sel_row = next((r for r in round_rows if r.order_id == sel_order_id), round_rows[0])
        sel_status = d3.order_status_at_clock(sel_row, eventlog, k)
        gantt_choice = st.session_state.get("op3_gantt_order", "Alle orders")
        eyebrow_txt = (
            f"Status {sel_row.order_id} bij klok {k} (kies een order boven de Gantt om uit te lichten)"
            if gantt_choice == "Alle orders"
            else f"Status {sel_row.order_id} bij klok {k} · uitgelicht in Gantt"
        )
        ui.render_pull_quote(eyebrow_txt, sel_status["status"], sel_status["detail"], border_color=ui.BLUEPRINT)

        r_left, r_right = st.columns(2, gap="medium")
        with r_left:
            sel_evs = [ev for ev in eventlog if ev.Order == sel_row.order_id]
            ui.render_plotly(v3.build_single_order_route_plotly(sel_row, sel_evs, k))
        with r_right:
            ui.render_plotly(v3.build_wait_ranking_plotly(wait_rows))

    elif active_sub3 == "Extra inzichten":
        ex1, ex2 = st.columns(2, gap="medium")
        with ex1:
            ui.render_plotly(v3.build_cfd_plotly(cfd_rows, k))
        with ex2:
            ui.render_plotly(v3.build_delivery_outcome_plotly(perf))

        with st.expander("Verdieping: Spoed vs. Gewoon, Bezetting & Order-resultaat (€)"):
            m1, m2 = st.columns(2, gap="medium")
            with m1:
                ui.render_plotly(v3.build_rush_vs_normal_plotly(breakdown))
            with m2:
                ui.render_plotly(v3.build_utilization_plotly(util_rows))
            st.dataframe(perf["items"], width="stretch", hide_index=True)

    else:
        st.caption(f"Eventlog ({len(eventlog)} actieve stappen · 0-min overgangen weggelaten). Tijden aanpassen doe je onder `Ronde-data`.")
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


@st.fragment
def _frag_op3_conclusie(top_wait: dict, default_order_id: str, perf: dict) -> None:
    sel_order_id = st.session_state.get("op3_sel_order", default_order_id)
    with st.expander("Conclusietitel aanpassen & spiekbriefje 1-minuut schermopname"):
        st.text_input("Conclusietitel (geeft de conclusie, niet het onderwerp):", key="op3_title")
        st.markdown(
            f"1. **Conclusie:** *\"{st.session_state['op3_title']}.\"*\n"
            f"2. **Replay:** Schuif de klok van `25` naar `15` en `5`; wijs `{top_wait['Stap']}` en herstelorders (`-H1`) aan.\n"
            f"3. **Order & Extra:** Kies `{sel_order_id}` en laat bij Extra inzichten het netto resultaat (€ {perf['netto']:.0f}) zien."
        )


@st.fragment
def _view_opdracht3(round_rows: list[d3.RoundOrderRow], dataset_label: str) -> None:
    eventlog = d3.generate_eventlog(round_rows, include_zero_duration=False)
    auto_title = d3.generate_conclusion_title(round_rows, eventlog)

    title_sig = (st.session_state["shared_round_sig"], len(eventlog), auto_title)
    if st.session_state.get("op3_title_sig") != title_sig or "op3_title" not in st.session_state:
        st.session_state["op3_title"] = auto_title
        st.session_state["op3_title_sig"] = title_sig

    h3_left, h3_exp = st.columns([8.5, 1.5], vertical_alignment="center")
    with h3_left:
        ui.render_section_head(
            f"Digitale schaduw · {dataset_label}",
            st.session_state["op3_title"],
        )

    # Instrumentbalk: klokdisplay + slider + 3 live cijfers
    c_clk, c_sldr, c_btns, c_stats = st.columns([1.2, 3.6, 1.8, 4.4], vertical_alignment="center")
    with c_btns:
        b1, b2, b3 = st.columns(3)
        b1.button("+1", on_click=_step_clock, args=(1,), width="stretch")
        b2.button("-1", on_click=_step_clock, args=(-1,), width="stretch")
        b3.button("25", on_click=_set_clock, args=(25,), width="stretch")
    with c_sldr:
        k = int(st.slider("Klokstand (25 naar 0)", min_value=0, max_value=25, key="op3_klok"))
    with c_clk:
        st.markdown(
            f'<div class="tf-clock-box"><div class="tf-clock-label">Klokstand</div>'
            f'<div class="tf-clock-num">{k:02d}</div></div>',
            unsafe_allow_html=True,
        )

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

    with c_stats:
        ui.render_stat_strip(
            [
                ("Bezig nu", f"{bezig_nu}", "orders"),
                ("Wachtend nu", f"{wacht_nu}", "orders"),
                ("Geleverd t/m nu", f"{geleverd_nu}", "klantorders"),
            ]
        )

    order_ids = [r.order_id for r in round_rows]
    default_order_id = order_ids[min(1, len(order_ids) - 1)] if order_ids else ""
    gantt_opts = ["Alle orders"] + order_ids
    if st.session_state.get("op3_gantt_order") not in gantt_opts:
        st.session_state["op3_gantt_order"] = "Alle orders"

    # Hoofdpodium: Bord (links) + Gantt 2D (rechts)
    col_board, col_gantt = st.columns([5, 7], gap="medium")
    with col_gantt:
        gantt_choice = st.selectbox(
            "Order uitlichten & volgen (typ of kies)",
            options=gantt_opts,
            key="op3_gantt_order",
        )
        gantt_selected = None if gantt_choice == "Alle orders" else gantt_choice
        detail_order_id = default_order_id if gantt_selected is None else gantt_selected
        st.session_state["op3_sel_order"] = detail_order_id
        ui.render_plotly(v3.build_gantt_all_orders_plotly(round_rows, eventlog, k, selected_order=gantt_selected))
    with col_board:
        ui.render_plotly(v3.build_board_plotly(board_rows, k))

    with h3_exp:
        with st.popover("Exporteren", width="stretch"):
            _frag_export_op3(round_rows, eventlog, k, detail_order_id, dataset_label)

    _frag_op3_verdieping(round_rows, eventlog, k, wait_rows, cfd_rows, perf, breakdown, util_rows, detail_order_id)
    _frag_op3_conclusie(top_wait, detail_order_id, perf)


# ======================================================================
# VIEW 4 · RONDE-DATA (CENTRALE INVOER VOOR OPDRACHT 2 & 3)
# ======================================================================
@st.fragment
def _view_ronde_data(dataset_label: str) -> None:
    h4_left, h4_exp = st.columns([8.5, 1.5], vertical_alignment="center")
    with h4_left:
        ui.render_section_head(
            "Centrale bron",
            f"Onze Ronde · {dataset_label}",
            "Vul hier één keer de 9 kloktijden van jullie orderpapiertjes in (klok 25 naar 0). Zowel Opdracht 2 als Opdracht 3 werkt direct op deze data.",
        )

    b_col1, b_col2, b_col3 = st.columns([4, 2, 2], vertical_alignment="bottom")
    with b_col1:
        round_source = st.radio(
            "Dataset-bron",
            options=["Voorbeeldronde: Fabriek F1 · Ronde 1", "Eigen fabriek & ronde uit Excel"],
            horizontal=True,
            key="shared_source",
        )
    if round_source == "Eigen fabriek & ronde uit Excel":
        all_orders = _cached_orders()
        with b_col2:
            sb_fab = st.selectbox("Fabriek", sorted(all_orders.keys()), key="shared_fab")
        rondes = sorted({int(r["ronde"]) for r in all_orders[sb_fab]})
        with b_col3:
            sb_ronde = st.selectbox("Ronde", rondes, key="shared_ronde")
    else:
        sb_fab = "F1"
        sb_ronde = 1

    new_sig = (round_source, sb_fab, int(sb_ronde))
    if st.session_state.get("shared_round_sig") != new_sig:
        _init_shared_round(round_source, sb_fab, int(sb_ronde))
        st.rerun()

    with h4_exp:
        with st.popover("Exporteren", width="stretch"):
            evs_now = d3.generate_eventlog(
                _compact_df_to_rows(st.session_state["shared_round_df"], st.session_state["shared_round_meta"]),
                include_zero_duration=False,
            )
            st.download_button(
                "Eventlog CSV (Excel / Power BI)",
                data=d3.eventlog_to_csv_bytes(evs_now),
                file_name=f"opdracht3_eventlog_{sb_fab}_R{sb_ronde}.csv",
                mime="text/csv",
                on_click="ignore",
                width="stretch",
            )

    edited_df = st.data_editor(
        st.session_state["shared_round_df"],
        num_rows="dynamic",
        width="stretch",
        key="shared_data_editor",
    )
    if not edited_df.equals(st.session_state["shared_round_df"]):
        st.session_state["shared_round_df"] = edited_df
        st.rerun(scope="fragment")

    with st.expander("+ Herstelorder (-H1) toevoegen na afkeur"):
        fresh_rows = _compact_df_to_rows(st.session_state["shared_round_df"], st.session_state["shared_round_meta"])
        base_ids = [r.order_id for r in fresh_rows if not r.is_herstel and r.heeft_papiertje]
        c1, c2, c3, c4 = st.columns(4)
        parent_id = c1.selectbox("Bij order", options=base_ids or ["F1-R1-02"], key="add_h_parent")
        h_aantal = int(c2.number_input("Afgekeurd aantal", 1, 5, 1, key="add_h_cnt"))
        h_start = int(c3.number_input("Klokstand herstelbon", 0, 25, 14, key="add_h_start"))
        h_end = int(c4.number_input("Geleverd (klok)", 0, 25, max(0, h_start - 7), key="add_h_end"))
        if st.button("Voeg herstelorder toe"):
            parent = next((r for r in fresh_rows if r.order_id == parent_id), None)
            new_id = f"{parent_id}-H1"
            if parent and not any(r.order_id == new_id for r in fresh_rows):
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
                fresh_rows.append(new_row)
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
                st.session_state["shared_round_df"] = _rows_to_compact_df(fresh_rows)
                st.rerun(scope="fragment")


# ======================================================================
# VIEW 5 · WEEK 4: DIRECTIEDASHBOARD (OPDRACHT 4 · GROEP 19)
# ======================================================================
@st.fragment
def _view_week4() -> None:
    if "sub_w4_last" not in st.session_state:
        st.session_state["sub_w4_last"] = "1 · Overzicht"

    ds = _cached_w4_dataset()
    all_periodes = ds.kalender["Periode"].tolist()
    all_pgs = sorted(ds.artikelen["Productgroep"].unique().tolist())

    f1, f2, f3, f4 = st.columns([3.2, 3.6, 1.6, 1.6], vertical_alignment="bottom")
    with f1:
        per_mode = st.selectbox(
            "Kalender (alle pagina's)",
            options=["Alle maanden", "2026 t/m nu", "2025", "Laatste 3 maanden", "Specifieke maanden"],
            key="w4_per_mode",
        )
    if per_mode == "2026 t/m nu":
        sel_periodes = [p for p in all_periodes if p.startswith("2026-")]
    elif per_mode == "2025":
        sel_periodes = [p for p in all_periodes if p.startswith("2025-")]
    elif per_mode == "Laatste 3 maanden":
        sel_periodes = all_periodes[-3:]
    elif per_mode == "Specifieke maanden":
        sel_periodes = st.multiselect("Kies maanden", options=all_periodes, default=all_periodes[-6:], key="w4_per_multi")
        if not sel_periodes:
            sel_periodes = all_periodes
    else:
        sel_periodes = all_periodes

    with f2:
        sel_pgs = st.multiselect(
            "Productgroep (alle pagina's)",
            options=all_pgs,
            default=all_pgs,
            key="w4_pg_multi",
        )
        if not sel_pgs:
            sel_pgs = all_pgs

    with f3:
        if st.button("Vernieuw data", key="w4_refresh", width="stretch", help="Laad CSV-bestanden opnieuw (live oktober-test)"):
            st.cache_data.clear()
            st.rerun(scope="fragment")

    with f4:
        with st.popover("Exporteren", width="stretch"):
            pdf4_bytes = _cached_w4_pdf(tuple(sel_periodes), tuple(sel_pgs), len(all_periodes))
            st.download_button(
                "Opdracht 4 PDF (A3 · p.1–4 + log)",
                data=pdf4_bytes,
                file_name="opdracht4_dashboard_groep19.pdf",
                mime="application/pdf",
                on_click="ignore",
                width="stretch",
            )
            log_csv = pd.DataFrame(ds.opschoonlog).to_csv(index=False).encode("utf-8")
            st.download_button(
                "Opschoonlog CSV",
                data=log_csv,
                file_name="opdracht4_opschoonlog_groep19.csv",
                mime="text/csv",
                on_click="ignore",
                width="stretch",
            )

    if st.session_state.get("w4_sub_nav") is None:
        st.session_state["w4_sub_nav"] = st.session_state["sub_w4_last"]
    st.segmented_control(
        "Pagina Opdracht 4",
        options=["1 · Overzicht", "2 · Inkoop", "3 · Voorraad", "4 · Capaciteit", "Opschoonlog & Definitiekaarten"],
        label_visibility="collapsed",
        key="w4_sub_nav",
        on_change=_sync_seg,
        args=("w4_sub_nav", "sub_w4_last"),
    )
    active_w4 = st.session_state["sub_w4_last"]
    scope_pill = f"{sel_periodes[0]} t/m {sel_periodes[-1]} · {len(sel_periodes)} mnd"

    ov = w4a.compute_overview_and_margin(ds, sel_periodes, sel_pgs)

    if active_w4 == "1 · Overzicht":
        omz_delta = ((ov["omzet_cur"] - ov["omzet_vj"]) / ov["omzet_vj"] * 100.0) if ov["omzet_vj"] > 0 else 0.0
        h_l, h_r = st.columns([7.4, 2.6], vertical_alignment="center")
        with h_l:
            ui.render_paac_header(
                "Pagina 1 · Directie-overzicht",
                f"Omzet blijft op peil t.o.v. 2025, maar werkelijke brutomarge daalt van {ov['marge_vj_pct']:.0f}% naar {ov['marge_cur_pct']:.0f}%",
                pill=scope_pill,
            )
        with h_r:
            vergelijk_yoy = st.toggle("Vergelijk 2026 met 2025 per maand", value=True, key="w4_yoy_toggle")
        ui.render_stat_strip(
            [
                ("Omzet (2026 / selectie)", f"€ {w4a.fmt_nl(ov['omzet_cur'])}", f"{w4a.fmt_nl_signed(omz_delta, 0)}% t.o.v. 2025 (€ {w4a.fmt_nl(ov['omzet_vj'])})"),
                ("Werkelijke Brutomarge", f"{w4a.fmt_nl(ov['marge_cur_pct'], 0)}%", f"2025: {w4a.fmt_nl(ov['marge_vj_pct'], 0)}%"),
                ("Station-bezetting", f"{w4a.fmt_nl(ov['gem_bezetting'], 0)}%", f"Knelpunt: {ov['knelpunt']} ({w4a.fmt_nl(ov['knelpunt_pct'], 0)}%)"),
                ("Keten-afkeur (t.o.v. L4)", f"{w4a.fmt_nl(ov['afkeur_pct'], 0)}%", "Uitval t.o.v. eindstation L4"),
            ]
        )
        ui.render_plotly(w4v.build_overview_trend_plotly(ov["monthly"], compare_yoy=vergelijk_yoy))
        ui.render_paac_action(
            "Stuur maandelijks op werkelijke EUR-plankprijzen en heronderhandel direct het Teak-contract (zie 2 · Inkoop).",
            f"Waarom: de omzet blijft op peil t.o.v. 2025 (keten-afkeur {ov['afkeur_pct']:.0f}%); het grote rendementsverlies komt uit stijgende Teak-inkoopkosten en capaciteitskrapte op L3.",
            eigenaar="Directie & Inkoop",
            ritme="Maandelijks in MT",
            accent_color=ui.PASTEL_ROSE,
        )

    elif active_w4 == "2 · Inkoop":
        ink = w4a.compute_inkoop_analysis(ds, sel_periodes, sel_pgs)
        tco_df = ink["tco_df"]
        teak_win = tco_df[(tco_df["Houtsoort"] == "Teak") & (tco_df["Aanbevolen"])]
        teak_save = abs(float(teak_win["Verschil_vs_huidig_EUR"].iloc[0])) if len(teak_win) else 57500.0
        teak_save_k = teak_save / 1000.0

        ui.render_paac_header(
            "Pagina 2 · Inkoop & Offertes (Focus op Teak)",
            f"Teak-leverancier De Waal (+42%) veroorzaakt het margelek; zelf Teak zagen bespaart € {teak_save_k:.0f}k per jaar",
            "Eiken & Noten blijven vlak (>31% marge). Zet de eigen zagerij (OF-2611-29, max. 5.000 pl/jr) 100% in op duur Teak.",
            pill=scope_pill,
        )
        ui.render_stat_strip(
            [
                ("Prijsschok Teak (De Waal)", "+42%", "Van € 57 naar € 82 per plank (overige 6 vlak)"),
                ("Teak Brutomarge (2026)", "13%", "2025: 23% (Eiken & Noten blijven >31%)"),
                ("Besparing Teak zelf zagen", f"€ {w4a.fmt_nl(teak_save)} / jr", "OF-2611-29 (3.200 planken, excl. € 26k sunk cost)"),
            ]
        )
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            ui.render_plotly(w4v.build_inkoop_price_plotly(ink["price_by_sup_month"]))
        with c2:
            ui.render_plotly(w4v.build_margin_by_wood_plotly(ink["marge_hout_maand"]))

        tco_l, tco_r = st.columns([1.8, 8.2], vertical_alignment="center")
        with tco_l:
            focus_teak_only = st.toggle("Focus alleen op Teak", value=True, key="w4_teak_focus_toggle")
            st.caption("Uit = alle houtsoorten (Teak in rood, Eiken & Noten in blauw).")
        with tco_r:
            ui.render_plotly(w4v.build_offerte_tco_plotly(tco_df, focus_teak=focus_teak_only))
        ui.render_paac_action(
            "Start eigen zagerij (OF-2611-29) voor 100% van Teak (3.200 planken/jr; overbrug 4 mnd opstart extern) en verleng Eiken (OF-2611-92) & Noten (OF-2611-27).",
            "Waarom: eigen cap. (max. 5.000/jr) rendeert maximaal op duur Teak (zelfs bij 5% zaagafkeur >€ 40k goedkoper); € 26k voorstudie is sunk cost.",
            eigenaar="Inkoopmanager & CFO",
            ritme="Contractbesluit Q4",
            accent_color=ui.PASTEL_BLUE,
        )
        with st.expander("Onderbouwing & volledige offerte-TCO tabel bekijken (Teak, Eiken & Noten)"):
            show_cols = [
                "Houtsoort",
                "Behoefte_planken",
                "OfferteID",
                "Aanbieder",
                "Staffelprijs_EUR",
                "Plankkosten_EUR",
                "Vaste_en_afschrijving_EUR",
                "Jaarkosten_TCO_EUR",
                "Verschil_vs_huidig_EUR",
                "Levertijd_dagen",
                "Capaciteit_opmerking",
            ]
            ui.render_clean_df(tco_df[show_cols])

    elif active_w4 == "3 · Voorraad":
        vr = w4a.compute_voorraad_analysis(ds, sel_periodes, sel_pgs)
        ui.render_paac_header(
            f"Pagina 3 · Voorraad & ABC-focus (peildatum {vr['last_periode']})",
            "5 A-artikelen dragen ~80% van de omzet",
            "Werkkapitaal zit vast in trage C-voorraad (ST-TE: 3,6 mnd), terwijl snellopers en Amerikaanse Noten-houtbuffer voorraad is te krap.",
            pill=scope_pill,
        )
        cs = vr["class_summary"]
        strip_items = [
            (
                f"Klasse {r['ABC_klasse']} ({int(r['Artikelen'])} SKU's)",
                f"{r['Omloopsnelheid']:.1f}× / jr",
                f"Omzet € {w4a.fmt_nl(r['Omzet'])} · {int(r['Maanden_nul'])}× stockout",
            )
            for _, r in cs.iterrows()
        ]
        if strip_items:
            ui.render_stat_strip(strip_items)

        c1, c2 = st.columns(2, gap="medium")
        with c1:
            ui.render_plotly(w4v.build_abc_pareto_plotly(vr["abc"]))
        with c2:
            ui.render_plotly(w4v.build_coverage_plotly(vr["abc"]))

        ui.render_plotly(w4v.build_planken_weeks_plotly(vr["planken_df"]))
        ui.render_paac_action(
            "Verhoog veiligheidsvoorraad op A-artikel BT-TE naar minimaal 1,0 maand, bouw C-artikel ST-TE (3,6 mnd) af en verleng tijdig EU-leverancier Legnami (OF-2611-27, 18 dgn levertijd).",
            "Waarom: Noten heeft nu 3,7 weken voorraad tegenover 5,7 weken levertijd bij VS-leverancier L06; vastleggen van Legnami voorkomt dat Noten door de ondergrens zakt.",
            eigenaar="Supply Chain & Planning",
            ritme="Maandelijkse S&OP",
            accent_color=ui.PASTEL_BLUE,
        )
        with st.expander("Onderbouwing & detailtabellen (ABC per SKU en plankenvoorraad)"):
            st.markdown("**Gereed product — ABC & dekking per StockCode**")
            ui.render_clean_df(
                vr["abc"][
                    [
                        "StockCode",
                        "Productgroep",
                        "ABC_klasse",
                        "Omzet",
                        "Cum_omzet_pct",
                        "Omloopsnelheid",
                        "Laatste_voorraad",
                        "Dekking_maanden",
                        "Maanden_nul",
                    ]
                ]
            )
            st.markdown("**Grondstoffen — Planken in weken dekking**")
            ui.render_clean_df(vr["planken_df"])

    elif active_w4 == "4 · Capaciteit":
        cap = w4a.compute_capaciteit_analysis(ds, sel_periodes, sel_pgs)
        st_df = cap["stations"]
        ts_df = cap["monthly_l3_chain"]
        top_st = st_df.sort_values("Bezetting_pct", ascending=False).iloc[0]
        tot_inv_kost = float(st_df["Invaller_kosten_EUR"].sum())

        ui.render_paac_header(
            "Pagina 4 · Capaciteit, Personeel & Voorraad-impact over de Tijd",
            f"{top_st['ProductielijnID']} · {top_st['Productielijn']} ({top_st['Bezetting_pct']:.0f}% bezetting) is knelpunt: verzuim zonder invallers trekt de voorraad leeg",
            "Op L1 en L2 worden >2.100 invaller-uren ingehuurd bij lage bezetting (<45%), terwijl verzuim op L3 (0u opvang) direct stockouts veroorzaakt.",
            pill=scope_pill,
        )
        ui.render_stat_strip(
            [
                ("Knelpuntstation", f"{top_st['ProductielijnID']} · {top_st['Productielijn']}", f"{top_st['Bezetting_pct']:.0f}% bezetting (overig 28–56%)"),
                ("Verzuim op L3 Afwerking", f"{w4a.fmt_nl(top_st['Afwezig_uren'])} uur", "0 uur invallers beschikbaar"),
                ("Inhuurkosten invallers", f"€ {w4a.fmt_nl(tot_inv_kost)}", "Voornamelijk op L1 Zagerij & L2 Ketel"),
                ("Hoogste uitvalpost", "L2 · Ketel (3%)", "Scheurvorming & kleurverschil"),
            ]
        )
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            ui.render_plotly(w4v.build_station_capacity_plotly(st_df))
        with c2:
            ui.render_plotly(w4v.build_absence_vs_temps_plotly(st_df))

        r2_c1, r2_c2 = st.columns([5.8, 4.2], gap="medium")
        with r2_c1:
            ui.render_plotly(w4v.build_l3_bottleneck_over_time_plotly(ts_df))
        with r2_c2:
            ui.render_plotly(w4v.build_sickness_vs_vacation_ratio_plotly(st_df))

        ui.render_paac_action(
            f"Leid 2 medewerkers van L1/L2 cross-functioneel op voor {top_st['ProductielijnID']} {top_st['Productielijn']} en bouw in rustige zomermaanden gericht A-voorraad op.",
            "Waarom: cross-training bespaart externe inhuur (€ 28/u) én vangt verzuimpieken op L3 op zodat de gereed-productvoorraad niet meer wegzakt.",
            eigenaar="Operations Manager",
            ritme="2-weken nulmeting + S&OP",
            accent_color=ui.PASTEL_ROSE,
        )
        with st.expander("Onderbouwing & detailtabellen (maandreeks L3/voorraad, stationscapaciteit en afkeurredenen)"):
            st.markdown("**Maandreeks Knelpunt L3 Afwerking vs. Afwezigheid & Eindvoorraad**")
            ui.render_clean_df(
                ts_df[
                    [
                        "Periode",
                        "L3_afwezig_uren",
                        "L3_invaller_uren",
                        "L3_arbeidsuren",
                        "L3_netto_uren",
                        "L3_bezetting_pct",
                        "Voorraad_gereed_stuks",
                        "Stockout_skus",
                    ]
                ]
            )
            st.markdown("**Capaciteit & personeelskosten per productielijn**")
            ui.render_clean_df(
                st_df[
                    [
                        "ProductielijnID",
                        "Productielijn",
                        "Medewerkers",
                        "Netto_beschikbare_uren",
                        "Arbeidsuren",
                        "Bezetting_pct",
                        "Aantal_goed",
                        "Max_output_tafels",
                        "Afwezig_uren",
                        "Invaller_uren",
                        "Totale_loonkosten_EUR",
                        "Afkeur_pct",
                    ]
                ]
            )
            st.markdown("**Afkeurredenen per station**")
            ui.render_clean_df(cap["uitval_redenen"])

    else:
        ui.render_paac_header(
            "Bijlage · Data-verantwoording & Governance",
            "Reproduceerbare Python-opschoonpijplijn & KPI-definitiekaarten (Groep 19)",
            "Alle opschoonregels draaien automatisch in week4/loader.py bij nieuwe of verwijderde maandbestanden.",
            pill=scope_pill,
        )
        ui.render_section_head(
            "1 · Data-opschoonlog",
            "Geautomatiseerde opschoonstappen (Groep 19)",
            "Elke geconstateerde fout uit de ruwe CSV-bronnen wordt bij inladen automatisch hersteld en vastgelegd.",
        )
        ui.render_clean_table(
            ds.opschoonlog,
            [
                ("Tabel", "Tabel / Bron"),
                ("Probleem", "Geconstateerd probleem"),
                ("Keuze & actie", "Keuze & Python-actie"),
                ("Waarom logisch", "Waarom bedrijfskundig logisch"),
            ],
        )
        ui.render_section_head(
            "2 · Governance & Sturing",
            "Definitiekaarten per KPI",
            "Eenduidige formules, brontabellen, streefwaarden en eigenaren voor alle zes stuur-KPI's.",
        )
        ui.render_definition_cards(w4a.DEFINITIEKAARTEN)


# ======================================================================
# PAGINA-DISPATCHER
# ======================================================================
if active_page == "01 Flowchart":
    _view_flowchart()
elif active_page == "02 Swimlane & Route":
    _view_opdracht2(round_rows, dataset_label)
elif active_page == "03 Replay":
    _view_opdracht3(round_rows, dataset_label)
elif active_page == "04 Directiedashboard (W4)":
    _view_week4()
elif active_page == "05 W5 IST":
    render_week5_view()
elif active_page == "06 W6 SOLL":
    render_week6_view()
else:
    _view_ronde_data(dataset_label)
