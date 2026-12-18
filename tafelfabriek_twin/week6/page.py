"""Streamlit UI-pagina voor Week 6 (06 W6 SOLL: Knelpunten -> Oplossingen & Plattegrond -> Verkoopkaart)."""

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Dict, List, Tuple

import streamlit as st

from shared import ui_theme as ui
from week4 import analytics as w4a, loader as w4l, views as w4v
from week4.analytics import fmt_nl, fmt_nl_signed
from week5 import layout as w5ly, loader as w5l, twin_model as w5m, views as w5v
from week6 import geo_analytics as w6g, soll_model as w6m, views as w6v


@st.cache_data
def _cached_w6_bundle() -> Tuple[w5l.Week5Dataset, w5m.TwinParameters]:
    w4_ds = w4l.load_and_clean_dataset()
    ds5 = w5l.load_week5_dataset(w4_ds=w4_ds)
    params = w5m.extract_twin_parameters(ds5)
    return ds5, params


@st.cache_data
def _cached_w6_soll(
    growth_pct: float,
    ziekte_reductie_l3_pct: float,
    cross_train_u_mnd: float,
    extra_fte_l3: float,
    zelf_teak_zagen: bool,
    teak_extra_min_per_tafel: float,
    zagerij_uitbreiden: bool,
    vooruit_plannen: bool,
    target_level_pct: float,
    parallel_l3: bool,
    use_soll_layout: bool,
    ist_items_json: str,
    soll_items_json: str,
    cache_v: str = "v8_w6_parallel_l3_lines",
) -> Dict[str, object]:
    ds5, params = _cached_w6_bundle()
    ist_items = [w5ly.FloorItem(**d) for d in json.loads(ist_items_json)]
    soll_override = [w5ly.FloorItem(**d) for d in json.loads(soll_items_json)] if soll_items_json else None
    sc = w6m.SollScenario(
        growth_pct=float(growth_pct),
        ziekte_reductie_l3_pct=float(ziekte_reductie_l3_pct),
        cross_train_u_mnd=float(cross_train_u_mnd),
        extra_fte_l3=float(extra_fte_l3),
        zelf_teak_zagen=bool(zelf_teak_zagen),
        teak_extra_min_per_tafel=float(teak_extra_min_per_tafel),
        zagerij_uitbreiden=bool(zagerij_uitbreiden),
        vooruit_plannen=bool(vooruit_plannen),
        target_level_pct=float(target_level_pct),
        parallel_l3=bool(parallel_l3),
        use_soll_layout=bool(use_soll_layout),
    )
    return w6m.evaluate_soll_scenario(
        ds5, params, sc, ist_items=ist_items, soll_items_override=soll_override
    )


@st.cache_data
def _cached_w6_geo(sales_year: str, cache_v: str = "v2_regio") -> Dict[str, object]:
    ds5, _ = _cached_w6_bundle()
    return w6g.compute_geo_sales_and_leadtime(ds5, sales_year=sales_year)


def _strip_plot_num(fig):
    """Verwijder nummer-prefixes ('1 · ', '2 · ', ...) uit plot-titels."""
    t = getattr(fig.layout.title, "text", "") or ""
    for pref in ("1 · ", "2 · ", "3 · ", "4 · "):
        t = t.replace(f"<b>{pref}", "<b>")
    fig.update_layout(title_text=t)
    return fig


def _pct_tone(pct: float) -> str:
    if pct > 110.0:
        return "danger"
    if pct >= 80.0:
        return "warn"
    return ""


