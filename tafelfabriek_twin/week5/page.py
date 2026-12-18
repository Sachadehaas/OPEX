"""Streamlit UI-pagina voor Week 5 (Opdracht 5: De Digital Twin op Data · Groep 19 · Opzet 3)."""

from __future__ import annotations

from dataclasses import asdict, replace
import json
from typing import Dict, List, Tuple

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from opdracht1.svg import render_interactive_svg_html
from shared import ui_theme as ui
from week4 import loader as w4l
from week4.analytics import fmt_nl, fmt_nl_signed
from week5 import api as w5api, layout as w5ly, loader as w5l, pdf as w5p, twin_model as w5m, views as w5v

DEFAULT_AI_NOTE = (
    "Wat AI deed: AI hielp bij het opzetten van de Python/Streamlit-code voor de data-flowchart, de wachtrijformules, "
    "de verschuifbare Opzet 3-plattegrond (1 hokje = 1 m = 8 mm) en de A3 PDF-exports.\n"
    "Welke fouten wij zelf controleerden en eruit haalden met de Groep 19-data:\n"
    "1. Kloktijden vs. werkuren: een directe (Einde - Start) aftrekking in eventlog.csv telde 15,5 nachturen mee als "
    "werktijd op bemande stations. Dit hebben wij gecorrigeerd naar zuivere rooster-werkuren (07:00-15:30 / 08:00-16:30 "
    "excl. 30m pauze), terwijl Lijm (12u), Droogkamer (48u) en Droogvak lak (6u) wél 24/7 zonder mensen doorlopen.\n"
    "2. Roosteruren (4,33 weken vs. echte kalender): de 4,33-weken benadering gaf 640,8 uur op L3 in oktober i.p.v. "
    "exact 652,0 uur (rekening houdend met vaste vrije dagen 'ma'/'vr-middag', feestdagen en startdatum MW09 per dec 2025).\n"
    "3. Ruwe MES-vervuiling: 6 dubbele eventlog-regels, 6 schrijfvarianten ('CNC frees'/'cnc-frees'/'formaatzaag') en "
    "2 op 30 okt nog openstaande partijen (P00097 & P00106) zijn opgeschoond."
)


@st.cache_resource
def _ensure_w5_backend() -> Dict[str, str]:
    """Start de FastAPI-backend (http://127.0.0.1:8502) eenmalig automatisch op de achtergrond."""
    return w5api.ensure_backend_started()


@st.cache_data
def _cached_w5_bundle() -> Tuple[w5l.Week5Dataset, w5m.TwinParameters]:
    w4_ds = w4l.load_and_clean_dataset()
    ds5 = w5l.load_week5_dataset(w4_ds=w4_ds)
    params = w5m.extract_twin_parameters(ds5)
    return ds5, params


@st.cache_data
def _cached_w5_monthly(growth_pct: float, target_periode: str | None = None) -> pd.DataFrame:
    ds5, params = _cached_w5_bundle()
    tp = [target_periode] if target_periode else None
    return w5m.compute_monthly_twin_table(ds5, params, growth_pct=float(growth_pct), demand_source="MES_en_ERP", target_periodes=tp)


@st.cache_data
def _cached_w5_growth_curve(vak_caps_key: Tuple[Tuple[str, float], ...], ref_periode: str = "2026-10") -> dict:
    ds5, params = _cached_w5_bundle()
    return w5m.evaluate_growth_curve(ds5, params, dict(vak_caps_key), ref_periode=ref_periode)


@st.cache_data
def _cached_w5_validation(val_periode: str, c_override: Tuple[Tuple[str, float], ...] = ()) -> dict:
    ds5, params = _cached_w5_bundle()
    if c_override:
        params = replace(params, spreidingsfactor=dict(c_override))
    return w5m.compute_validation_table(ds5, params, periode_choice=val_periode)


@st.cache_data
def _cached_w5_spatial(items_json: str, growth_pct: float, ref_periode: str = "2026-10") -> dict:
    ds5, params = _cached_w5_bundle()
    items = [w5ly.FloorItem(**d) for d in json.loads(items_json)]
    return w5ly.evaluate_spatial_twin(ds5, params, items, growth_pct=float(growth_pct), ref_periode=ref_periode)


@st.cache_data
def _cached_w5_inlever_pdf(
    items_json: str,
    growth_pct: float,
    val_periode: str,
    ai_note: str,
) -> bytes:
    ds5, params = _cached_w5_bundle()
    items = [w5ly.FloorItem(**d) for d in json.loads(items_json)]
    return w5p.build_week5_inlever_pdf_bytes(
        ds=ds5,
        params=params,
        items=items,
        growth_pct=growth_pct,
        val_periode=val_periode,
        ai_verantwoording=ai_note,
    )


@st.cache_data
def _cached_w5_lego_pdf(items_json: str, growth_pct: float) -> bytes:
    ds5, params = _cached_w5_bundle()
    items = [w5ly.FloorItem(**d) for d in json.loads(items_json)]
    sp = w5ly.evaluate_spatial_twin(ds5, params, items, growth_pct=growth_pct, ref_periode="2026-10")
    return w5p.build_opzet3_lego_print_pdf_bytes(items, sp, growth_pct=growth_pct)


def _init_w5_state() -> None:
    if "w5_sub_last" not in st.session_state:
        st.session_state["w5_sub_last"] = "1 · Flowchart (op data)"
    if "w5_groei" not in st.session_state:
        st.session_state["w5_groei"] = 10.0
    if "w5_groei_slider" not in st.session_state:
        st.session_state["w5_groei_slider"] = 10.0
    if "w5_groei_num" not in st.session_state:
        st.session_state["w5_groei_num"] = 10.0
    if "w5_layout_items" not in st.session_state:
        init_items, active_fn = w5ly.load_default_or_saved_layout()
        st.session_state["w5_layout_items"] = [asdict(it) for it in init_items]
        st.session_state["w5_active_layout_file"] = active_fn
    if "w5_save_name" not in st.session_state:
        st.session_state["w5_save_name"] = "groep19_opstelling"
    if "w5_val_periode" not in st.session_state:
        st.session_state["w5_val_periode"] = "2026-10"
    if "w5_ai_note" not in st.session_state:
        st.session_state["w5_ai_note"] = DEFAULT_AI_NOTE
    if "w5_sel_item" not in st.session_state:
        st.session_state["w5_sel_item"] = "afkortzaag"


def _set_growth(val: float) -> None:
    v = round(max(-15.0, min(40.0, float(val))), 1)
    st.session_state["w5_groei"] = v
    st.session_state["w5_groei_slider"] = v
    st.session_state["w5_groei_num"] = v


def _on_growth_slider() -> None:
    v = round(float(st.session_state["w5_groei_slider"]), 1)
    st.session_state["w5_groei"] = v
    st.session_state["w5_groei_num"] = v


def _on_growth_num() -> None:
    v = round(float(st.session_state["w5_groei_num"]), 1)
    st.session_state["w5_groei"] = v
    st.session_state["w5_groei_slider"] = v


def _sync_w5_sub() -> None:
    val = st.session_state.get("w5_sub_nav")
    if val is None:
        st.session_state["w5_sub_nav"] = st.session_state["w5_sub_last"]
    else:
        st.session_state["w5_sub_last"] = val


