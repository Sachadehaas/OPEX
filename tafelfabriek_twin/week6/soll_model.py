"""Operationeel & marge-onderbouwd SOLL-simulatiemodel voor Week 6 (incl. L0 Plankenzagerij)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import pandas as pd

from week4 import analytics as w4a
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
        "Bewijs in Groep 19 (L3 Afwerking)": "860 ziekte-uren/jaar op L3 (58,6% van al het L3-verzuim vs. 37% CBS-norm; 104u ziek op L2).",
    },
    {
        "Factor": "Mentale belasting",
        "Wat zegt de theorie?": "Stress, hoge verantwoordelijkheden als eindstation en weinig autonomie over de instroom.",
        "Bewijs in Groep 19 (L3 Afwerking)": "L3 krijgt geclusterde batches uit de 48u-droogkamer en ziet >21 m² pallets vóór de lijn ophopen.",
    },
    {
        "Factor": "Werkomgeving",
        "Wat zegt de theorie?": "Slechte ergonomie, houtstof/lakdamp, lawaai of krappe werkruimte rond pallets.",
        "Bewijs in Groep 19 (L3 Afwerking)": "In IST-opstelling v1 ontbreken rollerbanen (handmatig/heftruck) en is Rij afwerking krap (24 m²).",
    },
]


PLANK_SPEC = {
    "lengte_cm": 200,
    "breedte_cm": 20,
    "dikte_mm": 26,
    "m2_per_plank": 2.0 * 0.20,  # 0,40 m2
    "label": "200 × 20 × 26",
}


@dataclass(frozen=True)
class SollScenario:
    """Scenario-knoppen voor W6 SOLL (personeel, eigen L0 Plankenzagerij, ruimte & level planning)."""

    growth_pct: float = 0.0
    ziekte_reductie_l3_pct: float = 0.0
    cross_train_u_mnd: float = 0.0
    extra_fte_l3: float = 1.0
    zelf_teak_zagen: bool = True
    teak_extra_min_per_tafel: float = 10.0
    zagerij_uitbreiden: bool = False
    vooruit_plannen: bool = True
    target_level_pct: float = 85.0
    parallel_l3: bool = True
    use_soll_layout: bool = True


def compute_uitval_compensatie_pct(uitval_pct: float) -> float:
    """Wiskundige formule bij uitval: als u% uitvalt, blijft (1-u) over -> 1/(1-u) - 1 extra mensen nodig."""
    u = max(0.0, min(0.90, uitval_pct / 100.0))
    if u <= 0.0:
        return 0.0
    return ((1.0 / (1.0 - u)) - 1.0) * 100.0


def get_teak_table_share(ds: Week5Dataset) -> float:
    """Meet het exacte aandeel Teak-tafels in Week 4 productie (L1)."""
    prod = ds.w4.productie
    if prod.empty:
        return 0.2107
    l1 = prod[prod["ProductielijnID"] == "L1"].merge(
        ds.w4.artikelen[["StockCode", "Materiaal"]], on="StockCode", how="left"
    )
    if l1.empty:
        return 0.2107
    tot = float(l1["Aantal_goed"].sum())
    teak = float(l1[l1["Materiaal"] == "Teak"]["Aantal_goed"].sum())
    return (teak / tot) if tot > 0 else 0.2107


def build_soll_layout_v2(include_l0: bool = True, parallel_l3: bool = True) -> List[FloorItem]:
    """SOLL U-indeling op Opzet 3 (88x33 m) met gearceerde L0 Plankenzagerij (1,5x L1 = 120 m²),
    optionele parallelle Schuur- & Lakstraat (L3), actieve rollerbanen (<= 3 m) en verruimde vakken.
    """
    items: List[FloorItem] = []
    if include_l0:
        # L0 Plankenzagerij = 120 m2 (= 1,5 × 80 m2 van L1 machines):
        # 1. Ontschorsen direct aan gevel (24 m2), 2. Sorteren op diameter + buffer (32 m2),
        # 3. Zagen/Schuren (40 m2), 4. Afwerking L0 (24 m2). Alles boven links, vrij van Kantoor (40..50, 23..33).
        items.extend(
            [
                FloorItem("l0_ontschorsen", "L0.1 Ontschorsen", "machine", 1.0, 25.0, 8.0, 3.0, "LR"),
                FloorItem("l0_sorteren", "L0.2 Sorteren Ø + buffer", "vak", 10.0, 24.0, 8.0, 4.0, "LR"),
                FloorItem("l0_zagen_schuren", "L0.3 Zagen/Schuren", "machine", 19.0, 24.0, 10.0, 4.0, "LR"),
                FloorItem("l0_afwerking", "L0.4 Afwerking (L0)", "machine", 30.0, 24.0, 6.0, 4.0, "LR"),
            ]
        )
        # Binnen-lus voor L1 Zagerij onder L0
        items.extend(
            [
                FloorItem("houtopslag", "Houtopslag", "vak", 2.0, 16.0, 8.0, 6.0, "LR"),
                FloorItem("rij_zagerij", "Rij zagerij", "vak", 12.0, 17.0, 4.0, 4.0, "LR"),
                FloorItem("afkortzaag", "Afkortzaag", "machine", 18.0, 18.0, 12.0, 2.0, "LR"),
                FloorItem("formaatzaag", "Formaatzaag", "machine", 32.0, 17.0, 6.0, 4.0, "LR"),
                FloorItem("lijm_vak", "Lijm uitharden (24/7)", "vak", 40.0, 17.0, 6.0, 4.0, "LR"),
                FloorItem("cnc_frees", "CNC-frees", "machine", 48.0, 17.0, 8.0, 4.0, "LR"),
            ]
        )
    else:
        items.extend(
            [
                FloorItem("houtopslag", "Houtopslag", "vak", 2.0, 23.0, 8.0, 7.0, "LR"),
                FloorItem("rij_zagerij", "Rij zagerij", "vak", 12.0, 27.0, 4.0, 4.0, "LR"),
                FloorItem("afkortzaag", "Afkortzaag", "machine", 18.0, 28.0, 12.0, 2.0, "LR"),
                FloorItem("formaatzaag", "Formaatzaag", "machine", 32.0, 27.0, 6.0, 4.0, "LR"),
                FloorItem("lijm_vak", "Lijm uitharden (24/7)", "vak", 34.0, 19.0, 7.0, 4.0, "LR"),
                FloorItem("cnc_frees", "CNC-frees", "machine", 43.0, 18.0, 8.0, 4.0, "LR"),
            ]
        )

    items.extend(
        [
            FloorItem("rij_ketel", "Rij ketel", "vak", 59.0, 24.0, 6.0, 5.0, "LR"),
            FloorItem("ketel", "Impregneerketel", "machine", 76.0, 24.0, 8.0, 6.0, "LR"),
            FloorItem("droogkamer", "Droogkamer (24/7)", "machine", 74.0, 12.0, 10.0, 8.0, "BT"),
            FloorItem("rij_afwerking", "Rij afwerking", "vak", 62.0, 3.0, 8.0, 6.0, "RL"),
            FloorItem("schuurstraat", "Schuurstraat", "machine", 48.0, 4.0, 12.0, 4.0, "RL"),
            FloorItem("lakstraat", "Lakstraat", "machine", 34.0, 4.0, 12.0, 4.0, "RL"),
            FloorItem("droogvak_lak", "Droogvak lak (24/7)", "vak", 24.0, 3.0, 8.0, 5.0, "RL"),
            FloorItem("rij_meetbank", "Rij meetbank", "vak", 18.0, 9.0, 4.0, 4.0, "RL"),
            FloorItem("meetbank", "Meetbank", "machine", 12.0, 10.0, 4.0, 2.0, "RL"),
            FloorItem("verzendzone", "Verzendzone", "vak", 2.0, 3.0, 8.0, 7.0, "RL"),
        ]
    )
    if parallel_l3:
        items.extend(
            [
                FloorItem("schuurstraat_2", "Schuurstraat 2 (parallel)", "machine", 48.0, 9.0, 12.0, 4.0, "RL"),
                FloorItem("lakstraat_2", "Lakstraat 2 (parallel)", "machine", 34.0, 9.0, 12.0, 4.0, "RL"),
            ]
        )
    return items


def compute_shortage_resize_table(spatial_eval: Dict[str, object]) -> pd.DataFrame:
    """Bereken per vak hoeveel % ruimte te kort is en hoe groot het vak moet worden."""
    vdf = spatial_eval["vak_df"].copy()
    rows = []
    for _, r in vdf.iterrows():
        cap = float(r["Vak_cap_m2"])
        nodig = float(r["Piekdag_nodig_m2"])
        tekort_m2 = max(0.0, nodig - cap)
        tekort_pct = (100.0 * tekort_m2 / max(1.0, cap))
        doel_m2 = max(cap, math.ceil(nodig * 1.05)) if tekort_m2 > 0 else cap
        rows.append(
            {
                "id": str(r["id"]),
                "Vak": str(r["Vak"]),
                "Huidig_m2": cap,
                "Nodig_m2": nodig,
                "Tekort_m2": tekort_m2,
                "Vergroten_pct": tekort_pct,
                "Doel_m2": float(doel_m2),
            }
        )
    return pd.DataFrame(rows)


def apply_proportional_resize(items: List[FloorItem], spatial_eval: Dict[str, object]) -> List[FloorItem]:
    """Schaal alle te krappe vakken proportioneel op met het berekende tekort-% (+5% veiligheidsmarge)."""
    resize_map = compute_shortage_resize_table(spatial_eval).set_index("id")
    out: List[FloorItem] = []
    for it in items:
        ni = FloorItem(**it.__dict__)
        if ni.kind == "vak" and ni.id in resize_map.index:
            tek_pct = float(resize_map.loc[ni.id, "Vergroten_pct"])
            if tek_pct > 0.0:
                factor = math.sqrt((1.0 + tek_pct / 100.0) * 1.05)
                ni.w = float(min(22.0, max(ni.w, math.ceil(ni.w * factor))))
                ni.h = float(min(18.0, max(ni.h, math.ceil(ni.h * factor))))
                ni.x = min(ni.x, 88.0 - ni.w)
                ni.y = min(ni.y, 33.0 - ni.h)
        out.append(ni)
    return out


def _recompute_station_waits(df: pd.DataFrame, params: TwinParameters, parallel_l3: bool = False) -> pd.DataFrame:
    """Herbereken Bezetting_pct, Wachten_werk_u, Pallets_in_rij, Vloer_m2_little en Doorlooptijd_dagen."""
    out = df.copy()
    for idx, row in out.iterrows():
        st_name = str(row["Station"])
        if st_name in ("Zagerij L1 (personeel totaal)", "L0 Plankenzagerij"):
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
            if st_name == "Afwerking" and parallel_l3:
                # Sakasegawa M/G/2 parallelle-baan factor (m=2 parallelle Schuur-/Lakstraten uit dezelfde wachtrij)
                if rho < 0.99:
                    rho_c = min(0.97, max(0.01, rho))
                    wait_h = c_fac * ((rho_c ** (6.0 ** 0.5 - 1.0)) / (2.0 * max(0.03, 1.0 - rho_c))) * proc_h
                else:
                    wait_h = wait_h / 2.0
            lead_d = (wait_h + proc_h) / 8.0

        partijen_dag = (tafels / max(1.0, params.avg_tafels_per_partij)) / max(1, wd)
        pals_rij = partijen_dag * params.avg_pallets_per_partij * (wait_h / 8.0)
        m2_rij = pals_rij * (params.avg_m2_per_partij / max(1.0, params.avg_pallets_per_partij))

        out.at[idx, "Wachten_werk_u"] = wait_h
        out.at[idx, "Pallets_in_rij"] = pals_rij
        out.at[idx, "Vloer_m2_little"] = m2_rij
        out.at[idx, "Doorlooptijd_dagen"] = lead_d
    return out


def _apply_level_scheduling(df: pd.DataFrame, target_pct: float = 85.0) -> Tuple[pd.DataFrame, Dict[str, object]]:
    """Vooruit plannen: verschuif L3-overbelasting (> target_pct) naar voorliggende dalmaanden."""
    out = df.copy()
    periodes = sorted(out["Periode"].unique().tolist())
    l3_mask = out["Station"] == "Afwerking"
    l3_map = out[l3_mask].set_index("Periode")

    req_by_p = {p: float(l3_map.loc[p, "Benodigd_u"]) for p in periodes}
    avail_by_p = {p: float(l3_map.loc[p, "Beschikbaar_u"]) for p in periodes}
    tafels_by_p = {p: float(l3_map.loc[p, "Tafels"]) for p in periodes}

    cap_target = {p: (target_pct / 100.0) * avail_by_p[p] for p in periodes}
    shifted_out_u: Dict[str, float] = {p: 0.0 for p in periodes}
    shifted_in_u: Dict[str, float] = {p: 0.0 for p in periodes}
    shifted_pairs: List[Dict[str, object]] = []

    for i, p_peak in enumerate(periodes):
        excess = req_by_p[p_peak] - cap_target[p_peak]
        if excess <= 0.5 or i == 0:
            continue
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
    soll_items_override: Optional[List[FloorItem]] = None,
) -> Dict[str, object]:
    """Volledige W6 SOLL doorrekening (capaciteit, L0 Plankenzagerij, ruimte, doorlooptijd en marge-effect)."""
    if ist_items is None:
        ist_items = build_initial_layout_v1()
    if soll_items_override is not None:
        soll_items = list(soll_items_override)
    else:
        soll_items = build_soll_layout_v2(include_l0=sc.zelf_teak_zagen, parallel_l3=sc.parallel_l3) if sc.use_soll_layout else list(ist_items)

    # 1. IST-doorrekening
    ist_monthly = compute_monthly_twin_table(ds, params, growth_pct=sc.growth_pct, demand_source="MES_en_ERP")
    ist_l3 = ist_monthly[ist_monthly["Station"] == "Afwerking"]
    ist_piek_periode = str(ist_l3.loc[ist_l3["Bezetting_pct"].astype(float).idxmax(), "Periode"])
    ist_route_piek = compute_partij_route_summary(ist_monthly, params, periode=ist_piek_periode)
    ist_spatial = evaluate_spatial_twin(ds, params, ist_items, growth_pct=sc.growth_pct, ref_periode=ist_piek_periode)

    # 2. SOLL-aanpassingen
    soll_df = ist_monthly.copy()
    teak_share = get_teak_table_share(ds)

    l3_mask = soll_df["Station"] == "Afwerking"
    if sc.ziekte_reductie_l3_pct > 0:
        frac = max(0.0, min(1.0, sc.ziekte_reductie_l3_pct / 100.0))
        soll_df.loc[l3_mask, "Ziek_u"] = soll_df.loc[l3_mask, "Ziek_u"].astype(float) * (1.0 - frac)

    if sc.extra_fte_l3 > 0:
        base_ing = soll_df.loc[l3_mask, "Ingeroosterd_u"].astype(float)
        soll_df.loc[l3_mask, "Ingeroosterd_u"] = base_ing + (sc.extra_fte_l3 / 4.0) * base_ing

    if sc.cross_train_u_mnd > 0:
        soll_df.loc[l3_mask, "Inval_u"] = soll_df.loc[l3_mask, "Inval_u"].astype(float) + sc.cross_train_u_mnd
        l2_mask = soll_df["Station"] == "Ketel"
        soll_df.loc[l2_mask, "Beschikbaar_u"] = (soll_df.loc[l2_mask, "Beschikbaar_u"].astype(float) - 0.5 * sc.cross_train_u_mnd).clip(lower=160.0)

    soll_df.loc[l3_mask, "Beschikbaar_u"] = (
        soll_df.loc[l3_mask, "Ingeroosterd_u"].astype(float)
        - soll_df.loc[l3_mask, "Ziek_u"].astype(float)
        - soll_df.loc[l3_mask, "Vakantie_u"].astype(float)
        + soll_df.loc[l3_mask, "Inval_u"].astype(float)
    ).clip(lower=80.0)

    # Eigen Plankenzagerij L0 (ontschorsen -> sorteren Ø -> zagen/schuren -> afwerking -> L1 Zagerij)
    teak_extra_u_mnd_gem = 0.0
    if sc.zelf_teak_zagen:
        # L0 verwerkt de Teak-planken tot planken 200x20x26 voor L1; plus eventuele extra op-maat zaaguren op L1
        afk_rows = soll_df[soll_df["Station"] == "Afkortzaag"].copy()
        teak_tafels = afk_rows["Tafels"].astype(float) * teak_share
        # L0 doorloopt 4 stappen (~35 min/Teak-tafel over hele L0-keten, gedekt door vast L0-budget in OF-2611-29)
        l0_req_h = (teak_tafels * 35.0) / 60.0
        l0_avail_h = afk_rows["Werkdagen"].astype(float) * 8.0 * 1.0 * 0.90
        l0_rows = afk_rows.copy()
        l0_rows["Station"] = "L0 Plankenzagerij"
        l0_rows["Ingeroosterd_u"] = afk_rows["Werkdagen"].astype(float) * 8.0
        l0_rows["Ziek_u"] = 0.0
        l0_rows["Vakantie_u"] = 0.0
        l0_rows["Inval_u"] = 0.0
        l0_rows["Beschikbaar_u"] = l0_avail_h
        l0_rows["Benodigd_u"] = l0_req_h
        l0_rows["Tafels"] = teak_tafels
        l0_rows["Bezetting_pct"] = 100.0 * l0_req_h / l0_avail_h.clip(lower=1.0)
        soll_df = pd.concat([soll_df, l0_rows], ignore_index=True)

        if sc.teak_extra_min_per_tafel > 0:
            saw_extra_h = (soll_df["Tafels"].astype(float) * teak_share * sc.teak_extra_min_per_tafel) / 60.0
            for mach_name, w_share in [("Afkortzaag", 0.5), ("Formaatzaag", 0.5), ("Zagerij L1 (personeel totaal)", 1.0)]:
                mm = soll_df["Station"] == mach_name
                soll_df.loc[mm, "Benodigd_u"] = soll_df.loc[mm, "Benodigd_u"].astype(float) + saw_extra_h[mm] * w_share
            teak_extra_u_mnd_gem = float(saw_extra_h[soll_df["Station"] == "Afkortzaag"].mean())

    if sc.zagerij_uitbreiden:
        for mach_name in ("Afkortzaag", "Formaatzaag", "CNC-frees", "Zagerij L1 (personeel totaal)"):
            mm = soll_df["Station"] == mach_name
            soll_df.loc[mm, "Beschikbaar_u"] = soll_df.loc[mm, "Beschikbaar_u"].astype(float) * 1.5
            soll_df.loc[mm, "Ingeroosterd_u"] = soll_df.loc[mm, "Ingeroosterd_u"].astype(float) * 1.5

    level_info = {"uren_verschoven_totaal": 0.0, "tafels_vooruit_totaal": 0.0, "max_buffer_tafels": 0.0, "shifts": []}
    if sc.vooruit_plannen:
        soll_df, level_info = _apply_level_scheduling(soll_df, target_pct=sc.target_level_pct)

    # Bereken ter vergelijking L3-wachttijd zonder parallelle baan (m=1) vs met parallelle baan (m=2)
    soll_1baan_df = _recompute_station_waits(soll_df, params, parallel_l3=False)
    soll_df = _recompute_station_waits(soll_df, params, parallel_l3=sc.parallel_l3)
    soll_l3 = soll_df[soll_df["Station"] == "Afwerking"]
    soll_piek_periode = str(soll_l3.loc[soll_l3["Bezetting_pct"].astype(float).idxmax(), "Periode"])
    l3_wacht_1baan_u = float(soll_1baan_df[(soll_1baan_df["Periode"] == soll_piek_periode) & (soll_1baan_df["Station"] == "Afwerking")]["Wachten_werk_u"].iloc[0])
    soll_route_piek = compute_partij_route_summary(soll_df, params, periode=soll_piek_periode)

    soll_spatial = evaluate_spatial_twin(ds, params, soll_items, growth_pct=sc.growth_pct, ref_periode=ist_piek_periode)
    shortage_df = compute_shortage_resize_table(soll_spatial)

    m2_per_tafel = params.avg_m2_per_partij / max(1.0, params.avg_tafels_per_partij)
    extra_voorraad_m2 = level_info["max_buffer_tafels"] * m2_per_tafel

    # Ziekte vs uitval (L3)
    l3_ing_tot = float(ist_l3["Ingeroosterd_u"].sum())
    l3_ziek_tot = float(ist_l3["Ziek_u"].sum())
    l3_vak_tot = float(ist_l3["Vakantie_u"].sum())
    l3_afwezig_pct = 100.0 * (l3_ziek_tot + l3_vak_tot) / max(1.0, l3_ing_tot)
    l3_ziek_pct = 100.0 * l3_ziek_tot / max(1.0, l3_ing_tot)
    l3_vak_pct = 100.0 * l3_vak_tot / max(1.0, l3_ing_tot)
    l3_afkeur_pct = float(params.afkeur_pct_per_stap.get("Afwerking", 0.27))

    # Marge- en Personeelskostenberekening (Week 4 verkoop + OF-2611-29 Teak + medewerkers.csv)
    ov = w4a.compute_overview_and_margin(ds.w4)
    g_mult = max(0.05, 1.0 + sc.growth_pct / 100.0)
    ist_omzet_jr = float(ov["omzet_cur"]) * g_mult
    ist_marge_jr = float(ov["marge_cur_eur"]) * g_mult
    ist_marge_pct = (100.0 * ist_marge_jr / ist_omzet_jr) if ist_omzet_jr > 0 else 0.0

    ink = w4a.compute_inkoop_analysis(ds.w4)
    tco_df = ink["tco_df"]
    teak_of29 = tco_df[(tco_df["Houtsoort"] == "Teak") & (tco_df["OfferteID"] == "OF-2611-29")]
    teak_cur = tco_df[(tco_df["Houtsoort"] == "Teak") & (tco_df["Is_huidig"])]
    base_planken = float(teak_of29["Behoefte_planken"].iloc[0]) if len(teak_of29) else 3200.0
    base_of29_plank_kost = float(teak_of29["Plankkosten_EUR"].iloc[0]) if len(teak_of29) else 116544.0
    base_of29_vast_afschr = float(teak_of29["Vaste_en_afschrijving_EUR"].iloc[0]) if len(teak_of29) else 87300.0
    base_cur_plank_kost = float(teak_cur["Plankkosten_EUR"].iloc[0]) if len(teak_cur) else 261303.0

    teak_planken_now = base_planken * g_mult
    if sc.zelf_teak_zagen:
        l0_plankkosten_jr = base_of29_plank_kost * g_mult
        # Vaste & afschrijvingskosten uit W4 OF-2611-29 (€87.300 bij 3.200 planken), schaalt mee met omzet/groei
        l0_vaste_afschr_jr = base_of29_vast_afschr * g_mult
        l0_tco_jr = l0_plankkosten_jr + l0_vaste_afschr_jr
        huidig_teak_tco_jr = base_cur_plank_kost * g_mult
        teak_besparing_jr = huidig_teak_tco_jr - l0_tco_jr
    else:
        l0_plankkosten_jr = 0.0
        l0_vaste_afschr_jr = 0.0
        l0_tco_jr = base_cur_plank_kost * g_mult
        teak_besparing_jr = 0.0

    mw = ds.w4.medewerkers
    l3_40u_row = mw[(mw["ProductielijnID"] == "L3") & (mw["Contracturen_per_week"] >= 39.0) & (~mw["Functie"].str.contains("voorman", case=False, na=False))]
    l3_bruto_fte = float(l3_40u_row["Bruto_maandsalaris_eur"].mean()) if not l3_40u_row.empty else 2460.0
    l1_bruto_fte = float(mw[mw["ProductielijnID"] == "L1"]["Bruto_maandsalaris_eur"].mean()) if len(mw[mw["ProductielijnID"] == "L1"]) else 2725.0

    # Vaste & afschrijvingskosten van L0 zitten reeds in l0_vaste_afschr_jr (OF-2611-29); hier alleen extra FTE L3 / L1-uitbreiding
    extra_loon_l3_mnd = sc.extra_fte_l3 * l3_bruto_fte * 1.32
    extra_loon_l1_mnd = (2.0 * l1_bruto_fte * 1.32) if sc.zagerij_uitbreiden else 0.0
    extra_personeelskosten_mnd = extra_loon_l3_mnd + extra_loon_l1_mnd
    extra_personeelskosten_jr = extra_personeelskosten_mnd * 12.0

    netto_marge_delta_jr = teak_besparing_jr - extra_personeelskosten_jr
    soll_marge_jr = ist_marge_jr + netto_marge_delta_jr
    soll_marge_pct = (100.0 * soll_marge_jr / ist_omzet_jr) if ist_omzet_jr > 0 else 0.0

    # Voetafdruk check L0 vs L1 (1,5x Zagerij L1)
    l1_m2 = sum(it.w * it.h for it in soll_items if it.id in ("afkortzaag", "formaatzaag", "cnc_frees"))
    l0_m2 = sum(it.w * it.h for it in soll_items if it.id.startswith("l0_"))

    return {
        "ist_monthly": ist_monthly,
        "soll_monthly": soll_df,
        "ist_piek_periode": ist_piek_periode,
        "soll_piek_periode": soll_piek_periode,
        "ist_route_piek": ist_route_piek,
        "soll_route_piek": soll_route_piek,
        "l3_wacht_1baan_u": l3_wacht_1baan_u,
        "ist_spatial": ist_spatial,
        "soll_spatial": soll_spatial,
        "soll_items": soll_items,
        "soll_layout_warnings": validate_layout(soll_items),
        "shortage_df": shortage_df,
        "level_info": level_info,
        "extra_voorraad_m2": extra_voorraad_m2,
        "teak_share": teak_share,
        "teak_extra_u_mnd": teak_extra_u_mnd_gem,
        "l0_m2": l0_m2,
        "l1_m2": l1_m2,
        "l3_ziek_u_jaar": l3_ziek_tot,
        "l3_vak_u_jaar": l3_vak_tot,
        "l3_ziek_pct": l3_ziek_pct,
        "l3_vak_pct": l3_vak_pct,
        "l3_uitval_pct": l3_afwezig_pct,
        "l3_afkeur_pct": l3_afkeur_pct,
        "l3_compensatie_pct": compute_uitval_compensatie_pct(l3_afwezig_pct),
        "l3_bruto_fte_eur": l3_bruto_fte,
        "l3_wg_fte_eur": l3_bruto_fte * 1.32,
        "l1_wg_fte_eur": l1_bruto_fte * 1.32,
        "extra_personeelskosten_mnd": extra_personeelskosten_mnd,
        "extra_personeelskosten_jaar": extra_personeelskosten_jr,
        "teak_besparing_jr": teak_besparing_jr,
        "teak_planken_now": teak_planken_now,
        "l0_plankkosten_jr": l0_plankkosten_jr,
        "l0_vaste_afschr_jr": l0_vaste_afschr_jr,
        "l0_tco_jr": l0_tco_jr,
        "ist_omzet_jr": ist_omzet_jr,
        "ist_marge_jr": ist_marge_jr,
        "ist_marge_pct": ist_marge_pct,
        "soll_marge_jr": soll_marge_jr,
        "soll_marge_pct": soll_marge_pct,
        "netto_marge_delta_jr": netto_marge_delta_jr,
    }
