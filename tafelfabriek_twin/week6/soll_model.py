"""Operationeel SOLL-simulatiemodel voor Week 6 (CEO-advies zonder financieel ruismodel)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Dict, List, Optional, Tuple

import pandas as pd

from week5.layout import (
    FloorItem,
    build_initial_layout_v1,
    evaluate_spatial_twin,
    validate_layout,
)
from week5.loader import Week5Dataset
from week5.twin_model import (
    TwinParameters,
    _queue_wait_work_hours,
    compute_monthly_twin_table,
    compute_partij_route_summary,
)


THEORY_SICKNESS_DRIVERS: List[Dict[str, str]] = [
    {
        "Factor": "Hoge werkdruk",
        "Wat zegt de theorie?": "Te veel werk, personeelstekorten en structureel overwerken leiden tot langdurige uitval.",
        "Bewijs in Groep 19 (L3 Afwerking)": "L3 zit in mei op 116,7% (april 115,2%) met 109u wachtrij en kreeg 0u invallers (vs. 2.400u op L1/L2/L4).",
    },
    {
        "Factor": "Fysieke belasting",
        "Wat zegt de theorie?": "Zwaar tillen, repeterende bewegingen (schuren/lakken) en langdurig staan.",
        "Bewijs in Groep 19 (L3 Afwerking)": "860 ziekte-uren/jaar op L3 (~11,7% van ingeroosterd) vs. slechts 104u op L2 (Ketel) en 192u op L4.",
    },
    {
        "Factor": "Mentale belasting",
        "Wat zegt de theorie?": "Stress, hoge verantwoordelijkheid als eindstation en weinig autonomie over de instroom.",
        "Bewijs in Groep 19 (L3 Afwerking)": "L3 krijgt geclusterde batches uit de 48u-droogkamer en ziet >21 m² pallets vóór de lijn ophopen.",
    },
    {
        "Factor": "Werkomgeving",
        "Wat zegt de theorie?": "Slechte ergonomie, houtstof/lakdamp, lawaai of krappe werkruimte rond pallets.",
        "Bewijs in Groep 19 (L3 Afwerking)": "In IST-opstelling v1 ontbreken rollerbanen (handmatig/heftruck) en is Rij afwerking krap (24 m²).",
    },
]


@dataclass(frozen=True)
class SollScenario:
    """Operationele scenario-knoppen voor Week 6 (IST vs. SOLL)."""

    growth_pct: float = 0.0
    ziekte_reductie_l3_pct: float = 0.0
    cross_train_u_mnd: float = 0.0
    extra_fte_l3: float = 0.0
    zelf_teak_zagen: bool = False
    teak_extra_min_per_tafel: float = 10.0
    zagerij_uitbreiden: bool = False
    vooruit_plannen: bool = False
    target_level_pct: float = 85.0
    use_soll_layout: bool = True


def compute_uitval_compensatie_pct(uitval_pct: float) -> float:
    """Wiskundige correctie bij verzuim/uitval: bij u% uitval heb je 1/(1-u) - 1 extra mensen nodig."""
    u = max(0.0, min(0.90, uitval_pct / 100.0))
    if u <= 0.0:
        return 0.0
    return ((1.0 / (1.0 - u)) - 1.0) * 100.0


def get_teak_table_share(ds: Week5Dataset) -> float:
    """Meet het exacte aandeel Teak-tafels in Week 4 productie (L1)."""
    prod = ds.w4.productie
    if prod.empty:
        return 0.21
    l1 = prod[prod["ProductielijnID"] == "L1"].merge(
        ds.w4.artikelen[["StockCode", "Materiaal"]], on="StockCode", how="left"
    )
    if l1.empty:
        return 0.21
    tot = float(l1["Aantal_goed"].sum())
    teak = float(l1[l1["Materiaal"] == "Teak"]["Aantal_goed"].sum())
    return (teak / tot) if tot > 0 else 0.21


def build_soll_layout_v2() -> List[FloorItem]:
    """Verbeterde U-indeling op Opzet 3 (88x33 m) met actieve rollerbanen (<= 3 m) en grotere wachtrijvakken.
    Alle gangpaden, het vaste kantoor (x=40..50, y=23..33) en het 6x6 m ketel-laadspoor blijven volledig vrij.
    """
    items = [
        # Bovenbeen van de U (IN linksonder dock y=18..28 -> naar rechts richting Ketel)
        FloorItem("houtopslag", "Houtopslag", "vak", 2.0, 23.0, 8.0, 7.0, "LR"),
        FloorItem("rij_zagerij", "Rij zagerij", "vak", 12.0, 27.0, 4.0, 4.0, "LR"),
        FloorItem("afkortzaag", "Afkortzaag", "machine", 18.0, 28.0, 12.0, 2.0, "LR"),
        FloorItem("formaatzaag", "Formaatzaag", "machine", 32.0, 27.0, 6.0, 4.0, "LR"),
        # Korte bocht voorbij kantoor (x=40..50, y=23..33)
        FloorItem("lijm_vak", "Lijm uitharden (24/7)", "vak", 34.0, 19.0, 7.0, 4.0, "LR"),
        FloorItem("cnc_frees", "CNC-frees", "machine", 43.0, 18.0, 8.0, 4.0, "LR"),
        FloorItem("rij_ketel", "Rij ketel", "vak", 54.0, 24.0, 6.0, 4.0, "LR"),
        # Ketel rechtsboven (x=76..84, laadspoor links x=70..76 volledig vrij!)
        FloorItem("ketel", "Impregneerketel", "machine", 76.0, 24.0, 8.0, 6.0, "LR"),
        # Droogkamer rechtsonder (BT -> UIT onderaan)
        FloorItem("droogkamer", "Droogkamer (24/7)", "machine", 74.0, 12.0, 10.0, 8.0, "BT"),
        # Onderbeen van de U (van rechts naar links terug naar laaddock UIT)
        FloorItem("rij_afwerking", "Rij afwerking", "vak", 62.0, 3.0, 8.0, 6.0, "RL"),
        FloorItem("schuurstraat", "Schuurstraat", "machine", 48.0, 4.0, 12.0, 4.0, "RL"),
        FloorItem("lakstraat", "Lakstraat", "machine", 34.0, 4.0, 12.0, 4.0, "RL"),
        FloorItem("droogvak_lak", "Droogvak lak (24/7)", "vak", 24.0, 3.0, 8.0, 5.0, "RL"),
        FloorItem("rij_meetbank", "Rij meetbank", "vak", 18.0, 10.0, 4.0, 4.0, "RL"),
        FloorItem("meetbank", "Meetbank", "machine", 12.0, 11.0, 4.0, 2.0, "RL"),
        FloorItem("verzendzone", "Verzendzone", "vak", 2.0, 3.0, 8.0, 7.0, "RL"),
    ]
    return items


def _recompute_station_waits(
    df: pd.DataFrame,
    params: TwinParameters,
) -> pd.DataFrame:
    """Herbereken Bezetting_pct, Wachten_werk_u, Pallets_in_rij, Vloer_m2_little en Doorlooptijd_dagen na capaciteits/vraagwijzigingen."""
    out = df.copy()
    for idx, row in out.iterrows():
        st_name = str(row["Station"])
        if st_name == "Zagerij L1 (personeel totaal)":
            avail = max(1.0, float(row["Beschikbaar_u"]))
            req = float(row["Benodigd_u"])
            out.at[idx, "Bezetting_pct"] = 100.0 * req / avail
            continue

        avail = max(1.0, float(row["Beschikbaar_u"]))
        req = float(row["Benodigd_u"])
        wd = int(row["Werkdagen"])
        tafels = max(1.0, float(row["Tafels"]))
        rho = req / avail
        out.at[idx, "Bezetting_pct"] = 100.0 * rho

        if st_name == "Ketel":
            proc_h = float(row["Bewerken_werk_u"])
            expected_runs = tafels / max(1.0, params.ketel_avg_tafels)
            inter_hout_h = (wd * 8.0) / max(1.0, (tafels / params.avg_tafels_per_partij) / 3.0)
            batch_wait = max(0.0, (params.ketel_avg_partijen - 1.0) / 2.0 * (inter_hout_h * 0.45))
            ketel_avail_h = max(1.0, wd * 10.0)
            ketel_rho = (expected_runs * params.fixed_batch_hours["Ketel"]) / ketel_avail_h
            q_wait, _ = _queue_wait_work_hours(
                ketel_rho, 2.7, params.spreidingsfactor.get("Ketel", 0.65), ketel_avail_h, wd
            )
            wait_h = batch_wait + q_wait
            lead_d = (wait_h / 8.0) + (params.fixed_batch_hours["Ketel"] / 24.0)
        else:
            proc_h = float(row["Bewerken_werk_u"])
            c_fac = params.spreidingsfactor.get(st_name, 0.8)
            wait_h, _ = _queue_wait_work_hours(rho, proc_h, c_fac, avail, wd)
            lead_d = (wait_h + proc_h) / 8.0

        partijen_dag = (tafels / max(1.0, params.avg_tafels_per_partij)) / max(1, wd)
        pals_rij = partijen_dag * params.avg_pallets_per_partij * (wait_h / 8.0)
        m2_rij = pals_rij * (params.avg_m2_per_partij / max(1.0, params.avg_pallets_per_partij))

        out.at[idx, "Wachten_werk_u"] = wait_h
        out.at[idx, "Pallets_in_rij"] = pals_rij
        out.at[idx, "Vloer_m2_little"] = m2_rij
        out.at[idx, "Doorlooptijd_dagen"] = lead_d
    return out


def _apply_level_scheduling(
    df: pd.DataFrame,
    target_pct: float = 85.0,
) -> Tuple[pd.DataFrame, Dict[str, object]]:
    """Vooruit plannen: verschuif L3-overbelasting (> target_pct) terug naar eerdere rustige maanden (< target_pct).
    Verschuift productie van Afwerking én de voorliggende stations proportioneel naar voren (voorraadvorming).
    """
    out = df.copy()
    periodes = sorted(out["Periode"].unique().tolist())
    l3_mask = out["Station"] == "Afwerking"
    l3_map = out[l3_mask].set_index("Periode")

    # Gebruik beschikbare en benodigde uren per maand op L3
    req_by_p = {p: float(l3_map.loc[p, "Benodigd_u"]) for p in periodes}
    avail_by_p = {p: float(l3_map.loc[p, "Beschikbaar_u"]) for p in periodes}
    tafels_by_p = {p: float(l3_map.loc[p, "Tafels"]) for p in periodes}

    cap_target = {p: (target_pct / 100.0) * avail_by_p[p] for p in periodes}
    shifted_out_u: Dict[str, float] = {p: 0.0 for p in periodes}
    shifted_in_u: Dict[str, float] = {p: 0.0 for p in periodes}
    shifted_pairs: List[Dict[str, object]] = []

    # Loop achteruit langs piekmaanden en trek uren naar voren naar max 3 voorafgaande rustige maanden
    for i, p_peak in enumerate(periodes):
        excess = req_by_p[p_peak] - cap_target[p_peak]
        if excess <= 0.5 or i == 0:
            continue
        # Zoek voorliggende maanden binnen het kwartaal/seizoen (max 4 maanden vooruit aanleggen)
        for j in range(i - 1, max(-1, i - 5), -1):
            if excess <= 0.5:
                break
            p_early = periodes[j]
            headroom = cap_target[p_early] - req_by_p[p_early]
            if headroom <= 0.5:
                continue
            move_u = min(excess, headroom)
            req_by_p[p_peak] -= move_u
            req_by_p[p_early] += move_u
            shifted_out_u[p_peak] += move_u
            shifted_in_u[p_early] += move_u
            excess -= move_u
            u_per_tafel = float(l3_map.loc[p_peak, "Benodigd_u"]) / max(1.0, tafels_by_p[p_peak])
            shifted_pairs.append(
                {
                    "Van_maand": p_early,
                    "Voor_piek": p_peak,
                    "Uren_verschoven": move_u,
                    "Tafels_vooruit": move_u / max(0.2, u_per_tafel),
                }
            )

    # Pas alle stations per periode proportioneel aan met de nieuwe vraagfactor
    orig_req_by_p = {p: float(l3_map.loc[p, "Benodigd_u"]) for p in periodes}
    for p in periodes:
        orig_u = max(1.0, orig_req_by_p[p])
        mult = req_by_p[p] / orig_u
        if abs(mult - 1.0) < 1e-6:
            continue
        pmask = out["Periode"] == p
        out.loc[pmask, "Tafels"] = out.loc[pmask, "Tafels"].astype(float) * mult
        out.loc[pmask, "Benodigd_u"] = out.loc[pmask, "Benodigd_u"].astype(float) * mult

    tot_uren = sum(shifted_out_u.values())
    avg_u_tafel = float(l3_map["Benodigd_u"].sum() / max(1.0, l3_map["Tafels"].sum()))
    tot_tafels = tot_uren / max(0.2, avg_u_tafel)

    # Bereken cumulatieve piek-voorraadbuffer (tafels die al geproduceerd zijn en wachten op de piekmaand)
    cum_buf = 0.0
    max_buf_tafels = 0.0
    for p in periodes:
        cum_buf += (shifted_in_u[p] - shifted_out_u[p]) / max(0.2, avg_u_tafel)
        cum_buf = max(0.0, cum_buf)
        if cum_buf > max_buf_tafels:
            max_buf_tafels = cum_buf

    return out, {
        "uren_verschoven_totaal": tot_uren,
        "tafels_vooruit_totaal": tot_tafels,
        "max_buffer_tafels": max_buf_tafels,
        "shifts": shifted_pairs,
    }


def evaluate_soll_scenario(
    ds: Week5Dataset,
    params: TwinParameters,
    sc: SollScenario,
    ist_items: Optional[List[FloorItem]] = None,
) -> Dict[str, object]:
    """Vergelijk de huidige fabriek (IST bij sc.growth_pct) met het gekozen SOLL-advies."""
    if ist_items is None:
        ist_items = build_initial_layout_v1()
    soll_items = build_soll_layout_v2() if sc.use_soll_layout else list(ist_items)

    # 1. IST-doorrekening (12 maanden bij sc.growth_pct)
    ist_monthly = compute_monthly_twin_table(ds, params, growth_pct=sc.growth_pct, demand_source="MES_en_ERP")
    ist_l3 = ist_monthly[ist_monthly["Station"] == "Afwerking"]
    ist_piek_periode = str(ist_l3.loc[ist_l3["Bezetting_pct"].astype(float).idxmax(), "Periode"])
    ist_route_piek = compute_partij_route_summary(ist_monthly, params, periode=ist_piek_periode)
    ist_spatial = evaluate_spatial_twin(ds, params, ist_items, growth_pct=sc.growth_pct, ref_periode=ist_piek_periode)

    # 2. SOLL-aanpassingen bouwen op de maandtabel
    soll_df = ist_monthly.copy()
    teak_share = get_teak_table_share(ds)

    # 2a. Ziektereductie + Cross-training + Extra FTE op Afwerking (L3)
    l3_mask = soll_df["Station"] == "Afwerking"
    if sc.ziekte_reductie_l3_pct > 0:
        frac = max(0.0, min(1.0, sc.ziekte_reductie_l3_pct / 100.0))
        soll_df.loc[l3_mask, "Ziek_u"] = soll_df.loc[l3_mask, "Ziek_u"].astype(float) * (1.0 - frac)

    if sc.extra_fte_l3 > 0:
        # 4 vaste FTE op L3 gemiddeld -> elke +1 FTE verhoogt ingeroosterd met 25% van netto ingeroosterd
        base_ing = soll_df.loc[l3_mask, "Ingeroosterd_u"].astype(float)
        soll_df.loc[l3_mask, "Ingeroosterd_u"] = base_ing + (sc.extra_fte_l3 / 4.0) * base_ing

    if sc.cross_train_u_mnd > 0:
        soll_df.loc[l3_mask, "Inval_u"] = soll_df.loc[l3_mask, "Inval_u"].astype(float) + sc.cross_train_u_mnd
        # Trek geschoven uren evenredig af van onderbezette L2/L4 indien beschikbaar (zichtbaar als transparante bron)
        l2_mask = soll_df["Station"] == "Ketel"
        soll_df.loc[l2_mask, "Beschikbaar_u"] = (soll_df.loc[l2_mask, "Beschikbaar_u"].astype(float) - 0.5 * sc.cross_train_u_mnd).clip(lower=160.0)

    soll_df.loc[l3_mask, "Beschikbaar_u"] = (
        soll_df.loc[l3_mask, "Ingeroosterd_u"].astype(float)
        - soll_df.loc[l3_mask, "Ziek_u"].astype(float)
        - soll_df.loc[l3_mask, "Vakantie_u"].astype(float)
        + soll_df.loc[l3_mask, "Inval_u"].astype(float)
    ).clip(lower=80.0)

    # 2b. Zelf Teak zagen (OF-2611-29): extra zaaguren op Afkortzaag & Formaatzaag (+ L1 totaal)
    teak_extra_u_mnd_gem = 0.0
    if sc.zelf_teak_zagen and sc.teak_extra_min_per_tafel > 0:
        saw_extra_h = (soll_df["Tafels"].astype(float) * teak_share * sc.teak_extra_min_per_tafel) / 60.0
        for mach_name, w_share in [("Afkortzaag", 0.5), ("Formaatzaag", 0.5), ("Zagerij L1 (personeel totaal)", 1.0)]:
            mm = soll_df["Station"] == mach_name
            soll_df.loc[mm, "Benodigd_u"] = soll_df.loc[mm, "Benodigd_u"].astype(float) + saw_extra_h[mm] * w_share
        teak_extra_u_mnd_gem = float(saw_extra_h[soll_df["Station"] == "Afkortzaag"].mean())

    # 2c. Optioneel: Zagerij (L1) uitbreiden (+1 extra zaaglijn / ploeg = +50% machinetijd op L1)
    if sc.zagerij_uitbreiden:
        for mach_name in ("Afkortzaag", "Formaatzaag", "CNC-frees", "Zagerij L1 (personeel totaal)"):
            mm = soll_df["Station"] == mach_name
            soll_df.loc[mm, "Beschikbaar_u"] = soll_df.loc[mm, "Beschikbaar_u"].astype(float) * 1.5
            soll_df.loc[mm, "Ingeroosterd_u"] = soll_df.loc[mm, "Ingeroosterd_u"].astype(float) * 1.5

    # 2d. Optioneel: Vooruit plannen / Level Scheduling (dalmaanden -> piekmaanden)
    level_info = {"uren_verschoven_totaal": 0.0, "tafels_vooruit_totaal": 0.0, "max_buffer_tafels": 0.0, "shifts": []}
    if sc.vooruit_plannen:
        soll_df, level_info = _apply_level_scheduling(soll_df, target_pct=sc.target_level_pct)

    # 2e. Herbereken alle bezettingen, wachttijden en doorlooptijden in SOLL
    soll_df = _recompute_station_waits(soll_df, params)
    soll_l3 = soll_df[soll_df["Station"] == "Afwerking"]
    soll_piek_periode = str(soll_l3.loc[soll_l3["Bezetting_pct"].astype(float).idxmax(), "Periode"])
    soll_route_piek = compute_partij_route_summary(soll_df, params, periode=soll_piek_periode)

    # Ruimtelijke evaluatie SOLL (op dezelfde referentie-piekmaand als IST voor eerlijke vloer-vergelijking + extra voorraad-buffer)
    soll_spatial = evaluate_spatial_twin(ds, params, soll_items, growth_pct=sc.growth_pct, ref_periode=ist_piek_periode)

    # Bereken extra m² voor vooruit-aangelegde voorraadbuffer (ong. 0,32 m²/tafel gemiddeld over mix via parameters)
    m2_per_tafel = params.avg_m2_per_partij / max(1.0, params.avg_tafels_per_partij)
    extra_voorraad_m2 = level_info["max_buffer_tafels"] * m2_per_tafel

    # Bereken aparte percentages: Ziekte (ongepland), Vakantie (gepland), Productafkeur (kwaliteit) & totale afwezigheid
    l3_ing_tot = float(ist_l3["Ingeroosterd_u"].sum())
    l3_ziek_tot = float(ist_l3["Ziek_u"].sum())
    l3_vak_tot = float(ist_l3["Vakantie_u"].sum())
    l3_afwezig_pct = 100.0 * (l3_ziek_tot + l3_vak_tot) / max(1.0, l3_ing_tot)
    l3_ziek_pct = 100.0 * l3_ziek_tot / max(1.0, l3_ing_tot)
    l3_vak_pct = 100.0 * l3_vak_tot / max(1.0, l3_ing_tot)
    l3_afkeur_pct = float(params.afkeur_pct_per_stap.get("Afwerking", 0.27))

    # Personeelskosten op basis van Week 4 Stamdata/medewerkers.csv (incl. 1,32x werkgeverslasten)
    mw = ds.w4.medewerkers
    l3_mw = mw[mw["ProductielijnID"] == "L3"]
    # Ref 40u-functie op L3 (MW09 Afwerker/lakspuiter = €2.460 bruto; of gewogen 40u L3-gemiddelde)
    l3_40u_row = l3_mw[(l3_mw["Contracturen_per_week"] >= 39.0) & (~l3_mw["Functie"].str.contains("voorman", case=False, na=False))]
    l3_bruto_fte = float(l3_40u_row["Bruto_maandsalaris_eur"].mean()) if not l3_40u_row.empty else 2460.0
    l1_mw = mw[mw["ProductielijnID"] == "L1"]
    l1_bruto_fte = float(l1_mw["Bruto_maandsalaris_eur"].mean()) if not l1_mw.empty else 2725.0

    # Cross-training gebruikt bestaande invallers (MW15/MW16 staan al op de loonlijst -> €0 extra vast loon)
    extra_loon_l3_mnd = sc.extra_fte_l3 * l3_bruto_fte * 1.32
    extra_loon_l1_mnd = (2.0 * l1_bruto_fte * 1.32) if sc.zagerij_uitbreiden else 0.0
    extra_personeelskosten_mnd = extra_loon_l3_mnd + extra_loon_l1_mnd

    return {
        "ist_monthly": ist_monthly,
        "soll_monthly": soll_df,
        "ist_piek_periode": ist_piek_periode,
        "soll_piek_periode": soll_piek_periode,
        "ist_route_piek": ist_route_piek,
        "soll_route_piek": soll_route_piek,
        "ist_spatial": ist_spatial,
        "soll_spatial": soll_spatial,
        "soll_items": soll_items,
        "soll_layout_warnings": validate_layout(soll_items),
        "level_info": level_info,
        "extra_voorraad_m2": extra_voorraad_m2,
        "teak_share": teak_share,
        "teak_extra_u_mnd": teak_extra_u_mnd_gem,
        "l3_ziek_u_jaar": l3_ziek_tot,
        "l3_vak_u_jaar": l3_vak_tot,
        "l3_ziek_pct": l3_ziek_pct,
        "l3_vak_pct": l3_vak_pct,
        "l3_uitval_pct": l3_afwezig_pct,
        "l3_afkeur_pct": l3_afkeur_pct,
        "l3_ziek_compensatie_pct": compute_uitval_compensatie_pct(l3_ziek_pct),
        "l3_compensatie_pct": compute_uitval_compensatie_pct(l3_afwezig_pct),
        "l3_bruto_fte_eur": l3_bruto_fte,
        "l3_wg_fte_eur": l3_bruto_fte * 1.32,
        "extra_personeelskosten_mnd": extra_personeelskosten_mnd,
        "extra_personeelskosten_jaar": extra_personeelskosten_mnd * 12.0,
    }