def _init_w6_state() -> None:
    defaults = {
        "w6_sub_last": "1 · Knelpunten & Problemen",
        "w6_growth_pct": 10.0,
        "w6_l3_compensate": True,
        "w6_zelf_teak": True,
        "w6_teak_min": 10.0,
        "w6_zagerij_ext": False,
        "w6_vooruit": True,
        "w6_level_target": 85.0,
        "w6_parallel_l3": True,
        "w6_soll_layout": True,
        "w6_sel_item": "l0_ontschorsen",
        "w6_soll_items_l0": [asdict(it) for it in w6m.build_soll_layout_v2(include_l0=True, parallel_l3=True)],
        "w6_soll_items_nol0": [asdict(it) for it in w6m.build_soll_layout_v2(include_l0=False, parallel_l3=True)],
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def _sync_w6_sub() -> None:
    val = st.session_state.get("w6_sub_nav")
    if val is not None:
        st.session_state["w6_sub_last"] = val


def _apply_preset(preset: str) -> None:
    if preset == "IST":
        st.session_state["w6_l3_compensate"] = False
        st.session_state["w6_zelf_teak"] = False
        st.session_state["w6_zagerij_ext"] = False
        st.session_state["w6_vooruit"] = False
        st.session_state["w6_parallel_l3"] = False
        st.session_state["w6_soll_layout"] = False
    else:
        st.session_state["w6_l3_compensate"] = True
        st.session_state["w6_zelf_teak"] = True
        st.session_state["w6_teak_min"] = 10.0
        st.session_state["w6_zagerij_ext"] = False
        st.session_state["w6_vooruit"] = True
        st.session_state["w6_level_target"] = 85.0
        st.session_state["w6_parallel_l3"] = True
        st.session_state["w6_soll_layout"] = True
        st.session_state["w6_soll_items_l0"] = [asdict(it) for it in w6m.build_soll_layout_v2(include_l0=True, parallel_l3=True)]


def _get_soll_items(include_l0: bool) -> List[w5ly.FloorItem]:
    key = "w6_soll_items_l0" if include_l0 else "w6_soll_items_nol0"
    raw = st.session_state.get(key)
    if not raw:
        items = w6m.build_soll_layout_v2(include_l0=include_l0)
        st.session_state[key] = [asdict(it) for it in items]
        return items
    return [w5ly.FloorItem(**(it if isinstance(it, dict) else asdict(it))) for it in raw]


def _save_soll_items(items: List[w5ly.FloorItem], include_l0: bool) -> None:
    key = "w6_soll_items_l0" if include_l0 else "w6_soll_items_nol0"
    st.session_state[key] = [asdict(it) for it in items]


def _nudge_w6_item(dx: float, dy: float, include_l0: bool) -> None:
    sel_id = st.session_state.get("w6_sel_item", "l0_ontschorsen")
    items = _get_soll_items(include_l0)
    for it in items:
        if it.id == sel_id:
            it.x = max(0.0, min(w5ly.HALL_W - it.w, round(it.x + dx, 1)))
            it.y = max(0.0, min(w5ly.HALL_H - it.h, round(it.y + dy, 1)))
            break
    _save_soll_items(items, include_l0)


def _rotate_w6_item(include_l0: bool) -> None:
    sel_id = st.session_state.get("w6_sel_item", "l0_ontschorsen")
    items = _get_soll_items(include_l0)
    for idx, it in enumerate(items):
        if it.id == sel_id:
            items[idx] = w5ly.rotate_floor_item_90(it)
            break
    _save_soll_items(items, include_l0)


def _reset_w6_layout(include_l0: bool) -> None:
    items = w6m.build_soll_layout_v2(include_l0=include_l0)
    _save_soll_items(items, include_l0)


def _autoscale_shortages_cb(include_l0: bool, spatial_eval: Dict[str, object]) -> None:
    items = _get_soll_items(include_l0)
    scaled = w6m.apply_proportional_resize(items, spatial_eval)
    _save_soll_items(scaled, include_l0)


def render_week6_view() -> None:
    """Hoofdweergave van Tab 06 · W6 SOLL."""
    _init_w6_state()

    sub_opts = [
        "1 · Knelpunten & Problemen",
        "2 · Uitbreiding productiecapaciteit + eigen houtzagerij",
        "3 · Verkoopkaart & Levertijd (Regio)",
    ]
    if st.session_state.get("w6_sub_last") not in sub_opts:
        st.session_state["w6_sub_last"] = sub_opts[0]
    if st.session_state.get("w6_sub_nav") not in sub_opts:
        st.session_state["w6_sub_nav"] = st.session_state["w6_sub_last"]

    st.segmented_control(
        "Onderdeel Week 6 (SOLL)",
        options=sub_opts,
        label_visibility="collapsed",
        key="w6_sub_nav",
        on_change=_sync_w6_sub,
    )
    active_sub = st.session_state["w6_sub_last"]

    # ==================================================================
    # SUB-TAB 1 · KNELPUNTEN & PROBLEMEN
    # ==================================================================
    if active_sub == "1 · Knelpunten & Problemen":
        ds5_cur, params_cur = _cached_w6_bundle()
        growth_pct = 0.0
        ist_m = w5m.compute_monthly_twin_table(ds5_cur, params_cur, growth_pct=0.0, demand_source="MES_en_ERP")
        _l3_ist = ist_m[ist_m["Station"] == "Afwerking"]
        ist_p = str(_l3_ist.loc[_l3_ist["Bezetting_pct"].astype(float).idxmax(), "Periode"])
        route_i = w5m.compute_partij_route_summary(ist_m, params_cur, periode=ist_p)

        cap_w4 = w4a.compute_capaciteit_analysis(ds5_cur.w4)
        ink_w4 = w4a.compute_inkoop_analysis(ds5_cur.w4)

        st_ist = ist_m[(ist_m["Periode"] == ist_p) & (ist_m["Station"] != "Zagerij L1 (personeel totaal)")].set_index("Station")
        afw_bez_i = float(st_ist.loc["Afwerking", "Bezetting_pct"])
        afw_wacht_i = float(st_ist.loc["Afwerking", "Wachten_werk_u"])

        mh_t = ink_w4["marge_hout_maand"]
        mh_teak = mh_t[mh_t["Materiaal"] == "Teak"]
        mh_t25 = mh_teak[mh_teak["Periode"].astype(str).str.startswith("2025")]
        mh_t26 = mh_teak[mh_teak["Periode"].astype(str).str.startswith("2026")]
        teak_m25 = 100.0 * float(mh_t25["Werk_marge"].sum()) / max(1.0, float(mh_t25["Omzet"].sum()))
        teak_m26 = 100.0 * float(mh_t26["Werk_marge"].sum()) / max(1.0, float(mh_t26["Omzet"].sum()))

        ui.render_paac_header(
            f"Week 6 · Knelpunten & Problemen in de huidige fabriek (IST · {growth_pct:+.1f}% groei)",
            "Drie kernproblemen:",
            "Hieronder het feitelijke bewijs uit Week 4 en Week 5 dat de directe aanleiding vormt voor de SOLL-oplossingen op het volgende tabblad.",
            pill=f"Piekmaand IST: {ist_p}",
        )

        ui.render_stat_strip(
            [
                (
                    "Ziekte op L3 (Afwerking)",
                    "58,6% ziek (860 u/jr)",
                    "Tegenover 37% CBS industriegemiddelde · 0 u invallers op L3",
                    "",
                    "danger",
                ),
                (
                    "Teak-margedaling (2025 → 2026)",
                    f"{fmt_nl(teak_m25, 1)}% → {fmt_nl(teak_m26, 1)}%",
                    f"Daling van {fmt_nl_signed(teak_m26 - teak_m25, 1)}%-pt (halvering; Eiken & Noten blijven >31%)",
                    "",
                    "danger",
                ),
                (
                    f"Ondercapaciteit: overbezetting machines ({ist_p})",
                    f"{fmt_nl(afw_bez_i, 1)}% overbezetting L3",
                    f"Machines/lijn overbelast (>100%) → {w5v.fmt_dagen_uren(afw_wacht_i/8.0)} wachten · doorloop {w5v.fmt_dagen_uren(route_i['totaal_werkdagen'])}",
                    "",
                    _pct_tone(afw_bez_i),
                ),
            ]
        )

        # Probleemblok 1 & 3: Ziekte + Overbezetting machines
        ui.render_pull_quote(
            "Uitval & ziekte op L3 Afwerking (58,6% ziekte vs. 37% CBS) + Overbezetting machines",
            f"Waar L1 (34%), L2 (18%) en L4 (32%) onder de 37% CBS-norm blijven, is 58,6% van de afwezigheid op L3 ziekte (860 u). In piekmaand {ist_p} draaien de machines/lijn op {fmt_nl(afw_bez_i, 1)}% overbezetting ({w5v.fmt_dagen_uren(route_i['totaal_werkdagen'])} doorlooptijd).",
            "Verklaring uit de theorie: hoge werkdruk, fysieke belasting (schuren/lakken), mentale belasting en werkomgeving.",
            border_color=ui.PASTEL_ROSE,
        )
        p_c1, p_c2 = st.columns(2, gap="medium")
        with p_c1:
            f_cbs = _strip_plot_num(w4v.build_sickness_vs_vacation_ratio_plotly(cap_w4["stations"]))
            f_cbs.update_layout(height=360)
            ui.render_plotly(f_cbs, key="w6_p1_cbs")
        with p_c2:
            f_jk = _strip_plot_num(w5v.build_jaarkaart_bezetting_plotly(ist_m, growth_pct=growth_pct))
            f_jk.update_layout(height=360)
            ui.render_plotly(f_jk, key="w6_p3_jk")

        # Probleemblok 2: Teak marge-daling én eigen zagerij vs inkopen (2 plots)
        ui.render_pull_quote(
            "Teak-margesd dalen",
            "Alleen Teak halveert in marge van 23% naar 8% door een stijging van € 57 naar € 82 per plank; zelf Teak zagen (OF-2611-29) bespaart € 57,5k/jr t.o.v. inkopen.",
            "Eiken en Noten blijven vlak (>31% marge); de kans ligt dus specifiek bij eigen Teak-plankenzagerij L0.",
            border_color=ui.PASTEL_BLUE_DARK,
        )
        p_t1, p_t2 = st.columns(2, gap="medium")
        with p_t1:
            f_tm = _strip_plot_num(w4v.build_margin_by_wood_plotly(ink_w4["marge_hout_maand"]))
            f_tm.update_layout(height=340)
            ui.render_plotly(f_tm, key="w6_p2_teak_marge")
        with p_t2:
            f_to = _strip_plot_num(w4v.build_offerte_tco_plotly(ink_w4["tco_df"], focus_teak=True))
            f_to.update_layout(height=340)
            ui.render_plotly(f_to, key="w6_p2_teak_tco")

    # ==================================================================
    # SUB-TAB 2 · UITBREIDING PRODUCTIECAPACITEIT + OPSTARTEN EIGEN HOUTZAGERIJ
    # ==================================================================
    elif active_sub == "2 · Uitbreiding productiecapaciteit + eigen houtzagerij":
        raw_ist = st.session_state.get("w5_layout_items")
        if raw_ist:
            ist_dicts = [it if isinstance(it, dict) else asdict(it) for it in raw_ist]
        else:
            ist_dicts = [asdict(it) for it in w5ly.build_initial_layout_v1()]
        ist_items_json = json.dumps(ist_dicts, sort_keys=True)

        g1, g2, g3, g4 = st.columns([2.2, 4.2, 1.8, 1.8], vertical_alignment="bottom")
        with g1:
            growth_pct = float(
                st.number_input(
                    "Vraaggroei (%) · vrij invoerveld",
                    min_value=-20.0,
                    max_value=60.0,
                    step=1.0,
                    format="%.1f",
                    key="w6_growth_pct",
                )
            )
        with g2:
            st.caption("Typ hier live een groeipercentage; de oplossingen (SOLL) en IST-vergelijking rekenen direct mee.")
        with g3:
            st.button("Reset naar IST", on_click=_apply_preset, args=("IST",), width="stretch", key="w6_pre_ist")
        with g4:
            st.button("Aanbevolen SOLL", on_click=_apply_preset, args=("SOLL",), width="stretch", key="w6_pre_soll")

        with st.expander("SOLL-adviezen instellen (1. L3 Personeel · 2. Eigen L0 Plankenzagerij · 3. Vooruit plannen & Ruimte)", expanded=False):
            p1, p2, p3, p4 = st.columns(4, gap="medium")
            with p1:
                st.markdown("**1 · Personeel & Ziekte (L3)**")
                st.toggle("L3-personeel aanvullen (+1,0 FTE via 1/(1−u))", key="w6_l3_compensate")
                st.caption(
                    "Vast berekend: 20,0% afwezigheid op L3 vraagt +25,0% capaciteit (+1,0 FTE). "
                    "Advies: medewerkersonderzoek op L3."
                )
            with p2:
                st.markdown("**2 · Eigen Plankenzagerij (`L0`)**")
                st.toggle("Eigen afdeling L0 (zelf Teak zagen · W4 OF-2611-29)", key="w6_zelf_teak")
                st.number_input("Extra op-maat min / Teak-tafel (L1)", min_value=0.0, max_value=40.0, step=2.0, key="w6_teak_min")
                st.toggle("L1 Zagerij uitbreiden (+50%)", key="w6_zagerij_ext")
                st.caption("Vaste & afschrijvingskosten uit W4 OF-2611-29 (€ 87.300/jr bij 3.200 planken) schalen automatisch mee met groei.")
            with p3:
                st.markdown("**3 · Vooruit plannen (Leveling)**")
                st.toggle("Vooruit produceren voor piek", key="w6_vooruit")
                st.slider("Piek-plafond L3 (%)", 70.0, 100.0, step=5.0, format="%.0f%%", key="w6_level_target")
            with p4:
                st.markdown("**4 · Ruimte & Parallelle L3**")
                st.toggle("Parallelle Schuur- & Lakstraat (L3 · m=2)", key="w6_parallel_l3")
                st.toggle("Gebruik SOLL-plattegrond (incl. L0)", key="w6_soll_layout")
                st.caption("Plankmaat L0: 200 × 20 × 26 cm · Parallelle L3 verlaagt wachtrij met Sakasegawa (m=2).")

        ziekte_red = 0.0
        cross_u = 0.0
        extra_fte = 1.0 if bool(st.session_state["w6_l3_compensate"]) else 0.0
        zelf_teak = bool(st.session_state["w6_zelf_teak"])
        teak_min = float(st.session_state["w6_teak_min"])
        zag_ext = bool(st.session_state["w6_zagerij_ext"])
        vooruit = bool(st.session_state["w6_vooruit"])
        lvl_target = float(st.session_state["w6_level_target"])
        parallel_l3 = bool(st.session_state["w6_parallel_l3"])
        use_soll_ly = bool(st.session_state["w6_soll_layout"])

        soll_items_cur = _get_soll_items(include_l0=zelf_teak) if use_soll_ly else [w5ly.FloorItem(**d) for d in ist_dicts]
        if use_soll_ly:
            # Synchroniseer schuurstraat_2 / lakstraat_2 met toggle
            has_p2 = any(it.id == "schuurstraat_2" for it in soll_items_cur)
            if parallel_l3 and not has_p2:
                soll_items_cur.extend(
                    [
                        w5ly.FloorItem("schuurstraat_2", "Schuurstraat 2 (parallel)", "machine", 48.0, 9.0, 12.0, 4.0, "RL"),
                        w5ly.FloorItem("lakstraat_2", "Lakstraat 2 (parallel)", "machine", 34.0, 9.0, 12.0, 4.0, "RL"),
                    ]
                )
            elif not parallel_l3 and has_p2:
                soll_items_cur = [it for it in soll_items_cur if it.id not in ("schuurstraat_2", "lakstraat_2")]
        soll_items_json = json.dumps([asdict(it) for it in soll_items_cur], sort_keys=True)

        sc = w6m.SollScenario(
            growth_pct=growth_pct,
            ziekte_reductie_l3_pct=ziekte_red,
            cross_train_u_mnd=cross_u,
            extra_fte_l3=extra_fte,
            zelf_teak_zagen=zelf_teak,
            teak_extra_min_per_tafel=teak_min,
            zagerij_uitbreiden=zag_ext,
            vooruit_plannen=vooruit,
            target_level_pct=lvl_target,
            parallel_l3=parallel_l3,
            use_soll_layout=use_soll_ly,
        )
        res = _cached_w6_soll(
            growth_pct,
            ziekte_red,
            cross_u,
            extra_fte,
            zelf_teak,
            teak_min,
            zag_ext,
            vooruit,
            lvl_target,
            parallel_l3,
            use_soll_ly,
            ist_items_json,
            soll_items_json,
        )
        ist_m = res["ist_monthly"]
        soll_m = res["soll_monthly"]
        ist_p = res["ist_piek_periode"]
        soll_p = res["soll_piek_periode"]

        st_soll = soll_m[(soll_m["Periode"] == soll_p) & (soll_m["Station"] != "Zagerij L1 (personeel totaal)")].set_index("Station")
        st_ist = ist_m[(ist_m["Periode"] == ist_p) & (ist_m["Station"] != "Zagerij L1 (personeel totaal)")].set_index("Station")
        afw_bez_s = float(st_soll.loc["Afwerking", "Bezetting_pct"])
        afw_bez_i = float(st_ist.loc["Afwerking", "Bezetting_pct"])
        afw_ben = float(st_soll.loc["Afwerking", "Benodigd_u"])
        afw_bes = float(st_soll.loc["Afwerking", "Beschikbaar_u"])
        afw_ing = float(st_soll.loc["Afwerking", "Ingeroosterd_u"])
        afw_wacht = float(st_soll.loc["Afwerking", "Wachten_werk_u"])
        oee_soll = (afw_bes / afw_ing * 100.0) if afw_ing > 0 else 0.0
        route_s = res["soll_route_piek"]
        route_i = res["ist_route_piek"]

        sp_soll = res["soll_spatial"]
        vak_df = sp_soll["vak_df"]
        tot_nodig_m2 = float(vak_df["Piekdag_nodig_m2"].sum())
        tot_cap_m2 = float(vak_df["Vak_cap_m2"].sum())
        tot_pct = 100.0 * tot_nodig_m2 / max(1.0, tot_cap_m2)
        ruimte_diff_m2 = tot_nodig_m2 - tot_cap_m2

        ui.render_paac_header(
            "Oplossingen (SOLL) · Uitbreiding productiecapaciteit + opstarten eigen houtzagerij",
            f"L3 daalt van {fmt_nl(afw_bez_i, 1)}% naar {fmt_nl(afw_bez_s, 1)}% · Eigen L0 Plankenzagerij ({res['l0_m2']:.0f} m², gearceerd) geeft {fmt_nl_signed(res['netto_marge_delta_jr']/1000, 1)}k/jr netto margewinst",
            "Inclusief: 1) +1,0 FTE op L3 (via 1/(1−u)) + vooruit plannen + MTO, 2) Gearceerde L0 Plankenzagerij (W4 OF-2611-29 · plank 200×20×26), 3) Opzet 3-uitbreiding met handmatige B×H & +tekort%-schaling.",
            pill=f"Marge: {fmt_nl(res['ist_marge_pct'],1)}% → {fmt_nl(res['soll_marge_pct'],1)}%",
        )

        # Rij 1: Capaciteit, Marge & Doorlooptijd
        ui.render_stat_strip(
            [
                (
                    f"Knelpunt L3 (IST {ist_p} → SOLL {soll_p})",
                    f"{fmt_nl(afw_bez_i, 1)}% → {fmt_nl(afw_bez_s, 1)}%",
                    f"OEE L3: {fmt_nl(oee_soll, 1)}% · {fmt_nl(afw_ben,0)} / {fmt_nl(afw_bes,0)} u (+{extra_fte:.1f} FTE)",
                    "",
                    _pct_tone(afw_bez_s),
                ),
                (
                    "Teak inkoopvoordeel L0 (W4 OF-2611-29)",
                    f"+€ {fmt_nl(res['teak_besparing_jr']/1000, 1)}k / jr",
                    f"{fmt_nl(res['teak_planken_now'],0)} pl. · plank €{fmt_nl(res['l0_plankkosten_jr']/1000,1)}k + vaste/afschr. €{fmt_nl(res['l0_vaste_afschr_jr']/1000,1)}k",
                ),
                (
                    "Extra personeelskosten (L3 + L1)",
                    f"−€ {fmt_nl(res['extra_personeelskosten_jaar']/1000, 1)}k / jr",
                    f"L3: +{extra_fte:.1f} FTE (€{fmt_nl(res['l3_wg_fte_eur'],0)}/mnd · vaste/afschr. L0 in OF-2611-29)",
                ),
                (
                    "Netto marge-effect SOLL",
                    f"{fmt_nl_signed(res['netto_marge_delta_jr']/1000, 1)}k / jr",
                    f"Marge: {fmt_nl(res['ist_marge_pct'], 1)}% → {fmt_nl(res['soll_marge_pct'], 1)}% (Teak L0 − extra loon)",
                    "",
                    "danger" if res["netto_marge_delta_jr"] < 0 else "",
                ),
                (
                    f"Partij-doorlooptijd (IST → SOLL {soll_p})",
                    w5v.fmt_dagen_uren(route_s["totaal_werkdagen"]),
                    f"IST {w5v.fmt_dagen_uren(route_i['totaal_werkdagen'])} · L3 wacht: {fmt_nl(res['l3_wacht_1baan_u'], 1)}u (1 baan) → {fmt_nl(afw_wacht, 1)}u ({'2 parallel' if parallel_l3 else '1 baan'})",
                ),
            ]
        )

        # Rij 2: Ruimte & Route KPI's
        ui.render_stat_strip(
            [
                (
                    "Afgelegde route (SOLL vs IST)",
                    f"{sp_soll['tot_partij_meters']:.0f} m (IST {res['ist_spatial']['tot_partij_meters']:.0f} m)",
                    f"{sp_soll['n_rollerbanen']} rollerbanen (≤ 3 m) · L0 = {res['l0_m2']:.0f} m² (1,5× L1)",
                ),
                (
                    f"Totaal benodigde wachtruimte ({ist_p})",
                    f"{fmt_nl(tot_nodig_m2, 1)} m² nodig",
                    f"{fmt_nl(tot_cap_m2, 0)} m² nu ingetekend ({tot_pct:.0f}%)",
                    "",
                    _pct_tone(tot_pct),
                ),
                (
                    f"Toename in ruimte nodig ({ist_p})",
                    f"{fmt_nl_signed(ruimte_diff_m2, 1)} m²",
                    f"Nodig ({fmt_nl(tot_nodig_m2, 1)} m²) − ingetekend ({fmt_nl(tot_cap_m2, 0)} m²)",
                    "",
                    _pct_tone(tot_pct),
                ),
            ]
        )

        # Rij 3: Compact alle vakken (80-110% oranje, >110% rood)
        ui.render_stat_strip(
            [
                (
                    f"{r['Vak']} ({ist_p})",
                    f"{fmt_nl(r['Piekdag_nodig_m2'], 1)} m² nodig",
                    f"{fmt_nl(r['Vak_cap_m2'], 0)} m² ({float(r['Piek_vulling_pct']):.0f}%)",
                    "",
                    _pct_tone(float(r["Piek_vulling_pct"])),
                )
                for _, r in vak_df.iterrows()
            ],
            compact=True,
        )

        if res["soll_layout_warnings"]:
            for w_msg in res["soll_layout_warnings"]:
                ui.render_pull_quote("Ruimtelijke overlap / waarschuwing", w_msg, "Pas positie of breedte/hoogte rechts aan.", border_color=ui.CRIMSON)

        # Interactieve SOLL-Plattegrond uitbreiding + handmatige B × H bewerking
        pending_w6_pick = st.session_state.pop("w6_pending_sel_item", None)
        if pending_w6_pick:
            st.session_state["w6_sel_item"] = pending_w6_pick

        soll_items = res["soll_items"]
        item_labels = {it.id: f"{'[L0]' if it.id.startswith('l0_') else ('[Machine]' if it.kind == 'machine' else '[Vak]')} {it.naam}" for it in soll_items}
        if st.session_state.get("w6_sel_item") not in item_labels:
            st.session_state["w6_sel_item"] = list(item_labels.keys())[0]

        ed_left, ed_right = st.columns([7.0, 3.0], gap="medium")
        with ed_right:
            st.markdown("**Schuif & Pas Afmetingen (B × H) aan**")
            sel_id = st.selectbox(
                "Kies afdeling, machine of wachtrijvak",
                options=list(item_labels.keys()),
                format_func=lambda k: item_labels[k],
                key="w6_sel_item",
            )
            sel_idx = next(i for i, it in enumerate(soll_items) if it.id == sel_id)
            sel_it = soll_items[sel_idx]

            nb1, nb2, nb3, nb4, nb5 = st.columns(5)
            nb1.button("←", on_click=_nudge_w6_item, args=(-1.0, 0.0, zelf_teak), width="stretch", key="w6_nl")
            nb2.button("→", on_click=_nudge_w6_item, args=(1.0, 0.0, zelf_teak), width="stretch", key="w6_nr")
            nb3.button("↓", on_click=_nudge_w6_item, args=(0.0, -1.0, zelf_teak), width="stretch", key="w6_nd")
            nb4.button("↑", on_click=_nudge_w6_item, args=(0.0, 1.0, zelf_teak), width="stretch", key="w6_nu")
            nb5.button("↻", on_click=_rotate_w6_item, args=(zelf_teak,), width="stretch", key="w6_rot", help="Draai 90°")

            cx1, cx2 = st.columns(2)
            new_x = cx1.number_input("X linksonder (m)", min_value=0.0, max_value=float(w5ly.HALL_W - sel_it.w), value=float(sel_it.x), step=1.0, key=f"w6_x_{sel_id}_{sel_it.x}_{sel_it.w}")
            new_y = cx2.number_input("Y linksonder (m)", min_value=0.0, max_value=float(w5ly.HALL_H - sel_it.h), value=float(sel_it.y), step=1.0, key=f"w6_y_{sel_id}_{sel_it.y}_{sel_it.h}")

            cw1, cw2 = st.columns(2)
            new_w = cw1.number_input("Breedte (m)", min_value=1.0, max_value=40.0, value=float(sel_it.w), step=1.0, key=f"w6_w_{sel_id}_{sel_it.w}")
            new_h = cw2.number_input("Hoogte (m)", min_value=1.0, max_value=30.0, value=float(sel_it.h), step=1.0, key=f"w6_h_{sel_id}_{sel_it.h}")
            st.caption(f"Huidige afmeting: **{sel_it.w:.0f} × {sel_it.h:.0f} m = {sel_it.w * sel_it.h:.0f} m²**")

            or_keys = list(w5ly.ORIENTATION_LABELS.keys())
            new_orient = st.selectbox(
                "Oriëntatie (IN -> UIT / Deur)",
                options=or_keys,
                index=or_keys.index(sel_it.orient) if sel_it.orient in or_keys else 0,
                format_func=lambda k: w5ly.ORIENTATION_LABELS[k],
                key=f"w6_or_{sel_id}_{sel_it.orient}",
            )

            changed = False
            if new_orient != sel_it.orient:
                sel_it = w5ly.apply_machine_orientation(sel_it, new_orient)
                changed = True
            if abs(new_w - sel_it.w) > 1e-4 or abs(new_h - sel_it.h) > 1e-4:
                sel_it.w = float(new_w)
                sel_it.h = float(new_h)
                changed = True
            if abs(new_x - sel_it.x) > 1e-4 or abs(new_y - sel_it.y) > 1e-4:
                sel_it.x = float(new_x)
                sel_it.y = float(new_y)
                changed = True
            if changed:
                sel_it.x = min(sel_it.x, w5ly.HALL_W - sel_it.w)
                sel_it.y = min(sel_it.y, w5ly.HALL_H - sel_it.h)
                soll_items[sel_idx] = sel_it
                _save_soll_items(soll_items, include_l0=zelf_teak)
                st.rerun()

            st.button(
                "Schaal te krappe vakken op (+tekort%)",
                on_click=_autoscale_shortages_cb,
                args=(zelf_teak, sp_soll),
                width="stretch",
                key="w6_autoscale_btn",
                help="Vergroot elk te krap vak automatisch met het exact berekende tekort-% (+5% marge).",
            )
            st.button(
                "Herstel SOLL-opstelling",
                on_click=_reset_w6_layout,
                args=(zelf_teak,),
                width="stretch",
                key="w6_reset_ly_btn",
            )

        with ed_left:
            st.caption("Klik op een onderdeel om rechts direct positie & B×H aan te passen · **Groen gearceerd (Teak)**: Laaddock → L0.1..L0.4 → Houtopslag · **Oranje (Eiken/Noten)**: Laaddock → Houtopslag")
            fig_fp = w5ly.build_floorplan_plotly(
                soll_items,
                sp_soll,
                show_route=True,
                show_sheet_split=True,
                selected_item_id=sel_id,
            )
            ev_fp = st.plotly_chart(fig_fp, key="w6_fp_plotly", on_select="rerun", selection_mode="points", width="stretch")
            try:
                pts = ev_fp.selection.points if hasattr(ev_fp, "selection") else ev_fp.get("selection", {}).get("points", [])
                if pts:
                    cd = pts[0].get("customdata") if isinstance(pts[0], dict) else getattr(pts[0], "customdata", None)
                    picked_id = cd[0] if isinstance(cd, (list, tuple)) and cd else cd
                    if picked_id in item_labels and picked_id != sel_id:
                        st.session_state["w6_pending_sel_item"] = picked_id
                        st.rerun()
            except Exception:
                pass

        # Bijbehorende SOLL-plots: Jaarkaart + Doorlooptijd, IST vs SOLL L3/Stations, Vakken + Vergrotingstabel
        ctrl1, ctrl2 = st.columns([5.6, 4.4], gap="medium", vertical_alignment="bottom")
        with ctrl2:
            use_log_w6 = st.toggle("Logaritmische schaal (y-as)", value=True, key="w6_rt_log_scale")

        c1, c2 = st.columns([5.6, 4.4], gap="medium")
        with c1:
            ui.render_plotly(w6v.build_soll_jaarkaart_plotly(soll_m, growth_pct=growth_pct), key="w6_jk_plot")
        with c2:
            fig_rt = w5v.build_route_leadtime_plotly(route_s, log_scale=use_log_w6)
            if use_log_w6:
                fig_rt.update_yaxes(type="log", dtick=1, minor=dict(ticks="", showgrid=False), title_text="Werkdagen in proces (log-schaal)")
            ui.render_plotly(fig_rt, key="w6_rt_plot")

        c3, c4 = st.columns(2, gap="medium")
        with c3:
            ui.render_plotly(w6v.build_ist_vs_soll_l3_plotly(ist_m, soll_m, growth_pct), key="w6_l3_plot")
        with c4:
            ui.render_plotly(w6v.build_ist_vs_soll_stations_plotly(ist_m, soll_m, ist_p, soll_p), key="w6_st_plot")

        c_bot1, c_bot2 = st.columns([5.6, 4.4], gap="medium")
        with c_bot1:
            ui.render_plotly(w5v.build_vak_capacity_plotly(vak_df, growth_pct=growth_pct), key="w6_vak_hist")
        with c_bot2:
            st.markdown("**Vergrotingsberekening per wachtrijvak (% tekort → doelgrootte)**")
            sdf = res["shortage_df"]
            ui.render_clean_table(
                [
                    {
                        "Vak": str(r["Vak"]),
                        "Huidig": f"{r['Huidig_m2']:.0f} m²",
                        "Nodig": f"{fmt_nl(r['Nodig_m2'], 1)} m²",
                        "Tekort_pct": f"+{fmt_nl(r['Vergroten_pct'], 0)}%" if r["Vergroten_pct"] > 0 else "0% (past)",
                        "Doel": f"{r['Doel_m2']:.0f} m²",
                    }
                    for _, r in sdf.iterrows()
                ],
                [
                    ("Vak", "Vak / Processtap"),
                    ("Huidig", "Ingetekend"),
                    ("Nodig", "Piek nodig"),
                    ("Tekort_pct", "Tekort % groter"),
                    ("Doel", "Doelmaat"),
                ],
            )

        with st.expander("SOLL-Flowchart (incl. gearceerde L0 Plankenzagerij · plank 200×20×26)", expanded=False):
            st.markdown(w6v.build_soll_flowchart_svg(res, sc), unsafe_allow_html=True)

    # ==================================================================
    # SUB-TAB 3 · VERKOOPKAART & LEVERTIJD (REGIO · BEWAARD VOOR LATER)
    # ==================================================================
    else:
        ui.render_paac_header(
            "Week 6 · Verkoopkaart & Levertijd-causaliteit (Europa · Binnenland vs. Buitenland)",
            "Nederland is grootste afzetmarkt (€ 964k / 2.235 tafels); exportorders lopen vertraging op door én voorraadtekort én vrachtwagenfrequentie",
            "Interactieve kaart op basis van Week 4 verkoop + klanten (9 Europese landen, incl. Zwitserland in DACH) gecombineerd met Week 5 MES klantorders.",
            pill="Binnenland vs. Export",
        )

        f1, f2, f3 = st.columns([3.0, 3.5, 3.5], vertical_alignment="bottom")
        with f1:
            sales_yr = st.selectbox(
                "Verkoopperiode (Week 4 omzet & aantallen)",
                options=["Alle jaren (2025–2026)", "Alleen 2026", "Alleen 2025"],
                key="w6_geo_year",
            )
        with f2:
            metric_opts = {
                "Omzet_EUR": "Omzet (€)",
                "Marge_EUR": "Werkelijke marge (€)",
                "Marge_pct": "Marge (%)",
                "Tafels_verkocht": "Aantal verkochte tafels",
                "Te_laat_pct": "% Klantorders te laat (> 5 werkdgn)",
                "Gem_verzend_na_vrd_d": "Verzendtijd na pick (Uit_voorraad → Geleverd)",
            }
            sel_metric = st.selectbox(
                "Kleur & waarde op Europakaart",
                options=list(metric_opts.keys()),
                format_func=lambda k: metric_opts[k],
                key="w6_geo_metric",
            )
        with f3:
            reg_opts = ["Alle regio's", "Nederland", "DACH", "Benelux", "Noord-Europa", "Zuid-Europa"]
            sel_regio = st.selectbox("Filter op regio", options=reg_opts, key="w6_geo_regio")

        geo = _cached_w6_geo(sales_yr, cache_v="v2_regio")
        cdf_all = geo["country_df"]
        cdf = cdf_all if sel_regio == "Alle regio's" else cdf_all[cdf_all["Regio"] == sel_regio].copy()
        regio_df = geo["regio_df"]
        caus = geo["causality_df"]

        tot_omzet = float(cdf["Omzet_EUR"].sum())
        tot_marge = float(cdf["Marge_EUR"].sum())
        tot_marge_pct = (100.0 * tot_marge / tot_omzet) if tot_omzet > 0 else 0.0
        tot_tafels = float(cdf["Tafels_verkocht"].sum())
        top_land = cdf.sort_values("Omzet_EUR", ascending=False).iloc[0]

        def _get_caus(scope_lbl: str, direct: bool) -> Tuple[float, float]:
            sub = caus[(caus["Scope"] == scope_lbl) & (caus["Direct_voorraad"] == direct)]
            if sub.empty:
                return 0.0, 0.0
            return float(sub["Te_laat_pct"].iloc[0]), float(sub["Verzend_na_voorraad_d"].iloc[0])

        nl_dir_late, nl_dir_ship = _get_caus("Binnenland (NL)", True)
        exp_dir_late, exp_dir_ship = _get_caus("Buitenland (Export)", True)
        nl_wait_late, _ = _get_caus("Binnenland (NL)", False)
        exp_wait_late, _ = _get_caus("Buitenland (Export)", False)

        ui.render_stat_strip(
            [
                (
                    f"Omzet ({sel_regio})",
                    f"€ {fmt_nl(tot_omzet / 1000.0, 0)}k",
                    f"{fmt_nl(tot_tafels, 0)} tafels · Top: {top_land['Land']} (€ {fmt_nl(top_land['Omzet_EUR']/1000.0, 0)}k)",
                ),
                (
                    f"Werkelijke Marge ({sel_regio})",
                    f"€ {fmt_nl(tot_marge / 1000.0, 0)}k ({fmt_nl(tot_marge_pct, 1)}%)",
                    "Na actuele plankkosten (incl. Teak +42%) & bewerking",
                ),
                (
                    "Direct uit voorraad: NL vs. Export",
                    f"{fmt_nl(nl_dir_late, 1)}% vs. {fmt_nl(exp_dir_late, 1)}% te laat",
                    f"Verzenden na pick: NL {fmt_nl(nl_dir_ship, 1)} d vs. Export {fmt_nl(exp_dir_ship, 1)} d",
                ),
                (
                    "Niet op voorraad: NL vs. Export",
                    f"{fmt_nl(nl_wait_late, 1)}% vs. {fmt_nl(exp_wait_late, 1)}% te laat",
                    "Fabriekswachttijd trekt beide regio's onderuit",
                ),
            ]
        )

        ui.render_section_head(
            "Omzet, Marge & Levertijd per Regio",
            "Overzicht per afzetregio (DACH = Duitsland, Oostenrijk & Zwitserland · Zwitserland heeft 0 klanten in Groep 19)",
        )
        ui.render_stat_strip(
            [
                (
                    f"Regio · {r['Regio']}",
                    f"€ {fmt_nl(r['Omzet_EUR']/1000.0, 0)}k ({fmt_nl(r['Marge_pct'], 1)}% marge)",
                    f"Marge € {fmt_nl(r['Marge_EUR']/1000.0, 0)}k · {fmt_nl(r['Tafels_verkocht'], 0)} tafels · Levertijd {fmt_nl(r['Gem_totale_doorloop_d'], 1)} d ({fmt_nl(r['Te_laat_pct'], 0)}% te laat)",
                )
                for _, r in regio_df.iterrows()
            ],
            compact=True,
        )

        m1, m2 = st.columns([5.3, 4.7], gap="medium")
        with m1:
            ui.render_plotly(w6v.build_europe_sales_map_plotly(cdf, metric_col=sel_metric), key="w6_map_plot")
        with m2:
            ui.render_plotly(w6v.build_leadtime_split_plotly(cdf), key="w6_lt_plot")

        ui.render_plotly(w6v.build_causality_matrix_plotly(caus), key="w6_caus_plot")

        t1, t2 = st.columns([6.8, 3.2], gap="medium")
        with t1:
            st.markdown("**Omzet, Marge, Voorraadstatus & Levertijd per Land**")
            ui.render_clean_table(
                [
                    {
                        "Land": str(r["Land"]),
                        "Regio": str(r["Regio"]),
                        "Omzet": f"€ {fmt_nl(r['Omzet_EUR'], 0)}",
                        "Marge": f"€ {fmt_nl(r['Marge_EUR'], 0)} ({fmt_nl(r['Marge_pct'], 1)}%)",
                        "Tafels": fmt_nl(r["Tafels_verkocht"], 0),
                        "Wacht_vrd": f"{fmt_nl(r['Gem_wacht_voorraad_d'], 1)} d",
                        "Verzend": f"{fmt_nl(r['Gem_verzend_na_vrd_d'], 1)} d",
                        "Doorloop": f"{fmt_nl(r['Gem_totale_doorloop_d'], 1)} d",
                        "Te_laat": f"{fmt_nl(r['Te_laat_pct'], 1)}%" if int(r["Orders_MES"]) > 0 else "0 orders",
                    }
                    for _, r in cdf.iterrows()
                ],
                [
                    ("Land", "Land"),
                    ("Regio", "Regio"),
                    ("Omzet", "Omzet"),
                    ("Marge", "Marge (€ / %)"),
                    ("Tafels", "Tafels"),
                    ("Wacht_vrd", "Besteld → Uit_vrd"),
                    ("Verzend", "Uit_vrd → Geleverd"),
                    ("Doorloop", "Tot. levertijd"),
                    ("Te_laat", "% Te laat"),
                ],
            )
        with t2:
            st.markdown("**Vrachtwagen-vertrek per route (`vrachtwagens.csv`)**")
            ui.render_clean_table(
                [
                    {
                        "Route": str(r["Route"]),
                        "Ritten": str(int(r["Ritten"])),
                        "Tafels": str(int(r["Tafels"])),
                        "Laadvloer": f"{fmt_nl(r['Gem_laadvloer_m2'], 1)} / 40 m²",
                    }
                    for _, r in geo["vrachtwagens_df"].iterrows()
                ],
                [
                    ("Route", "Route"),
                    ("Ritten", "Ritten"),
                    ("Tafels", "Tafels"),
                    ("Laadvloer", "Gem. vulling"),
                ],
            )