def _get_layout_items() -> List[w5ly.FloorItem]:
    return [w5ly.FloorItem(**d) for d in st.session_state["w5_layout_items"]]


def _save_layout_items(items: List[w5ly.FloorItem]) -> None:
    st.session_state["w5_layout_items"] = [asdict(it) for it in items]


def _nudge_selected_item(dx: float, dy: float) -> None:
    sel_id = st.session_state.get("w5_sel_item", "afkortzaag")
    items = _get_layout_items()
    for it in items:
        if it.id == sel_id:
            it.x = max(0.0, min(w5ly.HALL_W - it.w, round(it.x + dx, 1)))
            it.y = max(0.0, min(w5ly.HALL_H - it.h, round(it.y + dy, 1)))
            break
    _save_layout_items(items)


def _rotate_selected_item() -> None:
    sel_id = st.session_state.get("w5_sel_item", "afkortzaag")
    order = ["LR", "BT", "RL", "TB"]
    items = _get_layout_items()
    for idx, it in enumerate(items):
        if it.id == sel_id:
            nxt = order[(order.index(it.orient) + 1) % len(order)] if it.orient in order else "LR"
            rot = w5ly.apply_machine_orientation(it, nxt)
            rot.x = max(0.0, min(w5ly.HALL_W - rot.w, rot.x))
            rot.y = max(0.0, min(w5ly.HALL_H - rot.h, rot.y))
            items[idx] = rot
            break
    _save_layout_items(items)


def _reset_layout_v1() -> None:
    _save_layout_items(w5ly.build_initial_layout_v1())


