"""Streamlit UI-pagina voor Week 6: CEO Advies (IST vs. SOLL) & Verkoop-/Levertijdkaart."""

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Dict, List, Tuple

import streamlit as st
import streamlit.components.v1 as components

from shared import ui_theme as ui
from week4 import loader as w4l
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
    use_soll_layout: bool,
    ist_items_json: str,
    cache_v: str = "v2_soll_costs",
) -> Dict[str, object]:
    ds5, params = _cached_w6_bundle()
    ist_items = [w5ly.FloorItem(**d) for d in json.loads(ist_items_json)]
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
        use_soll_layout=bool(use_soll_layout),
    )
    return w6m.evaluate_soll_scenario(ds5, params, sc, ist_items=ist_items)


@st.cache_data
def _cached_w6_geo(sales_year: str, cache_v: str = "v2_regio") -> Dict[str, object]:
    ds5, _ = _cached_w6_bundle()
    return w6g.compute_geo_sales_and_leadtime(ds5, sales_year=sales_year)


def _init_w6_state() -> None:
    defaults = {
        "w6_sub_last": "1 · SOLL-Twin & Adviezen (IST vs. SOLL)",
        "w6_growth_pct": 10.0,
        "w6_ziekte_red": 50.0,
        "w6_cross_u": 48.0,
        "w6_extra_fte": 0.0,
        "w6_zelf_teak": True,
        "w6_teak_min": 10.0,
        "w6_zagerij_ext": False,
        "w6_vooruit": True,
        "w6_level_target": 85.0,
        "w6_soll_layout": True,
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
        st.session_state["w6_ziekte_red"] = 0.0
        st.session_state["w6_cross_u"] = 0.0
        st.session_state["w6_extra_fte"] = 0.0
        st.session_state["w6_zelf_teak"] = False
        st.session_state["w6_zagerij_ext"] = False
        st.session_state["w6_vooruit"] = False
        st.session_state["w6_soll_layout"] = False
    else:  # SOLL aanbevolen
        st.session_state["w6_ziekte_red"] = 50.0
        st.session_state["w6_cross_u"] = 48.0
        st.session_state["w6_extra_fte"] = 0.0
        st.session_state["w6_zelf_teak"] = True
        st.session_state["w6_teak_min"] = 10.0
        st.session_state["w6_zagerij_ext"] = False
        st.session_state["w6_vooruit"] = True
        st.session_state["w6_level_target"] = 85.0
        st.session_state["w6_soll_layout"] = True


def render_week6_view() -> None:
    """Hoofdweergave van Tab 06 · CEO Advies (W6)."""
    _init_w6_state()
    ds5, params = _cached_w6_bundle()

    # Sub-navigatie binnen Week 6 (SOLL-twin vs. apart tabblad Verkoopkaart & Levertijd)
    sub_opts = [
        "1 · SOLL-Twin & Adviezen (IST vs. SOLL)",
        "2 · Verkoopkaart & Levertijd (Regio)",
    ]
    if st.session_state.get("w6_sub_last") not in sub_opts:
        st.session_state["w6_sub_last"] = sub_opts[0]
    if st.session_state.get("w6_sub_nav") not in sub_opts:
        st.session_state["w6_sub_nav"] = st.session_state["w6_sub_last"]

    st.segmented_control(
        "Onderdeel Week 6",
        options=sub_opts,
        label_visibility="collapsed",
        key="w6_sub_nav",
        on_change=_sync_w6_sub,
    )
    active_sub = st.session_state["w6_sub_last"]

    # ==================================================================
    # SUB-TAB 1 · SOLL-TWIN & ADVIEZEN (IST VS. SOLL)
    # ==================================================================
    if active_sub == "1 · SOLL-Twin & Adviezen (IST vs. SOLL)":
        # Gebruik opgeslagen Week 5-plattegrond als IST (dict-lijst of FloorItem-lijst) of Startopstelling v1
        raw_ist = st.session_state.get("w5_layout_items")
        if raw_ist:
            ist_dicts = [it if isinstance(it, dict) else asdict(it) for it in raw_ist]
        else:
            ist_dicts = [asdict(it) for it in w5ly.build_initial_layout_v1()]
        ist_items_json = json.dumps(ist_dicts, sort_keys=True)

        ui.render_paac_header(
            "Week 6 · CEO Advies: Operationele Doorrekening van de SOLL-Twin (IST vs. SOLL)",
            "Ziekte-uitval op L3 aanpakken + Vooruit plannen + Eigen Teak-zagerij + SOLL-plattegrond met rollerbanen",
            "Live invoerpercentage voor vraaggroei + operationele scenario-knoppen (zonder financiële aannames) voor de 7-minuten presentatie & Q&A.",
            pill="Operationeel SOLL-advies",
        )

        # Bovenste live groeiknop + snelkeuze IST vs SOLL
        g1, g2, g3, g4 = st.columns([2.4, 3.6, 2.0, 2.0], vertical_alignment="bottom")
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
            st.caption(
                "Tip voor Q&A: typ hier elk gewenst groeipercentage (bijv. 0%, 10%, 20%, 30%) en zie direct of L3, Zagerij (L1) en vloervakken standhouden."
            )
        with g3:
            st.button("Reset naar IST (0 ingrepen)", on_click=_apply_preset, args=("IST",), width="stretch", key="w6_pre_ist")
        with g4:
            st.button("Zet aanbevolen SOLL aan", on_click=_apply_preset, args=("SOLL",), width="stretch", key="w6_pre_soll")

        # 4 Advies-blokken (live SOLL-knoppen)
        p1, p2, p3, p4 = st.columns(4, gap="medium")
        with p1:
            st.markdown("**1 · Ziekte & Mensen (Afwerking L3)**")
            ziekte_red = float(
                st.slider("Ziektereductie L3 (%)", 0.0, 100.0, step=10.0, format="%.0f%%", key="w6_ziekte_red")
            )
            cross_u = float(
                st.number_input("Cross-training naar L3 (u/mnd)", min_value=0.0, max_value=200.0, step=8.0, key="w6_cross_u")
            )
            extra_fte = float(
                st.number_input("Extra FTE op L3 (vast)", min_value=0.0, max_value=4.0, step=0.5, key="w6_extra_fte")
            )
        with p2:
            st.markdown("**2 · Eigen Teak-zagerij (`L1`)**")
            zelf_teak = st.toggle("Zelf Teak zagen (OF-2611-29)", key="w6_zelf_teak")
            teak_min = float(
                st.number_input("Extra zaagminuten / Teak-tafel", min_value=0.0, max_value=40.0, step=2.0, key="w6_teak_min")
            )
            zag_ext = st.toggle("Zagerij uitbreiden (+50% cap.)", key="w6_zagerij_ext")
        with p3:
            st.markdown("**3 · Vooruit Plannen (Leveling)**")
            vooruit = st.toggle("Vooruit produceren voor piek", key="w6_vooruit")
            lvl_target = float(
                st.slider("Piek-plafond L3 (%)", 70.0, 100.0, step=5.0, format="%.0f%%", key="w6_level_target")
            )
            st.caption("Verschuift productie > grens naar dalmaanden (< grens) en toont m² opslag.")
        with p4:
            st.markdown("**4 · Ruimte & Rollerbanen (Opzet 3)**")
            use_soll_ly = st.toggle("SOLL-plattegrond (rollerbanen ≤3 m)", key="w6_soll_layout")
            st.caption("Activeert 7 rollerbanen (0 in IST) en schaalt krappe wachtrijvakken op.")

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
            use_soll_ly,
            ist_items_json,
        )

        ist_m = res["ist_monthly"]
        soll_m = res["soll_monthly"]
        ist_p = res["ist_piek_periode"]
        soll_p = res["soll_piek_periode"]

        ist_l3_piek = float(ist_m[(ist_m["Periode"] == ist_p) & (ist_m["Station"] == "Afwerking")]["Bezetting_pct"].iloc[0])
        soll_l3_piek = float(soll_m[(soll_m["Periode"] == soll_p) & (soll_m["Station"] == "Afwerking")]["Bezetting_pct"].iloc[0])

        zag_st = ["Afkortzaag", "Formaatzaag", "CNC-frees"]
        ist_zag_max = float(ist_m[ist_m["Station"].isin(zag_st)]["Bezetting_pct"].max())
        soll_zag_max = float(soll_m[soll_m["Station"].isin(zag_st)]["Bezetting_pct"].max())

        ist_lt = float(res["ist_route_piek"]["totaal_werkdagen"])
        soll_lt = float(res["soll_route_piek"]["totaal_werkdagen"])

        ist_volste = res["ist_spatial"]["vak_df"].sort_values("Piek_vulling_pct", ascending=False).iloc[0]
        soll_volste = res["soll_spatial"]["vak_df"].sort_values("Piek_vulling_pct", ascending=False).iloc[0]

        ui.render_stat_strip(
            [
                (
                    f"Knelpunt L3 (IST {ist_p} → SOLL {soll_p})",
                    f"{fmt_nl(ist_l3_piek, 1)}% → {fmt_nl(soll_l3_piek, 1)}%",
                    f"Ziekte L3: {fmt_nl(res['l3_ziek_pct'], 1)}% (excl. {fmt_nl(res['l3_vak_pct'], 1)}% vak · {fmt_nl(res['l3_afkeur_pct'], 2)}% productafkeur)",
                    f"Nuance uitval vs. ziekte: productafkeur op L3 is slechts {fmt_nl(res['l3_afkeur_pct'], 2)}%. "
                    f"Het tekort komt door personeelsziekte ({fmt_nl(res['l3_ziek_pct'], 1)}% ongepland) + vakantie ({fmt_nl(res['l3_vak_pct'], 1)}% gepland) = {fmt_nl(res['l3_uitval_pct'], 1)}% afwezigheid → "
                    f"vereist +{fmt_nl(res['l3_compensatie_pct'], 1)}% bruto capaciteit via 1/(1−u).",
                    "danger" if soll_l3_piek > 100.0 else "",
                ),
                (
                    "Extra personeelskosten (SOLL)",
                    f"+€ {fmt_nl(res['extra_personeelskosten_mnd'], 0)} / mnd" if res["extra_personeelskosten_mnd"] > 0 else "€ 0 / mnd (herverdelen)",
                    f"€ {fmt_nl(res['extra_personeelskosten_jaar'], 0)} / jr (à € {fmt_nl(res['l3_wg_fte_eur'], 0)}/mnd per 40u L3-FTE incl. 32% lasten)"
                    if res["extra_personeelskosten_mnd"] > 0
                    else "Cross-training MW15/MW16 (al op loonlijst) + vooruit plannen = €0 extra vast loon",
                ),
                (
                    "Partij-doorlooptijd (piek IST → SOLL)",
                    f"{w5v.fmt_dagen_uren(ist_lt)} → {w5v.fmt_dagen_uren(soll_lt)}",
                    f"Rollerbanen: {res['ist_spatial']['n_rollerbanen']} (IST) → {res['soll_spatial']['n_rollerbanen']} stuks (SOLL) · route {res['soll_spatial']['tot_partij_meters']:.0f} m",
                ),
                (
                    "Zagerij L1 (max bezetting, incl. Teak)",
                    f"{fmt_nl(ist_zag_max, 1)}% → {fmt_nl(soll_zag_max, 1)}%",
                    f"Teak = {fmt_nl(res['teak_share']*100, 1)}% productie · +{fmt_nl(res['teak_extra_u_mnd'], 1)} u/mnd op L1"
                    if zelf_teak
                    else "Eigen Teak-zagerij staat nu uit",
                    "",
                    "danger" if soll_zag_max > 100.0 else "",
                ),
                (
                    "Volste wachtrijvak (IST → SOLL)",
                    f"{ist_volste['Piek_vulling_pct']:.0f}% → {soll_volste['Piek_vulling_pct']:.0f}%",
                    f"SOLL volste: {soll_volste['Vak']} ({fmt_nl(soll_volste['Piekdag_nodig_m2'], 1)} / {fmt_nl(soll_volste['Vak_cap_m2'], 0)} m²)",
                    "",
                    "danger" if float(soll_volste["Piek_vulling_pct"]) > 100.0 else "",
                ),
            ]
        )

        # Grafieken naast elkaar: Jaarprofiel L3 + Stationsbezetting piek
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            ui.render_plotly(w6v.build_ist_vs_soll_l3_plotly(ist_m, soll_m, growth_pct), key="w6_l3_plot")
        with c2:
            ui.render_plotly(w6v.build_ist_vs_soll_stations_plotly(ist_m, soll_m, ist_p, soll_p), key="w6_st_plot")

        # Rij 2 grafieken: Vloervakken IST vs SOLL + SOLL Plattegrond preview
        c3, c4 = st.columns([4.6, 5.4], gap="medium")
        with c3:
            ui.render_plotly(w6v.build_ist_vs_soll_vakken_plotly(res["ist_spatial"], res["soll_spatial"]), key="w6_vk_plot")
        with c4:
            svg_soll = w5v.build_spatial_floor_svg(
                res["soll_items"],
                res["soll_spatial"],
                growth_pct=growth_pct,
                show_route=True,
                selected_id=None,
            )
            st.caption(
                f"**SOLL-Plattegrond Opzet 3** · {res['soll_spatial']['n_rollerbanen']} rollerbanen (≤ 3 m) · "
                f"Route {res['soll_spatial']['tot_partij_meters']:.0f} m (IST: {res['ist_spatial']['tot_partij_meters']:.0f} m) · "
                f"{len(res['soll_layout_warnings'])} botsingen"
            )
            components.html(f'<div style="width:100%;overflow:hidden;">{svg_soll}</div>', height=385)

        # Uitklappaneel 1: Waarvoor leg je vooruit aan? + Productgroepen
        if vooruit:
            lv = res["level_info"]
            with st.expander(
                f"Vooruit plannen uitgelegd: {fmt_nl(lv['tafels_vooruit_totaal'], 0)} tafels verschoven "
                f"→ max {fmt_nl(res['extra_voorraad_m2'], 1)} m² extra voorraadbuffer",
                expanded=True,
            ):
                st.write(
                    f"Door in de rustige maanden vóór de piek alvast **{fmt_nl(lv['tafels_vooruit_totaal'], 0)} tafels** "
                    f"(**{fmt_nl(lv['uren_verschoven_totaal'], 0)} L3-uren**) vooruit te produceren, voorkom je pieken boven {lvl_target:.0f}%."
                )
                geo_data = _cached_w6_geo("Alle jaren (2025–2026)", cache_v="v2_regio")
                top_skus = geo_data["sku_prio_df"].head(5)
                ui.render_clean_table(
                    [
                        {
                            "SKU": str(r["StockCode"]),
                            "Artikel": str(r["Artikelnaam"]),
                            "Productgroep": str(r["Productgroep"]),
                            "Orders niet op voorraad (MES)": str(int(r["Niet_op_voorraad_orders"])),
                            "Tafels (MES)": str(int(r["Tafels"])),
                            "Te laat geleverd (MES)": str(int(r["Te_laat_orders"])),
                        }
                        for _, r in top_skus.iterrows()
                    ],
                    [
                        ("SKU", "Code"),
                        ("Artikel", "Product (vooruit aanleggen)"),
                        ("Productgroep", "Groep"),
                        ("Orders niet op voorraad (MES)", "Orders wachtend op partij"),
                        ("Tafels (MES)", "Tafels"),
                        ("Te laat geleverd (MES)", "Waarvan te laat"),
                    ],
                )
                if lv["shifts"]:
                    ui.render_clean_table(
                        [
                            {
                                "Van_maand": s["Van_maand"],
                                "Voor_piek": s["Voor_piek"],
                                "Uren": fmt_nl(s["Uren_verschoven"], 1),
                                "Tafels": fmt_nl(s["Tafels_vooruit"], 0),
                            }
                            for s in lv["shifts"]
                        ],
                        [
                            ("Van_maand", "Produceren in rustige maand"),
                            ("Voor_piek", "Voor piekmaand"),
                            ("Uren", "Verschoven L3-uren"),
                            ("Tafels", "Tafels vooruit"),
                        ],
                    )

        # Uitklappaneel 2: Theorie ziekte vs. uitval op Afwerking (L3) & Personeelskosten
        with st.expander("Theoretische onderbouwing: Ziekte vs. uitval op Afwerking (L3), 1/(1−u) & personeelskosten"):
            st.write(
                f"**Nuance ziekte vs. uitval:** Op `Afwerking (L3)` is product-afkeur (kwaliteitsuitval) slechts **{fmt_nl(res['l3_afkeur_pct'], 2)}%** (`eventlog.csv`). "
                f"Het echte capaciteitslek is **personeelsafwezigheid**: **{fmt_nl(res['l3_ziek_u_jaar'], 0)} u ({fmt_nl(res['l3_ziek_pct'], 1)}%) ongeplande ziekte** "
                f"en **{fmt_nl(res['l3_vak_u_jaar'], 0)} u ({fmt_nl(res['l3_vak_pct'], 1)}%) geplande vakantie** (= **{fmt_nl(res['l3_uitval_pct'], 1)}%** samen), "
                f"terwijl invallers **MW15 (`L2;L4`)** en **MW16 (`L1;L2`)** nu **0 u** op `L3` mogen invallen.\n\n"
                f"**Rekensom extra mensen (`1/(1−u)`):** Bij `30%` personeelsuitval blijft `70%` inzetbaar → je hebt `1 / 0,70 = +42,9%` extra capaciteit nodig (niet `+30%`). "
                f"Uit `medewerkers.csv` kost 1 extra 40u-afwerker (`MW09`-schaal) **€ {fmt_nl(res['l3_bruto_fte_eur'], 0)} bruto/mnd** "
                f"(**€ {fmt_nl(res['l3_wg_fte_eur'], 0)}/mnd** incl. 32% werkgeverslasten), terwijl cross-training van MW15/MW16 **€ 0 extra loon** kost."
            )
            ui.render_clean_table(
                w6m.THEORY_SICKNESS_DRIVERS,
                [
                    ("Factor", "Theorie-factor"),
                    ("Wat zegt de theorie?", "Algemeen mechanisme"),
                    ("Bewijs in Groep 19 (L3 Afwerking)", "Koppeling met onze data"),
                ],
            )

    # ==================================================================
    # SUB-TAB 2 · VERKOOPKAART & LEVERTIJD (REGIO)
    # ==================================================================
    else:
        ui.render_paac_header(
            "Week 6 · Verkoopkaart & Levertijd-causaliteit (Europa · Binnenland vs. Buitenland)",
            "Nederland is grootste afzetmarkt (€ 964k / 2.235 tafels); exportorders lopen vertraging op door én voorraadtekort én vrachtwagenfrequentie",
            "Interactieve kaart op basis van Week 4 verkoop + klanten (9 Europese landen) gecombineerd met Week 5 MES klantorders (Besteld → Uit_voorraad → Geleverd).",
            pill="9 landen · 115 MES-orders",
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

        # Kopjes per Regio: Omzet, Marge & Levertijd direct naast elkaar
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