@st.fragment
def render_week5_view() -> None:
    """Hoofdview voor Tab 05: Digital Twin op Data (Week 5 · Groep 19 · Opzet 3)."""
    _init_w5_state()
    _ensure_w5_backend()
    ds5, params = _cached_w5_bundle()
    items = _get_layout_items()
    items_json = json.dumps([asdict(it) for it in items], sort_keys=True)
    growth_pct = float(st.session_state["w5_groei"])

    vak_caps_key = tuple(sorted((it.naam.replace(" (24/7)", ""), float(it.w * it.h)) for it in items if it.kind == "vak"))
    _m_base = _cached_w5_monthly(growth_pct, target_periode=None)
    _l3_base = _m_base[(_m_base["Station"] == "Afwerking")]
    piek_periode = str(_l3_base.loc[_l3_base["Bezetting_pct"].astype(float).idxmax(), "Periode"])
    gr_res = _cached_w5_growth_curve(vak_caps_key, ref_periode=piek_periode)
    g100 = float(gr_res["groei_100_pct"])
    gvak = gr_res["groei_vak_vol_pct"]
    g_ideaal_kost = float(gr_res["ideaal_min_kost_groei_pct"])
    g_ideaal_winst = float(gr_res["ideaal_max_winst_groei_pct"])

    # ==================================================================
    # CENTRALE GROEIKNOP-BALK & EXPORTEREN (ALTIJD ZICHTBAAR BOVENAAN)
    # ==================================================================
    top_c1, top_c2, top_c3, top_c4 = st.columns([3.5, 1.5, 3.6, 1.4], vertical_alignment="bottom")
    with top_c1:
        st.slider(
            "Centrale Groeiknop · Vraag × (1 + groei) in hele twin",
            min_value=-15.0,
            max_value=40.0,
            step=0.5,
            format="%+.1f%%",
            key="w5_groei_slider",
            on_change=_on_growth_slider,
        )
    with top_c2:
        st.number_input(
            "Exacte groei (%)",
            min_value=-15.0,
            max_value=40.0,
            step=0.5,
            format="%.1f",
            key="w5_groei_num",
            on_change=_on_growth_num,
        )
    with top_c3:
        st.caption("Snelkeuze: Huidig · Stap · Model-ideaalpunt · Kantelpunten")
        b1, b2, b3, b4, b5 = st.columns(5)
        b1.button("0%", on_click=_set_growth, args=(0.0,), width="stretch", help="Huidige vraag (0% groei)")
        b2.button("+10%", on_click=_set_growth, args=(10.0,), width="stretch", help="Vaste groeistap +10%")
        b3.button(
            f"Ideaal ({g_ideaal_kost:+.1f}%)",
            on_click=_set_growth,
            args=(g_ideaal_kost,),
            width="stretch",
            help="Model-zoeker: laagste ketenkost per tafel (afweging stilstand vs. wachten, Slide 18)",
        )
        if gvak is not None:
            b4.button(
                f"Vak vol ({gvak:+.1f}%)",
                on_click=_set_growth,
                args=(float(gvak),),
                width="stretch",
                help=f"Eerste wachtrijvak ({gr_res['vak_vol_naam']}) stroomt over op gangpad",
            )
        else:
            b4.button("+20%", on_click=_set_growth, args=(20.0,), width="stretch", help="Groeistap +20%")
        b5.button(
            f"100% ({g100:+.1f}%)",
            on_click=_set_growth,
            args=(g100,),
            width="stretch",
            help=f"Station {gr_res['station_100']} bereikt 100% bezetting in piekmaand oktober",
        )

    with top_c4:
        with st.popover("Exporteren", width="stretch"):
            st.caption("PDF's worden pas op aanvraag gebouwd voor maximale snelheid.")
            inlever_sig = (items_json, growth_pct, st.session_state["w5_val_periode"], st.session_state["w5_ai_note"])
            if st.button("Genereer Inlever-PDF (5 pag. A3)", key="w5_gen_pdf_inlever", width="stretch"):
                st.session_state["w5_pdf_inlever_bytes"] = _cached_w5_inlever_pdf(*inlever_sig)
                st.session_state["w5_pdf_inlever_sig"] = inlever_sig
            if st.session_state.get("w5_pdf_inlever_sig") == inlever_sig and "w5_pdf_inlever_bytes" in st.session_state:
                st.download_button(
                    "Download Inlever-PDF",
                    data=st.session_state["w5_pdf_inlever_bytes"],
                    file_name="opdracht5_digital_twin_groep19.pdf",
                    mime="application/pdf",
                    on_click="ignore",
                    width="stretch",
                )

            lego_sig = (items_json, growth_pct)
            if st.button("Genereer LEGO 2x A3 (100%)", key="w5_gen_pdf_lego", width="stretch"):
                st.session_state["w5_pdf_lego_bytes"] = _cached_w5_lego_pdf(*lego_sig)
                st.session_state["w5_pdf_lego_sig"] = lego_sig
            if st.session_state.get("w5_pdf_lego_sig") == lego_sig and "w5_pdf_lego_bytes" in st.session_state:
                st.download_button(
                    "Download LEGO 2x A3 PDF",
                    data=st.session_state["w5_pdf_lego_bytes"],
                    file_name="opdracht5_plattegrond_opzet3_ware_grootte_2xA3.pdf",
                    mime="application/pdf",
                    on_click="ignore",
                    width="stretch",
                )

            st.download_button(
                "Plattegrond opslaan (JSON)",
                data=items_json.encode("utf-8"),
                file_name="plattegrond_opzet3_groep19.json",
                mime="application/json",
                on_click="ignore",
                width="stretch",
            )

    # Sub-navigatie langs de onderdelen van Opdracht 5
    sub_options = [
        "1 · Flowchart (op data)",
        "2 · In cijfers",
        "3 · In de ruimte (Opzet 3)",
        "4 · Validatie (Twin vs. MES)",
        "5 · Eén knop & Ideaalpunt",
    ]
    if st.session_state.get("w5_sub_last") not in sub_options:
        st.session_state["w5_sub_last"] = sub_options[0]
    if st.session_state.get("w5_sub_nav") not in sub_options:
        st.session_state["w5_sub_nav"] = st.session_state["w5_sub_last"]
    st.segmented_control(
        "Onderdeel Opdracht 5",
        options=sub_options,
        label_visibility="collapsed",
        key="w5_sub_nav",
        on_change=_sync_w5_sub,
    )
    active_sub = st.session_state["w5_sub_last"]

    # Gedeelde doorrekening bij huidige groeiknop (volledig gecached + alleen nodige maanden)
    monthly_df = _m_base
    okt_df = monthly_df[(monthly_df["Periode"] == "2026-10") & (monthly_df["Station"] != "Zagerij L1 (personeel totaal)")]
    spatial_now = _cached_w5_spatial(items_json, growth_pct, ref_periode=piek_periode)
    route_okt = w5m.compute_partij_route_summary(okt_df, params, periode="2026-10")

    # ==================================================================
    # SUB-TAB 1 · FLOWCHART OP DATA
    # ==================================================================
    if active_sub == "1 · Flowchart (op data)":
        ui.render_paac_header(
            "Onderdeel 1 · De Twin als Flowchart op Data (Groep 19)",
            f"Twee stromen (Productiepartijen & Klantorders) met voorraad ertussen · Live doorgerekend bij {growth_pct:+.1f}% groei",
            "Elke stap toont zijn tijd per productgroep en het bronbestand; de zagerij is uitgesplitst naar Afkortzaag, Formaatzaag en CNC-frees.",
            pill=f"Groeiknop {growth_pct:+.1f}%".replace(".", ","),
        )

        dec_opts = {d["id"]: d["titel"] for d in w5m.DECISION_RULES}
        hi_dec = st.pills(
            "Beslisruit (◇) uitlichten & inspecteren",
            options=list(dec_opts.keys()),
            selection_mode="single",
            format_func=lambda k: f"◇ {dec_opts[k]}",
            key="w5_dec_pill",
        )
        if hi_dec:
            d_info = next(d for d in w5m.DECISION_RULES if d["id"] == hi_dec)
            ui.render_pull_quote(
                f"Beslisruit · Wie beslist: {d_info['wie']} · Bron: {d_info['bestand']}",
                f"Wat: {d_info['wat']}",
                f"Op basis waarvan: {d_info['waarop']}",
                border_color=ui.VIOLET,
            )

        fc_svg = w5v.build_data_twin_flowchart_svg(
            params=params,
            monthly_ref_df=okt_df,
            vak_status_map=spatial_now["vak_status_map"],
            growth_pct=growth_pct,
            highlight_decision=hi_dec,
        )
        components.html(render_interactive_svg_html(fc_svg, height_px=650), height=650, scrolling=False)

        ui.render_section_head(
            "Beslissingen in de Twin (◇)",
            "Overzicht van alle 6 beslisruiten: Wat, Wie, Op basis waarvan & Bronbestand",
        )
        ui.render_clean_table(
            w5m.DECISION_RULES,
            [
                ("titel", "Beslisruit (◇)"),
                ("wat", "Wat wordt er besloten?"),
                ("wie", "Door wie?"),
                ("waarop", "Op basis van welk getal uit de data?"),
                ("bestand", "Bronbestand"),
            ],
        )

        with st.expander("Databron-register: waar komt elk getal in de twin vandaan?"):
            ui.render_clean_table(
                params.bron_register,
                [
                    ("Parameter", "Parameter in de Twin"),
                    ("Waarde (Groep 19)", "Waarde uit Groep 19 data"),
                    ("Bronbestand", "Exact CSV-bronbestand"),
                ],
            )

    # ==================================================================
    # SUB-TAB 2 · IN CIJFERS (PER STATION & PER MAAND)
    # ==================================================================
    elif active_sub == "2 · In cijfers":
        l3_rows = monthly_df[monthly_df["Station"] == "Afwerking"]
        piek_l3_idx = l3_rows["Bezetting_pct"].astype(float).idxmax()
        piek_periode = str(l3_rows.loc[piek_l3_idx, "Periode"])
        piek_df = monthly_df[
            (monthly_df["Periode"] == piek_periode)
            & (monthly_df["Station"] != "Zagerij L1 (personeel totaal)")
        ].copy()
        route_piek = w5m.compute_partij_route_summary(piek_df, params, periode=piek_periode)

        st_piek = piek_df.set_index("Station")
        afw_bez = float(st_piek.loc["Afwerking", "Bezetting_pct"])
        afw_ben = float(st_piek.loc["Afwerking", "Benodigd_u"])
        afw_bes = float(st_piek.loc["Afwerking", "Beschikbaar_u"])
        afw_ing = float(st_piek.loc["Afwerking", "Ingeroosterd_u"])
        afw_ziek = float(st_piek.loc["Afwerking", "Ziek_u"])
        afw_vak = float(st_piek.loc["Afwerking", "Vakantie_u"])
        afw_inv = float(st_piek.loc["Afwerking", "Inval_u"])
        afw_tekort = max(0.0, afw_ben - afw_bes)
        afw_wacht = float(st_piek.loc["Afwerking", "Wachten_werk_u"])
        cnc_bez = float(st_piek.loc["CNC-frees", "Bezetting_pct"])
        oee_beschikb_pct = (afw_bes / afw_ing * 100.0) if afw_ing > 0 else 0.0
        oee_verlies_u = max(0.0, afw_ing - afw_bes)

        ui.render_paac_header(
            "Onderdeel 2 · De Twin in Cijfers (per station & per maand · incl. 3 zaagmachines)",
            f"Piekmaand {piek_periode} ({growth_pct:+.1f}% groei): Afwerking op {fmt_nl(afw_bez,1)}% ({fmt_nl(afw_tekort,1)} u tekort → {w5v.fmt_dagen_uren(afw_wacht / 8.0)} wachten); CNC-frees drukste zaag ({fmt_nl(cnc_bez,1)}%)",
            "Beschikbare uren = ingeroosterd (kalender × medewerkers) − ziek − vakantie + inval. OEE = alleen beschikbaarheid (Beschikbaar / Ingeroosterd). Doorlooptijd splitst bemande uren (8u/dag) en 24/7 drooguren (24u/dag).",
            pill="Nov 2025 – Okt 2026",
        )

        ui.render_stat_strip(
            [
                (
                    f"Knelpunt L3 · {piek_periode}",
                    f"{fmt_nl(afw_bez, 1)}%",
                    f"Tekort van {fmt_nl(afw_tekort, 1)} u ({fmt_nl(afw_ben,0)} nodig vs {fmt_nl(afw_bes,0)} u besch., {fmt_nl(afw_inv,0)} u inval) → werk schuift door naar volgende maand",
                ),
                (
                    f"Drukste zaag · {piek_periode}",
                    f"{fmt_nl(cnc_bez, 1)}%",
                    f"CNC draait door terwijl L3 overloopt (Formaat {fmt_nl(st_piek.loc['Formaatzaag','Bezetting_pct'],1)}% · Afkort {fmt_nl(st_piek.loc['Afkortzaag','Bezetting_pct'],1)}%) → stapelt tussenvoorraad vóór L3 op",
                ),
                (
                    f"Wachten vóór L3 · {piek_periode}",
                    w5v.fmt_dagen_uren(afw_wacht / 8.0),
                    f"{fmt_nl(afw_wacht, 1)} werkuren stilstand in de wachtrij (werkdag = 8u) vóór L3, bovenop bewerking",
                ),
                (
                    f"Partij-doorlooptijd · {piek_periode}",
                    w5v.fmt_dagen_uren(route_piek["totaal_werkdagen"]),
                    f"Productiepartij: {w5v.fmt_dagen_uren(route_piek['wachten_dagen'])} wachten + {w5v.fmt_dagen_uren(route_piek['onbemand_24_7_dagen'], 24.0, singular='dag', plural='dagen')} 24/7 drogen → boven 5 werkdagen levertijd",
                    "Een productiepartij (P-nummer) is een interne serie van ~10 tafels die op voorraad wordt geproduceerd — géén klantorder (KO-nummer).",
                ),
                (
                    f"OEE (Beschikbaarheid L3) · {piek_periode}",
                    f"{fmt_nl(oee_beschikb_pct, 1)}%",
                    f"{fmt_nl(oee_verlies_u, 0)} van {fmt_nl(afw_ing, 0)} ingeroosterde uren gaat verloren ({fmt_nl(afw_ziek,0)} u ziek + {fmt_nl(afw_vak,0)} u vakantie)",
                ),
            ]
        )

        ctrl_c1, ctrl_c2 = st.columns([5.6, 4.4], gap="medium", vertical_alignment="bottom")
        with ctrl_c2:
            use_log_rt = st.toggle(
                "Logaritmische schaal (y-as)",
                value=True,
                key="w5_rt_log_scale",
            )

        c1, c2 = st.columns([5.6, 4.4], gap="medium")
        with c1:
            ui.render_plotly(w5v.build_jaarkaart_bezetting_plotly(monthly_df, growth_pct=growth_pct), key="w5_jk_plot")
        with c2:
            ui.render_plotly(w5v.build_route_leadtime_plotly(route_piek, log_scale=use_log_rt), key="w5_rt_plot")

        piek_filter_label = f"Piekmaand ({piek_periode})"
        f_col1, f_col2 = st.columns([3.5, 6.5], vertical_alignment="bottom")
        with f_col1:
            m_filter = st.selectbox(
                "Toon maanden in cijfertabel",
                options=[
                    "MES-maanden (2026-09 & 2026-10)",
                    piek_filter_label,
                    "Alle 12 maanden (2025-11 t/m 2026-10)",
                ],
                key="w5_m_tbl_filter",
            )
        if m_filter == piek_filter_label:
            tbl_sub = monthly_df[monthly_df["Periode"] == piek_periode].copy()
        elif m_filter == "MES-maanden (2026-09 & 2026-10)":
            tbl_sub = monthly_df[monthly_df["Periode"].isin(["2026-09", "2026-10"])].copy()
        else:
            tbl_sub = monthly_df.copy()

        disp_rows = [
            {
                "Maand": str(r["Periode"]),
                "Station": str(r["Station"]),
                "Capaciteitsbasis": str(r["Soort_capaciteit"]),
                "Tafels": f"{int(round(r['Tafels']))}",
                "Ingeroosterd": f"{fmt_nl(r['Ingeroosterd_u'], 1)} u",
                "Ziek": f"{fmt_nl(r['Ziek_u'], 1)} u",
                "Vakantie": f"{fmt_nl(r['Vakantie_u'], 1)} u",
                "Inval": f"{fmt_nl(r['Inval_u'], 1)} u",
                "Beschikbaar": f"{fmt_nl(r['Beschikbaar_u'], 1)} u",
                "Benodigd": f"{fmt_nl(r['Benodigd_u'], 1)} u",
                "Bezetting": f"{fmt_nl(r['Bezetting_pct'], 1)}%",
                "Wachten": f"{fmt_nl(r['Wachten_werk_u'], 2)} u ({fmt_nl(r['Wachten_dagen'], 2)} d)",
                "Doorlooptijd": "zie machines" if r["Station"] == "Zagerij L1 (personeel totaal)" else f"{fmt_nl(r['Doorlooptijd_dagen'], 2)} d",
            }
            for _, r in tbl_sub.iterrows()
        ]
        ui.render_clean_table(
            disp_rows,
            [
                ("Maand", "Maand"),
                ("Station", "Station / Machine"),
                ("Tafels", "Tafels"),
                ("Ingeroosterd", "Rooster"),
                ("Ziek", "− Ziek"),
                ("Vakantie", "− Vak."),
                ("Inval", "+ Inval"),
                ("Beschikbaar", "= Beschikbaar"),
                ("Benodigd", "Werk nodig"),
                ("Bezetting", "Bezetting"),
                ("Wachten", "Wachttijd"),
                ("Doorlooptijd", "Doorlooptijd"),
            ],
        )

        with st.expander("Verdieping: Bewerkingstijden per machine/productgroep & Ketelladingen per houtsoort"):
            e1, e2 = st.columns(2, gap="medium")
            with e1:
                st.markdown("**Bewerkingstijden per tafel uit MES & Stamdata**")
                bt_rows = []
                for pg in ("Bijzettafels", "Statafels", "Salontafels", "Eettafels"):
                    bt_rows.append(
                        {
                            "Productgroep": pg,
                            "Afkortzaag (mach.min)": fmt_nl(params.station_min_per_tafel[("Afkortzaag", pg)], 2),
                            "Formaatzaag (mach.min)": fmt_nl(params.station_min_per_tafel[("Formaatzaag", pg)], 2),
                            "CNC-frees (mach.min)": fmt_nl(params.station_min_per_tafel[("CNC-frees", pg)], 2),
                            "Afwerking L3 (pers.min)": fmt_nl(params.labor_min_per_tafel[("L3", pg)], 0),
                            "Meetbank L4 (pers.min)": fmt_nl(params.labor_min_per_tafel[("L4", pg)], 0),
                        }
                    )
                ui.render_clean_df(pd.DataFrame(bt_rows))
            with e2:
                st.markdown("**Impregneerketel-vulling per houtsoort (`MES/ketelladingen.csv`)**")
                ui.render_clean_df(params.ketel_by_hout)

    # ==================================================================
    # SUB-TAB 3 · IN DE RUIMTE (OPZET 3 · VERSCHUIFBAAR)
    # ==================================================================
    elif active_sub == "3 · In de ruimte (Opzet 3)":
        vak_df = spatial_now["vak_df"]
        vak_by_id = vak_df.set_index("id")
        tot_nodig_m2 = float(vak_df["Piekdag_nodig_m2"].sum())
        tot_cap_m2 = float(vak_df["Vak_cap_m2"].sum())
        tot_pct = 100.0 * tot_nodig_m2 / max(1.0, tot_cap_m2)
        ruimte_diff_m2 = tot_nodig_m2 - tot_cap_m2

        def _pct_tone(pct: float) -> str:
            if pct > 110.0:
                return "danger"
            if pct >= 80.0:
                return "warn"
            return ""

        def _vak_kpi(vak_id: str) -> Tuple[str, str, str, str, str]:
            r = vak_by_id.loc[vak_id]
            pct = float(r["Piek_vulling_pct"])
            return (
                f"{r['Vak']} ({piek_periode})",
                f"{fmt_nl(r['Piekdag_nodig_m2'], 1)} m² nodig",
                f"{fmt_nl(r['Vak_cap_m2'], 0)} m² nu ingetekend ({pct:.0f}%)",
                "",
                _pct_tone(pct),
            )

        ui.render_paac_header(
            "Onderdeel 3 · De Ruimtelijke Twin op Werkblad Opzet 3 (88 × 33 m = 2.904 m² · 1 hokje = 1 m)",
            "Indeling: U-vorm vanwege het laaddock IN en UIT, veel ruimte voor opschaling",
            "",
            pill="Printbaar op 2× A3 (100% = 8 mm/m)",
        )

        # Rij 1: Overzicht over de volledige breedte (route + totaal nodig + toename nodig)
        ui.render_stat_strip(
            [
                (
                    "Afgelegde route (totaal)",
                    f"{spatial_now['tot_partij_meters']:.0f} m",
                    "Totale route van 1 partij (Laaddock IN t/m UIT)",
                ),
                (
                    f"Totaal benodigde wachtruimte ({piek_periode})",
                    f"{fmt_nl(tot_nodig_m2, 1)} m² nodig",
                    f"{fmt_nl(tot_cap_m2, 0)} m² nu ingetekend ({tot_pct:.0f}%)",
                    "Wet van Little: gemiddeld aantal pallets in de rij = (pallets per werkdag) × (wachttijd in werkdagen), opgeschaald naar een drukke piekdag.",
                    _pct_tone(tot_pct),
                ),
                (
                    f"Toename in ruimte nodig ({piek_periode})",
                    f"{fmt_nl_signed(ruimte_diff_m2, 1)} m²",
                    f"Nodig ({fmt_nl(tot_nodig_m2, 1)} m²) − ingetekend ({fmt_nl(tot_cap_m2, 0)} m²)",
                    "",
                    _pct_tone(tot_pct),
                ),
            ]
        )
        # Rij 2: Alle 8 vakken samengevoegd en compacter weergegeven
        ui.render_stat_strip(
            [
                _vak_kpi("houtopslag"),
                _vak_kpi("rij_zagerij"),
                _vak_kpi("lijm_vak"),
                _vak_kpi("rij_ketel"),
                _vak_kpi("rij_afwerking"),
                _vak_kpi("droogvak_lak"),
                _vak_kpi("rij_meetbank"),
                _vak_kpi("verzendzone"),
            ],
            compact=True,
        )

        if spatial_now["warnings"]:
            for w_msg in spatial_now["warnings"]:
                ui.render_pull_quote("Ruimtelijke botsing gedetecteerd", w_msg, "Verschuif of draai het onderdeel hieronder zodat alle gangpaden en muren vrij zijn.", border_color=ui.CRIMSON)

        # Verwerk eventuele nieuwe klik vanuit de tekening vóórdat de selectbox wordt aangemaakt
        pending_pick = st.session_state.pop("w5_pending_sel_item", None)
        if pending_pick:
            st.session_state["w5_sel_item"] = pending_pick

        # Interactieve Schuif- & Vakgrootte-editor (links plattegrond, rechts schuifpaneel)
        ed_left, ed_right = st.columns([7.1, 2.9], gap="medium")

        with ed_right:
            st.markdown("**Schuif & Verbeter Plattegrond**")
            item_labels = {it.id: f"{'[Machine]' if it.kind == 'machine' else '[Vak]'} {it.naam}" for it in items}
            sel_id = st.selectbox(
                "Kies machine of wachtrijvak",
                options=list(item_labels.keys()),
                format_func=lambda k: item_labels[k],
                key="w5_sel_item",
            )
            sel_idx = next(i for i, it in enumerate(items) if it.id == sel_id)
            sel_it = items[sel_idx]

            # Snelle 1-meter pijlknoppen + 90 graden draaien
            nb1, nb2, nb3, nb4, nb5 = st.columns(5)
            nb1.button("←", on_click=_nudge_selected_item, args=(-1.0, 0.0), width="stretch", help="1 meter naar links")
            nb2.button("→", on_click=_nudge_selected_item, args=(1.0, 0.0), width="stretch", help="1 meter naar rechts")
            nb3.button("↓", on_click=_nudge_selected_item, args=(0.0, -1.0), width="stretch", help="1 meter omlaag")
            nb4.button("↑", on_click=_nudge_selected_item, args=(0.0, 1.0), width="stretch", help="1 meter omhoog")
            nb5.button("↻", on_click=_rotate_selected_item, width="stretch", help="Draai 90° (verander IN/UIT of deurzijde)")

            cx1, cx2 = st.columns(2)
            new_x = cx1.number_input(
                "X linksonder (m)",
                min_value=0.0,
                max_value=float(w5ly.HALL_W - sel_it.w),
                value=float(sel_it.x),
                step=1.0,
                key=f"w5_x_{sel_id}_{sel_it.x}_{sel_it.w}",
            )
            new_y = cx2.number_input(
                "Y linksonder (m)",
                min_value=0.0,
                max_value=float(w5ly.HALL_H - sel_it.h),
                value=float(sel_it.y),
                step=1.0,
                key=f"w5_y_{sel_id}_{sel_it.y}_{sel_it.h}",
            )

            or_keys = list(w5ly.ORIENTATION_LABELS.keys())
            new_orient = st.selectbox(
                "Oriëntatie (IN -> UIT / Deur)",
                options=or_keys,
                index=or_keys.index(sel_it.orient) if sel_it.orient in or_keys else 0,
                format_func=lambda k: w5ly.ORIENTATION_LABELS[k],
                key=f"w5_or_{sel_id}_{sel_it.orient}",
            )

            changed = False
            if new_orient != sel_it.orient:
                sel_it = w5ly.apply_machine_orientation(sel_it, new_orient)
                sel_it.x = min(sel_it.x, w5ly.HALL_W - sel_it.w)
                sel_it.y = min(sel_it.y, w5ly.HALL_H - sel_it.h)
                changed = True

            if abs(new_x - sel_it.x) > 1e-4 or abs(new_y - sel_it.y) > 1e-4:
                sel_it.x = float(new_x)
                sel_it.y = float(new_y)
                changed = True

            if sel_it.kind == "vak":
                cw1, cw2 = st.columns(2)
                new_w = cw1.number_input(
                    "Vak breedte (m)",
                    min_value=1.0,
                    max_value=30.0,
                    value=float(sel_it.w),
                    step=1.0,
                    key=f"w5_vw_{sel_id}_{sel_it.w}",
                )
                new_h = cw2.number_input(
                    "Vak hoogte (m)",
                    min_value=1.0,
                    max_value=25.0,
                    value=float(sel_it.h),
                    step=1.0,
                    key=f"w5_vh_{sel_id}_{sel_it.h}",
                )
                if abs(new_w - sel_it.w) > 1e-4 or abs(new_h - sel_it.h) > 1e-4:
                    sel_it.w = float(new_w)
                    sel_it.h = float(new_h)
                    sel_it.x = min(sel_it.x, w5ly.HALL_W - sel_it.w)
                    sel_it.y = min(sel_it.y, w5ly.HALL_H - sel_it.h)
                    changed = True
                st.caption(f"Vakoppervlak: **{sel_it.w * sel_it.h:.0f} m²** (1 pallet = 1 m², eettafelkar = 2 m²)")
            else:
                st.caption(f"Vaste ware-grootte maat: **{sel_it.w:.0f} × {sel_it.h:.0f} m** (`machines_ware_grootte.pdf`)")

            if changed:
                items[sel_idx] = sel_it
                _save_layout_items(items)
                st.rerun(scope="fragment")

            show_rt = st.toggle("Toon partijroute & meters", value=True, key="w5_show_route")
            show_sp = st.toggle("Toon A3 Vel 1 / Vel 2 snijlijn (44 m)", value=True, key="w5_show_split")

            st.markdown("---")
            st.markdown("**Projectmap (`week5/layouts/`)**")
            saved_files = w5ly.list_saved_layouts()
            cur_fn = st.session_state.get("w5_active_layout_file", w5ly.STARTOPSTELLING_V1_FILE)
            pick_fn = st.selectbox(
                "Opgeslagen opstelling kiezen",
                options=saved_files,
                index=saved_files.index(cur_fn) if cur_fn in saved_files else 0,
                key="w5_pick_layout_fn",
            )
            lb1, lb2 = st.columns(2)
            if lb1.button("Laad keuze", width="stretch"):
                _save_layout_items(w5ly.load_layout_from_dir(pick_fn))
                st.session_state["w5_active_layout_file"] = pick_fn
                st.rerun(scope="fragment")
            lb2.button("Reset v1", on_click=_reset_layout_v1, width="stretch")

            sv_name = st.text_input("Bestandsnaam (in week5/layouts/)", key="w5_save_name")
            if st.button("Sla op in week5/layouts/", width="stretch"):
                saved_fn = w5ly.save_layout_to_dir(items, sv_name)
                st.session_state["w5_active_layout_file"] = saved_fn
                st.success(f"Opgeslagen: week5/layouts/{saved_fn}")

        with ed_left:
            fp_fig = w5ly.build_floorplan_plotly(
                items=items,
                spatial_eval=spatial_now,
                show_route=show_rt,
                show_sheet_split=show_sp,
                selected_item_id=sel_id,
            )
            floor_ev = st.plotly_chart(
                fp_fig,
                width="stretch",
                config=ui.PLOTLY_CONFIG,
                key="w5_floor_plot",
                on_select="rerun",
                selection_mode="points",
            )
            st.caption("Tip: klik direct op een machine of wachtrijvak in de tekening om hem te selecteren en met ← → ↓ ↑ te verschuiven.")
            if floor_ev and isinstance(floor_ev, dict):
                pts = floor_ev.get("selection", {}).get("points", [])
                if pts:
                    picked_id = pts[0].get("customdata")
                    if (
                        picked_id
                        and picked_id in item_labels
                        and picked_id != st.session_state.get("w5_last_floor_click")
                    ):
                        st.session_state["w5_last_floor_click"] = picked_id
                        if picked_id != st.session_state.get("w5_sel_item"):
                            st.session_state["w5_pending_sel_item"] = picked_id
                            st.rerun(scope="fragment")
                else:
                    st.session_state["w5_last_floor_click"] = None

        with st.expander("Tabel-editor: verschuif meerdere machines/vakken tegelijk of laad een opgeslagen JSON-indeling"):
            ed_df_in = pd.DataFrame(
                [
                    {
                        "id": it.id,
                        "Onderdeel": it.naam,
                        "Soort": it.kind,
                        "X_m": float(it.x),
                        "Y_m": float(it.y),
                        "Breedte_m": float(it.w),
                        "Hoogte_m": float(it.h),
                        "Richting": it.orient,
                    }
                    for it in items
                ]
            )
            ed_df_out = st.data_editor(
                ed_df_in,
                disabled=["id", "Onderdeel", "Soort"],
                hide_index=True,
                width="stretch",
                column_config={
                    "Richting": st.column_config.SelectboxColumn("Richting (IN->UIT)", options=["LR", "RL", "BT", "TB"]),
                    "X_m": st.column_config.NumberColumn("X (0..88 m)", min_value=0.0, max_value=88.0, step=1.0),
                    "Y_m": st.column_config.NumberColumn("Y (0..33 m)", min_value=0.0, max_value=33.0, step=1.0),
                    "Breedte_m": st.column_config.NumberColumn("Breedte (m)", min_value=1.0, max_value=30.0, step=1.0),
                    "Hoogte_m": st.column_config.NumberColumn("Hoogte (m)", min_value=1.0, max_value=25.0, step=1.0),
                },
                key="w5_bulk_editor",
            )
            if not ed_df_out.equals(ed_df_in):
                updated_list: List[w5ly.FloorItem] = []
                orig_map = {it.id: it for it in items}
                for _, r in ed_df_out.iterrows():
                    oid = str(r["id"])
                    base_it = orig_map[oid]
                    n_or = str(r["Richting"]) if str(r["Richting"]) in ("LR", "RL", "BT", "TB") else base_it.orient
                    cand = w5ly.apply_machine_orientation(base_it, n_or)
                    if cand.kind == "vak":
                        cand.w = max(1.0, float(r["Breedte_m"]))
                        cand.h = max(1.0, float(r["Hoogte_m"]))
                    cand.x = max(0.0, min(w5ly.HALL_W - cand.w, float(r["X_m"])))
                    cand.y = max(0.0, min(w5ly.HALL_H - cand.h, float(r["Y_m"])))
                    updated_list.append(cand)
                _save_layout_items(updated_list)
                st.rerun(scope="fragment")

            up_json = st.file_uploader("Laad eerder opgeslagen plattegrond (.json)", type=["json"], key="w5_json_up")
            if up_json is not None:
                try:
                    loaded_dicts = json.loads(up_json.getvalue().decode("utf-8"))
                    loaded_items = [w5ly.FloorItem(**d) for d in loaded_dicts]
                    if len(loaded_items) == len(items):
                        _save_layout_items(loaded_items)
                        st.success("Plattegrond succesvol ingeladen!")
                except Exception as exc:
                    st.error(f"Kon JSON niet inladen: {exc}")

        p_left, p_right = st.columns([5.6, 4.4], gap="medium")
        with p_left:
            ui.render_plotly(w5v.build_vak_capacity_plotly(spatial_now["vak_df"], growth_pct=growth_pct), key="w5_vak_plot")
        with p_right:
            st.markdown("**Route van één partij (`UIT → IN`) & Transportmiddel**")
            ui.render_clean_df(spatial_now["legs_df"])

    # ==================================================================
    # SUB-TAB 4 · KLOPT HET? (VALIDATIE NAAST DE EVENTLOG)
    # ==================================================================
    elif active_sub == "4 · Validatie (Twin vs. MES)":
        c_stations = ["Afkortzaag", "Formaatzaag", "CNC-frees", "Ketel", "Afwerking", "Meetbank"]

        def _reset_c_cb(defaults_map: Dict[str, float], stations_list: List[str]) -> None:
            for st_nm in stations_list:
                st.session_state[f"w5_c_override_{st_nm}"] = round(float(defaults_map.get(st_nm, 1.0)), 3)

        def _optimize_c_cb(periode_val: str, stations_list: List[str]) -> None:
            # Altijd optimaliseren op schone standaardmaand (2026-10, zonder september-ziektegolf van 188u op L3)
            clean_periode = "2026-10"
            base_res = _cached_w5_validation(clean_periode, c_override=tuple((s, 1.0) for s in stations_list))
            bt = base_res["table"].set_index("Station")
            for st_nm in stations_list:
                if st_nm not in bt.index:
                    continue
                ev_w = float(bt.loc[st_nm, "Eventlog_wacht_u"])
                c1_w = float(bt.loc[st_nm, "Twin_wacht_u"])
                if c1_w > 1e-4:
                    opt_c = max(0.05, min(5.0, ev_w / c1_w))
                else:
                    opt_c = 0.20
                st.session_state[f"w5_c_override_{st_nm}"] = round(opt_c, 2)

        ui.render_paac_header(
            "Onderdeel 4 · Validatie: Digital Twin naast de echte MES-fabriek",
            "De Digital Twin berekent per station de bezetting uit het Week 4-rooster en bewerkingstijden, en bepaalt de wachttijd met de Kingman-formule (inclusief spreiding c) en de Wet van Little. In dit tabblad toetsen we die formules direct aan de gemeten werkelijkheid uit de MES-fabriek.",
            "",
            pill="MES sep–okt 2026",
            tooltip="Wet van Little (voorgeschreven in Opdracht 5): gemiddeld aantal pallets in de wachtrij = (pallets per werkdag) × (gemiddelde wachttijd in werkdagen). Voorbeeld: komen er 8 pallets/dag aan en wachten ze gemiddeld 1,5 werkdag, dan staan er gemiddeld 12 pallets in de rij.",
        )

        v_top1, v_top2 = st.columns([3.0, 7.0], vertical_alignment="top")
        with v_top1:
            val_per = st.selectbox(
                "Validatieperiode (MES-export)",
                options=["2026-10", "2026-09", "Sep-Okt totaal"],
                key="w5_val_periode",
            )
        with v_top2:
            with st.expander("Spreidingsfactor c per station aanpassen (standaard = MES-kalibratie okt 2026)", expanded=False):
                st.caption(
                    "ⓘ Kalibratie & optimum gebruiken alleen de normale maand (okt 2026), níet september (188u ziek op L3): "
                    "afwezigheid verhoogt ρ (beschikbare uren) en hoort niet in c."
                )
                c_cols = st.columns(len(c_stations))
                custom_c: Dict[str, float] = {}
                for idx, st_nm in enumerate(c_stations):
                    def_c = round(float(params.spreidingsfactor.get(st_nm, 1.0)), 3)
                    k_c = f"w5_c_override_{st_nm}"
                    if k_c not in st.session_state:
                        st.session_state[k_c] = def_c
                    custom_c[st_nm] = float(
                        c_cols[idx].number_input(
                            st_nm,
                            min_value=0.0,
                            max_value=5.0,
                            step=0.05,
                            format="%.2f",
                            key=k_c,
                        )
                    )
                cb1, cb2 = st.columns(2)
                cb1.button(
                    "Herstel standaard c-waarden",
                    key="w5_reset_c_btn",
                    on_click=_reset_c_cb,
                    args=(params.spreidingsfactor, c_stations),
                    width="stretch",
                )
                cb2.button(
                    "Zoek ideale c (lineair optimum)",
                    key="w5_opt_c_btn",
                    on_click=_optimize_c_cb,
                    args=(val_per, c_stations),
                    help="Lost per station lineair op welke c de wachttijd van de Twin exact op die van de MES-eventlog legt.",
                    width="stretch",
                )

        val_res = _cached_w5_validation(val_per, c_override=tuple(sorted(custom_c.items())))
        vdf = val_res["table"]

        ui.render_plotly(w5v.build_validation_comparison_plotly(vdf, val_per), key="w5_val_plot")

        val_disp = [
            {
                "Station": str(r["Station"]),
                "Bezetting": f"{fmt_nl(r['Twin_bezetting_pct'], 1)}% vs. {fmt_nl(r['Eventlog_bezetting_pct'], 1)}% ({fmt_nl_signed(r['Verschil_bezetting_pt'], 1)} pt)",
                "Wachttijd": f"{fmt_nl(r['Twin_wacht_u'], 1)} vs. {fmt_nl(r['Eventlog_wacht_u'], 1)} u",
                "Pallets rij": f"{fmt_nl(r['Twin_pallets_rij'], 1)} vs. {fmt_nl(r['Eventlog_pallets_rij'], 1)}",
                "Vloer 23u": f"{fmt_nl(r['Vloer_23u_gem_m2'], 1)} / {fmt_nl(r['Vloer_23u_piek_m2'], 1)} m²",
                "Doorlooptijd": f"{fmt_nl(r['Twin_doorloop_d'], 2)} vs. {fmt_nl(r['Eventlog_doorloop_d'], 2)} werkdgn",
            }
            for _, r in vdf.iterrows()
        ]
        ui.render_clean_table(
            val_disp,
            [
                ("Station", "Station"),
                ("Bezetting", "Bezetting (Twin vs. MES)"),
                ("Wachttijd", "Wachttijd (Twin vs. MES)"),
                ("Pallets rij", "Pallets in rij (Twin vs. MES)"),
                ("Vloer 23u", "Vloer 23:00 (gem / piek)"),
                ("Doorlooptijd", "Doorlooptijd (Twin vs. MES)"),
            ],
        )

        with st.expander("Verklaarde afwijkingen: waarom wijkt de Twin af van MES?", expanded=False):
            vk_cols = st.columns(len(val_res["verklaringen"]))
            for idx, vk in enumerate(val_res["verklaringen"]):
                with vk_cols[idx]:
                    ui.render_pull_quote(
                        vk["Waar"],
                        vk["Wat wijkt af"],
                        f"Waarom (uit de data): {vk['Waarom (uit de data)']}",
                        border_color=ui.PASTEL_ROSE,
                    )

        with st.expander("Week 5 MES Data-opschoonlog (automatisch hersteld in week5/loader.py)"):
            ui.render_clean_table(
                ds5.opschoonlog_w5,
                [
                    ("Bestand", "Bronbestand"),
                    ("Probleem", "Geconstateerd probleem"),
                    ("Actie", "Python-opschoonactie"),
                    ("Impact op twin", "Waarom cruciaal voor de Twin"),
                ],
            )

    # ==================================================================
    # SUB-TAB 5 · EÉN KNOP (GROEI, KANTELPUNTEN & IDEAALPUNT-ZOEKER)
    # ==================================================================
    else:
        m0 = _cached_w5_monthly(0.0, target_periode=piek_periode)
        mk = _cached_w5_monthly(g100, target_periode=piek_periode)
        sp0 = _cached_w5_spatial(items_json, 0.0, ref_periode=piek_periode)
        spk = _cached_w5_spatial(items_json, g100, ref_periode=piek_periode)

        s0 = m0[(m0["Periode"] == piek_periode) & (m0["Station"] != "Zagerij L1 (personeel totaal)")].set_index("Station")
        sg = monthly_df[(monthly_df["Periode"] == piek_periode) & (monthly_df["Station"] != "Zagerij L1 (personeel totaal)")].set_index("Station")
        sk = mk[(mk["Periode"] == piek_periode) & (mk["Station"] != "Zagerij L1 (personeel totaal)")].set_index("Station")
        l3_0_bez = float(s0.loc["Afwerking", "Bezetting_pct"])
        l3_now_bez = float(sg.loc["Afwerking", "Bezetting_pct"])

        gvak_lbl = f"{gvak:+.1f}% ({gr_res['vak_vol_naam']})" if gvak is not None else "> +40% (alle vakken ruim)"
        ui.render_paac_header(
            f"Onderdeel 5 · Eén Knop: Groeiscenario's, Kantelpunten & Ideaalpunt (Piekmaand {piek_periode})",
            f"Vloer loopt eerst vol bij {gvak_lbl}; Station {gr_res['station_100']} bereikt 100% capaciteit bij {g100:+.1f}%",
            f"Bij 0,0% groei zit Afwerking (L3) in piekmaand {piek_periode} al op {fmt_nl(l3_0_bez, 1)}%. Het kostenmodel zoekt automatisch het economisch ideale groeipunt vóór wacht- en overloopkosten exploderen.",
            pill=f"Actieve knop: {growth_pct:+.1f}%".replace(".", ","),
        )

        ui.render_stat_strip(
            [
                (
                    "85%-grens (wacht-explosie)",
                    f"{gr_res['groei_85_pct']:+.1f}% ({gr_res['station_85']})",
                    f"In {piek_periode} bij 0% groei zit L3 al op {fmt_nl(l3_0_bez, 1)}%",
                ),
                (
                    "Vast in de Ruimte (vak >100%)",
                    gvak_lbl,
                    "Eerste vak waar pallets op het gangpad komen",
                ),
                (
                    "Vast in de Tijd (station 100%)",
                    f"{g100:+.1f}% ({gr_res['station_100']})",
                    "Rij groeit elke dag structureel door",
                ),
                (
                    "Model: Laagste Kost/tafel",
                    f"{g_ideaal_kost:+.1f}% groei",
                    f"Optimale L3-bezetting: {fmt_nl(gr_res['ideaal_min_kost_bezetting_pct'], 1)}%",
                ),
                (
                    "Model: Max Netto Resultaat",
                    f"{g_ideaal_winst:+.1f}% groei",
                    f"Bij L3-bezetting {fmt_nl(gr_res['ideaal_max_winst_bezetting_pct'], 1)}% (vóór wacht-explosie)",
                ),
            ]
        )

        g_col1, g_col2 = st.columns(2, gap="medium")
        with g_col1:
            ui.render_plotly(w5v.build_growth_thresholds_plotly(gr_res, growth_pct), key="w5_gr_plot")
        with g_col2:
            ui.render_plotly(w5v.build_ideal_growth_model_plotly(gr_res, growth_pct), key="w5_id_plot")

        # Vergelijkingstabel Vóór (0%) vs. Huidige Knop (growth_pct) vs. 100%-Kantelpunt (g100)
        ui.render_section_head(
            "Twin Vóór en Na de Knop",
            f"Vergelijking in piekmaand {piek_periode}: 0,0% (Huidig) vs. {growth_pct:+.1f}% (Jouw Groeiknop) vs. {g100:+.1f}% (100% Capaciteitsgrens)",
        )

        cmp_tbl = []
        for st_nm in ("Afkortzaag", "Formaatzaag", "CNC-frees", "Ketel", "Afwerking", "Meetbank"):
            cmp_tbl.append(
                {
                    "Onderdeel": f"Station · {st_nm}",
                    "Vóór (0%)": f"{fmt_nl(s0.loc[st_nm,'Bezetting_pct'],1)}% bez · {fmt_nl(s0.loc[st_nm,'Wachten_werk_u'],1)}u wacht",
                    f"Knop ({growth_pct:+.1f}%)": f"{fmt_nl(sg.loc[st_nm,'Bezetting_pct'],1)}% bez · {fmt_nl(sg.loc[st_nm,'Wachten_werk_u'],1)}u wacht",
                    f"Grens ({g100:+.1f}%)": f"{fmt_nl(sk.loc[st_nm,'Bezetting_pct'],1)}% bez · {fmt_nl(sk.loc[st_nm,'Wachten_werk_u'],1)}u wacht",
                    "Status": "KNELPUNT" if st_nm == "Afwerking" else ("Langzaamste zaag" if st_nm == "CNC-frees" else "Speelruimte"),
                }
            )
        for vid, vlbl in [
            ("rij_ketel", "Vak · Rij ketel"),
            ("rij_afwerking", "Vak · Rij afwerking"),
            ("droogvak_lak", "Vak · Droogvak lak"),
            ("verzendzone", "Vak · Verzendzone"),
        ]:
            v0_i = sp0["vak_status_map"][vid]
            vg_i = spatial_now["vak_status_map"][vid]
            vk_i = spk["vak_status_map"][vid]
            cmp_tbl.append(
                {
                    "Onderdeel": f"{vlbl} ({v0_i['Vak_cap_m2']:.0f} m²)",
                    "Vóór (0%)": f"{fmt_nl(v0_i['Piekdag_nodig_m2'],1)} m² ({v0_i['Piek_vulling_pct']:.0f}%)",
                    f"Knop ({growth_pct:+.1f}%)": f"{fmt_nl(vg_i['Piekdag_nodig_m2'],1)} m² ({vg_i['Piek_vulling_pct']:.0f}%)",
                    f"Grens ({g100:+.1f}%)": f"{fmt_nl(vk_i['Piekdag_nodig_m2'],1)} m² ({vk_i['Piek_vulling_pct']:.0f}%)",
                    "Status": "OVERLOOP OP GANGPAD!" if vg_i["Piek_vulling_pct"] > 100 else "Past binnen vak",
                }
            )

        ui.render_clean_table(
            cmp_tbl,
            [
                ("Onderdeel", "Station / Wachtrijvak"),
                ("Vóór (0%)", "Vóór de knop (0,0%)"),
                (f"Knop ({growth_pct:+.1f}%)", f"Na de knop ({growth_pct:+.1f}%)"),
                (f"Grens ({g100:+.1f}%)", f"100% Station-grens ({g100:+.1f}%)"),
                ("Status", "Diagnose"),
            ],
        )

        c_ai, c_vrij = st.columns([5.5, 4.5], gap="large")
        with c_ai:
            st.markdown("**Verplichte AI- & Dataverantwoording (wordt afgedrukt op Pagina 5 van de Inlever-PDF)**")
            st.text_area(
                "Wat deed AI en welke fouten haalden jullie er zelf met de data uit?",
                height=185,
                key="w5_ai_note",
            )
        with c_vrij:
            st.markdown("**Conclusie & Actiepunten voor Week 6 (CEO-advies)**")
            ui.render_pull_quote(
                "1 · Knelpunt in de tijd",
                f"Afwerking (L3) zit in piekmaand {piek_periode} bij 0% groei op {fmt_nl(l3_0_bez, 1)}% en bij {growth_pct:+.1f}% op {fmt_nl(l3_now_bez, 1)}%.",
                "Om groei zonder wacht-explosie op te vangen is extra capaciteit/cross-training op L3 nodig.",
                border_color=ui.PASTEL_BLUE,
            )
            ui.render_pull_quote(
                "2 · Knelpunt in de ruimte",
                f"Op de vloer loopt {gvak_lbl} als eerste over het vak heen; de U-indeling biedt genoeg haloppervlak om vakken te vergroten.",
                "In Week 6 passen we L3-uren én vakgroottes aan om de groei winstgevend te maken.",
                border_color=ui.PASTEL_ROSE,
            )
