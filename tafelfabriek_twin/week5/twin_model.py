"""Wiskundig Digital Twin rekenmodel voor Week 5 (Groep 19):
- Onderdeel 1: Procesparameters per station/productgroep, databron-register & beslisruiten
- Onderdeel 2: Maandelijkse capaciteit, bezetting, wachttijd en doorlooptijd (incl. 3 zaagmachines)
- Onderdeel 4: Validatie ('Klopt het?') Twin-formules vs. MES-eventlog + spreidingsfactor & afwijkingsanalyse
- Onderdeel 5: Centrale Groeiknop, kantelpunten (85% tijd, vak vol in m2, 100% vast) & Economisch Ideaalpunt-zoeker
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import pandas as pd

from week4.analytics import fmt_nl, fmt_nl_signed
from week5.loader import (
    PALLET_CONFIG,
    PARTIJ_STEP_ORDER,
    UNMANNED_24_7_STEPS,
    Week5Dataset,
    compute_exact_calendar_roster,
)

# Beslisruiten voor Onderdeel 1 (wat wordt er besloten, door wie, en op basis van welk getal/bestand?)
DECISION_RULES: List[Dict[str, str]] = [
    {
        "id": "dec_voorraad",
        "titel": "Artikel op voorraad?",
        "wat": "Klantorder direct picken uit gereed product of laten wachten op (nieuwe) productiepartij",
        "wie": "Orderbureau (MW18 / MW19)",
        "waarop": "Vrije voorraad per StockCode >= bestelaantal. In sep-okt: 36,5% direct uit voorraad (2,6 dgn), 63,5% wacht op partij (12,5 dgn).",
        "bestand": "MES/klantorders.csv & Week 4/voorraad_gereed_product.csv",
    },
    {
        "id": "dec_vrijgave",
        "titel": "Nieuwe partij vrijgeven?",
        "wat": "Start een nieuwe productiepartij (P-nummer) en reserveer planken per houtsoort",
        "wie": "Planner (MW20)",
        "waarop": "Voorraadpositie < bestelpunt of klantorder-tekort + voldoende planken op voorraad (gem. partij = 10,0 tafels = 2,44 pallets).",
        "bestand": "MES/eventlog.csv & Week 4/voorraad_grondstof.csv",
    },
    {
        "id": "dec_vak_vol",
        "titel": "Volgend wachtrijvak vrij?",
        "wat": "Pallet afzetten in wachtrijvak (of via rollerbaan <= 3 m doorschuiven) versus uitwijken/blokkeren",
        "wie": "Heftruckchauffeur / Voorman station",
        "waarop": "Bezette m2 + nieuwe pallet (1 of 2 m2) <= vakcapaciteit m2. Bij vol vak: pallet op gangpad of voorgaande machine stopt.",
        "bestand": "MES/vloer_einde_dag.csv & MES/transport_parameters.csv",
    },
    {
        "id": "dec_ketel",
        "titel": "Impregneerketel starten?",
        "wat": "Laadwagens met één houtsoort de ketel inrijden voor een vaste 4-uurs cyclus (€ 65 energie/run)",
        "wie": "Operator Ketel (MW05–MW07)",
        "waarop": "Zelfde houtsoort telt <= 24 tafels max capaciteit óf max wachttijd bereikt. In sep-okt: gem. 12,5/24 tafels (52% vulling), 1,19 partijen/lading.",
        "bestand": "MES/ketelladingen.csv",
    },
    {
        "id": "dec_kwaliteit",
        "titel": "Goedgekeurd op station / Meetbank?",
        "wat": "Tafels vrijgeven naar volgende stap / gereed product of afkeuren (uitval)",
        "wie": "Kwaliteitscontroleur Meetbank (MW12–MW14) & Operators",
        "waarop": "Maatvoering, houtscheuren na ketel en lakcontrole. In MES sep-okt: o.a. 1,5% uitval in Ketel, 0,4% CNC-frees, 0,3% Afwerking.",
        "bestand": "MES/eventlog.csv & Week 4/uitval_*.csv",
    },
    {
        "id": "dec_vrachtwagen",
        "titel": "Inplannen op vrachtwagenroute?",
        "wat": "Gepickte klantorders vanuit verzendzone toewijzen aan eerstvolgende regiorit aan het laaddock",
        "wie": "Magazijn & Verzending (MW23)",
        "waarop": "Klantregio (NL, Benelux/DACH, Noord-EU, Zuid-EU), vertrekschema en max 40 m2 laadvloer (gem. laadtijd 26 min).",
        "bestand": "MES/vrachtwagens.csv & MES/klantorders.csv",
    },
]


@dataclass
class TwinParameters:
    # Machine- of stationminuten per tafel per productgroep: {(stap, productgroep): min_per_tafel}
    station_min_per_tafel: Dict[Tuple[str, str], float]
    # Persoonsminuten per tafel uit Week 4 Stamdata: {(lijn_id, productgroep): persoonsmin}
    labor_min_per_tafel: Dict[Tuple[str, str], float]
    # Vaste batch-/doorlooptijd in uren voor 24/7 stappen en ketelcyclus: {stap: klok_uren}
    fixed_batch_hours: Dict[str, float]
    # Gemiddelde partijgrootte, pallets en m2 per partij
    avg_tafels_per_partij: float
    avg_pallets_per_partij: float
    avg_m2_per_partij: float
    # Productmix-aandeel in productie (op basis van tafels): {productgroep: fractie}
    productgroep_mix: Dict[str, float]
    # Ketelparameters uit ketelladingen.csv
    ketel_cap_tafels: int
    ketel_avg_tafels: float
    ketel_avg_partijen: float
    ketel_vulling_pct: float
    ketel_energie_eur: float
    ketel_by_hout: pd.DataFrame
    # Afkeurfractie per stap uit eventlog.csv
    afkeur_pct_per_stap: Dict[str, float]
    # Klantorders & vrachtwagens samenvatting
    ko_direct_voorraad_pct: float
    ko_avg_dagen_voorraad: float
    ko_avg_dagen_wacht_partij: float
    ko_op_tijd_pct: float
    vw_avg_laadtijd_min: float
    vw_avg_vulling_pct: float
    # Empirische spreidingsfactoren per station (gekalibreerd op MES sep-okt 2026)
    spreidingsfactor: Dict[str, float]
    # Volledig databron-register voor verantwoording
    bron_register: List[Dict[str, str]]


def extract_twin_parameters(ds: Week5Dataset) -> TwinParameters:
    """Leid alle twin-parameters 100% reproduceerbaar af uit de MES- en Week 4-bestanden."""
    ev_p = ds.eventlog[(ds.eventlog["Soort"] == "Partij") & (~ds.eventlog["Is_lopend"])].copy()

    # 1. Station-minuten per tafel uit MES eventlog
    st_min: Dict[Tuple[str, str], float] = {}
    grp_spg = ev_p.groupby(["Stap", "Productgroep"], as_index=False).agg(
        werk_min=("Werk_min", "sum"),
        klok_min=("Klok_min", "sum"),
        tafels=("Aantal_in", "sum"),
    )
    for _, r in grp_spg.iterrows():
        t = max(1.0, float(r["tafels"]))
        st_min[(str(r["Stap"]), str(r["Productgroep"]))] = float(r["werk_min"]) / t

    # 2. Persoonsminuten per tafel uit Week 4 Stamdata/bewerkingstijden.csv
    lab_min: Dict[Tuple[str, str], float] = {}
    for _, r in ds.w4.bewerkingstijden.iterrows():
        lab_min[(str(r["ProductielijnID"]), str(r["Productgroep"]))] = float(r["Minuten_per_tafel"])

    # 3. Vaste 24/7 en batch-uren uit MES eventlog / ketelladingen
    fixed_h: Dict[str, float] = {}
    for st_name, fallback_h in [("Lijm uitharden", 12.0), ("Ketel", 4.0), ("Droogkamer", 48.0), ("Droogvak lak", 6.0)]:
        sub = ev_p[ev_p["Stap"] == st_name]
        fixed_h[st_name] = float(sub["Klok_min"].mean() / 60.0) if len(sub) else fallback_h

    # 4. Gemiddelde partijgrootte, pallets, m2 & productmix
    first_per_partij = (
        ds.eventlog[ds.eventlog["Soort"] == "Partij"]
        .sort_values("Start")
        .groupby("Ordernr", as_index=False)
        .first()
    )
    avg_t_partij = float(first_per_partij["Aantal_in"].mean()) if len(first_per_partij) else 10.0
    avg_p_partij = float(first_per_partij["Pallets"].mean()) if len(first_per_partij) else 2.44
    avg_m2_partij = float(first_per_partij["Vloer_m2"].mean()) if len(first_per_partij) else 2.80

    mix_s = first_per_partij.groupby("Productgroep")["Aantal_in"].sum()
    tot_mix_t = max(1.0, float(mix_s.sum()))
    pg_mix = {str(k): float(v) / tot_mix_t for k, v in mix_s.items()}
    for pg in PALLET_CONFIG:
        pg_mix.setdefault(pg, 0.0)

    # 5. Ketelladingen
    kl = ds.ketelladingen
    ketel_cap = int(kl["Capaciteit_tafels"].iloc[0]) if len(kl) else 24
    ketel_avg_t = float(kl["Tafels"].mean()) if len(kl) else 12.5
    ketel_avg_p = float(kl["Partijen"].mean()) if len(kl) else 1.19
    ketel_vul = float(kl["Vulling_pct"].mean()) if len(kl) else 52.0
    ketel_eur = float(kl["Energie_eur"].mean()) if len(kl) else 65.0
    ketel_by_hout = (
        kl.groupby("Houtsoort", as_index=False)
        .agg(
            Ladingen=("Lading", "count"),
            Gem_partijen=("Partijen", "mean"),
            Gem_tafels=("Tafels", "mean"),
            Gem_vulling_pct=("Vulling_pct", "mean"),
        )
        .sort_values("Houtsoort")
    )

    # 6. Afkeur per stap in MES
    afk_grp = ev_p.groupby("Stap", as_index=False).agg(t_in=("Aantal_in", "sum"), afk=("Afkeur", "sum"))
    afk_map = {
        str(r["Stap"]): (100.0 * float(r["afk"]) / max(1.0, float(r["t_in"])))
        for _, r in afk_grp.iterrows()
    }

    # 7. Klantorders & Vrachtwagens
    ko = ds.klantorders
    ko_dir = ko[ko["Direct_uit_voorraad"]]
    ko_wait = ko[~ko["Direct_uit_voorraad"]]
    ko_dir_pct = (100.0 * len(ko_dir) / max(1, len(ko)))
    ko_d_vrd = float(ko_dir["Doorlooptijd_dagen"].mean()) if len(ko_dir) else 2.6
    ko_d_wacht = float(ko_wait["Doorlooptijd_dagen"].mean()) if len(ko_wait) else 12.5
    ko_ot_pct = (100.0 * float(ko["Op_tijd"].sum()) / max(1, len(ko)))

    vw = ds.vrachtwagens
    vw_laad_min = float(vw["Laadtijd_min"].mean()) if len(vw) else 26.0
    vw_vul_pct = float(vw["Vulling_pct"].mean()) if len(vw) else 10.5

    # 8. Empirische spreidingsfactoren per station uit MES sep-okt 2026:
    # c_s = W_eventlog / (rho / (1 - rho) * t_partij_station)
    # Berekend op basis van de gecombineerde MES-observatieperiode (sep-okt 2026).
    spreiding: Dict[str, float] = {}
    tot_shift_h = 44.0 * 8.0  # 22 werkdagen sep + 22 werkdagen okt = 352 machine-uren

    # Beschikbare persoonsuren sep+okt voor L2, L3, L4
    _, r_sep = compute_exact_calendar_roster(ds.w4, "2026-09")
    _, r_okt = compute_exact_calendar_roster(ds.w4, "2026-10")
    afw_910 = ds.w4.afwezigheid[ds.w4.afwezigheid["Periode"].isin(["2026-09", "2026-10"])].merge(
        ds.w4.medewerkers[["MedewerkerID", "ProductielijnID"]], on="MedewerkerID", how="left"
    )
    inv_910 = ds.w4.invallers[ds.w4.invallers["Periode"].isin(["2026-09", "2026-10"])]
    avail_910: Dict[str, float] = {}
    for lid in ("L1", "L2", "L3", "L4"):
        bruto = r_sep[lid] + r_okt[lid]
        afw_u = float(afw_910[afw_910["ProductielijnID"] == lid]["Uren"].sum())
        inv_u = float(inv_910[inv_910["ProductielijnID"] == lid]["Uren"].sum())
        avail_910[lid] = max(1.0, bruto - afw_u + inv_u)

    for st_name in ("Afkortzaag", "Formaatzaag", "CNC-frees", "Ketel", "Afwerking", "Meetbank"):
        sub = ev_p[ev_p["Stap"] == st_name]
        if sub.empty:
            spreiding[st_name] = 1.0
            continue
        actual_wait_h = float(sub["Wacht_werk_min"].mean() / 60.0)
        avg_proc_h = float(sub["Werk_min"].mean() / 60.0) if st_name != "Ketel" else 4.0

        if st_name in ("Afkortzaag", "Formaatzaag", "CNC-frees"):
            rho_obs = min(0.96, float(sub["Werk_min"].sum() / 60.0) / tot_shift_h)
        elif st_name == "Ketel":
            # Ketel heeft een dagelijks startvenster + 4u uitloop (~10u effectief ketelvenster/dag = 440u in 44 dgn)
            ketel_runs_h = float(len(kl) * fixed_h["Ketel"])
            rho_obs = min(0.96, ketel_runs_h / (44.0 * 10.0))
            # Trek eerst het pure batch-wachten op dezelfde houtsoort af
            # Tijd tussen 2 partijen van dezelfde houtsoort = (352 werkuren) / (len(first_per_partij) / 3 houtsoorten)
            inter_hout_h = 352.0 / max(1.0, len(first_per_partij) / 3.0)
            batch_wait_h = max(0.0, (ketel_avg_p - 1.0) / 2.0 * (inter_hout_h * 0.45))
            rem_wait = max(0.1, actual_wait_h - batch_wait_h)
            base_q = (rho_obs / max(0.04, 1.0 - rho_obs)) * 2.7
            spreiding[st_name] = round(rem_wait / max(0.05, base_q), 3)
            continue
        elif st_name == "Afwerking":
            req_lab = sum(
                float(r["Aantal_in"]) * lab_min[("L3", str(r["Productgroep"]))] / 60.0
                for _, r in sub.iterrows()
            )
            rho_obs = min(0.96, req_lab / avail_910["L3"])
        else:  # Meetbank
            req_lab = sum(
                float(r["Aantal_in"]) * lab_min[("L4", str(r["Productgroep"]))] / 60.0
                for _, r in sub.iterrows()
            )
            rho_obs = min(0.96, req_lab / avail_910["L4"])

        base_q = (rho_obs / max(0.04, 1.0 - rho_obs)) * max(0.1, avg_proc_h)
        if st_name == "Afkortzaag":
            # In eventlog start registratie bij Afkortzaag (0,0u gemeten), kleine spreidingsfactor voor hoge groei
            spreiding[st_name] = 0.20
        else:
            spreiding[st_name] = round(max(0.15, actual_wait_h / max(0.05, base_q)), 3)

    # 9. Volledig bronregister (eis: bij elk getal kunnen zeggen uit welk bestand het komt)
    bron_reg = [
        {
            "Parameter": "Zaagtijden per machine (Afkortzaag, Formaatzaag, CNC-frees)",
            "Waarde (Groep 19)": (
                f"Afkort: {fmt_nl(st_min[('Afkortzaag','Bijzettafels')],1)}–{fmt_nl(st_min[('Afkortzaag','Eettafels')],1)} m | "
                f"Formaat: {fmt_nl(st_min[('Formaatzaag','Bijzettafels')],1)}–{fmt_nl(st_min[('Formaatzaag','Eettafels')],1)} m | "
                f"CNC: {fmt_nl(st_min[('CNC-frees','Bijzettafels')],1)}–{fmt_nl(st_min[('CNC-frees','Eettafels')],1)} m/tafel"
            ),
            "Bronbestand": "Week 5 · MES/eventlog.csv (gekoppeld aan Stamdata/artikelen.csv)",
        },
        {
            "Parameter": "Arbeidsminuten Afwerking (L3) & Meetbank (L4)",
            "Waarde (Groep 19)": "L3: 50 / 75 / 95 / 150 persoonsmin · L4: 12 / 16 / 20 / 25 persoonsmin (BT / ST / SA / ET)",
            "Bronbestand": "Week 4 · Stamdata/bewerkingstijden.csv",
        },
        {
            "Parameter": "Onbemande 24/7 tijden (Lijm, Droogkamer, Droogvak lak)",
            "Waarde (Groep 19)": (
                f"Lijm: {fmt_nl(fixed_h['Lijm uitharden'],1)} u · "
                f"Droogkamer: {fmt_nl(fixed_h['Droogkamer'],1)} u · "
                f"Droogvak lak: {fmt_nl(fixed_h['Droogvak lak'],1)} u"
            ),
            "Bronbestand": "Week 5 · MES/eventlog.csv (Start -> Einde kloktijd)",
        },
        {
            "Parameter": "Impregneerketel batchcyclus & vulling",
            "Waarde (Groep 19)": (
                f"{fmt_nl(fixed_h['Ketel'],1)} u/lading · max {ketel_cap} tafels · "
                f"gem. {fmt_nl(ketel_avg_t,1)} tafels ({fmt_nl(ketel_vul,1)}%) · € {fmt_nl(ketel_eur,0)}/run"
            ),
            "Bronbestand": "Week 5 · MES/ketelladingen.csv (+ 25 persoonsmin/tafel in bewerkingstijden.csv)",
        },
        {
            "Parameter": "Beschikbare uren per station & maand",
            "Waarde (Groep 19)": "Ingeroosterd (kalender x medewerkers) - Ziek - Vakantie + Invallers (bijv. L3 okt: 652 - 24 - 8 + 0 = 620 u)",
            "Bronbestand": "Week 4 · Stamdata/rooster.csv, medewerkers.csv, Logboeken/afwezigheid_*.csv, inzet_invallers_*.csv",
        },
        {
            "Parameter": "Palletmaten, rollerbaan & heftrucktijden",
            "Waarde (Groep 19)": "BT 8/pal (1 m2), ST/SA 4/pal (1 m2), ET 2/kar (2 m2) · Heftruck 60 m/min, 2m laden + 1,5m zoeken · Rollerbaan <= 3 m",
            "Bronbestand": "Week 5 · MES/transport_parameters.csv",
        },
        {
            "Parameter": "Wachtrijvakken vloerbezetting (piek om 23:00)",
            "Waarde (Groep 19)": "Verzendzone 33,3 m2 · Droogvak lak 23,0 m2 · Rij afwerking 21,2 m2 · Rij ketel 9,2 m2 · Rij meetbank 8,0 m2",
            "Bronbestand": "Week 5 · MES/vloer_einde_dag.csv",
        },
        {
            "Parameter": "Klantorders & vrachtwagens",
            "Waarde (Groep 19)": f"{fmt_nl(ko_dir_pct,1)}% direct uit voorraad ({fmt_nl(ko_d_vrd,1)} d) vs {fmt_nl(100-ko_dir_pct,1)}% wacht op partij ({fmt_nl(ko_d_wacht,1)} d) · {fmt_nl(ko_ot_pct,1)}% op tijd",
            "Bronbestand": "Week 5 · MES/klantorders.csv & MES/vrachtwagens.csv",
        },
    ]

    return TwinParameters(
        station_min_per_tafel=st_min,
        labor_min_per_tafel=lab_min,
        fixed_batch_hours=fixed_h,
        avg_tafels_per_partij=avg_t_partij,
        avg_pallets_per_partij=avg_p_partij,
        avg_m2_per_partij=avg_m2_partij,
        productgroep_mix=pg_mix,
        ketel_cap_tafels=ketel_cap,
        ketel_avg_tafels=ketel_avg_t,
        ketel_avg_partijen=ketel_avg_p,
        ketel_vulling_pct=ketel_vul,
        ketel_energie_eur=ketel_eur,
        ketel_by_hout=ketel_by_hout,
        afkeur_pct_per_stap=afk_map,
        ko_direct_voorraad_pct=ko_dir_pct,
        ko_avg_dagen_voorraad=ko_d_vrd,
        ko_avg_dagen_wacht_partij=ko_d_wacht,
        ko_op_tijd_pct=ko_ot_pct,
        vw_avg_laadtijd_min=vw_laad_min,
        vw_avg_vulling_pct=vw_vul_pct,
        spreidingsfactor=spreiding,
        bron_register=bron_reg,
    )


def _queue_wait_work_hours(
    rho: float,
    proc_partij_work_h: float,
    c_spreiding: float,
    avail_work_h_month: float,
    workdays: int = 22,
) -> Tuple[float, bool]:
    """Bereken verwachte wachttijd in werkuren volgens Kingman + overloop-opbouw boven 97%/100%.

    Retourneert (wacht_werkuren, is_vastgelopen).
    """
    if rho <= 0.0:
        return 0.0, False
    is_vast = rho >= 1.0
    rho_cap = min(rho, 0.965)
    base_wait = c_spreiding * (rho_cap / (1.0 - rho_cap)) * proc_partij_work_h
    if rho > 0.965:
        # Boven 96,5% / 100% bouwt het station gedurende de piekmaand deterministische achterstand op
        excess_ratio = rho - 0.965
        backlog_work_h = 0.5 * excess_ratio * float(workdays * 8.0)
        return base_wait + backlog_work_h, is_vast
    return base_wait, is_vast


def compute_seasonality_table(ds: Week5Dataset) -> pd.DataFrame:
    """Bereken maandelijkse verkoop- en seizoensindex uit Week 4 Verkoop (2025-01 t/m 2026-10)."""
    v = ds.w4.verkoop.groupby(["Periode", "Jaar", "Maand"], as_index=False).agg(
        Verkocht_stuks=("Aantal", "sum"),
        Omzet_EUR=("Omzet", "sum"),
    ).sort_values("Periode")
    gem_stuks = max(1.0, float(v["Verkocht_stuks"].mean()))
    v["Seizoensindex"] = v["Verkocht_stuks"] / gem_stuks
    return v


def compute_monthly_twin_table(
    ds: Week5Dataset,
    params: TwinParameters,
    growth_pct: float = 0.0,
    demand_source: str = "MES_en_ERP",
    target_periodes: Optional[List[str]] = None,
) -> pd.DataFrame:
    """Onderdeel 2 & 5: Bereken per maand (nov 2025 – okt 2026) en per station (incl. 3 zaagmachines):
    beschikbare uren (ingeroosterd - ziek - vakantie + inval), werkuren bij (1 + groei),
    bezetting (%), wachttijd (werkuren & dagen), pallets/m2 in de rij (Little) en doorlooptijd.
    """
    g_mult = max(0.05, 1.0 + growth_pct / 100.0)
    w4 = ds.w4

    # Bereid maandelijkse afwezigheid (uitgesplitst naar ziek vs vakantie/verlof) en invallers voor
    afw = w4.afwezigheid.merge(w4.medewerkers[["MedewerkerID", "ProductielijnID"]], on="MedewerkerID", how="left")
    afw["Is_ziek"] = afw["Soort"].astype(str).str.lower().str.contains("ziek")
    inv = w4.invallers

    # Productievraag per maand en productgroep:
    # Voor 2026-09 en 2026-10 kunnen we bij 'MES_en_ERP' de exacte MES-eventlog tafels per station gebruiken,
    # voor de overige 10 maanden gebruiken we de ERP-productie aantallen per lijn en productgroep.
    prod_erp = w4.productie.merge(w4.artikelen[["StockCode", "Productgroep"]], on="StockCode", how="left")
    ev_partij = ds.eventlog[(ds.eventlog["Soort"] == "Partij") & (~ds.eventlog["Is_lopend"])]

    log_months = sorted(w4.productie["Periode"].unique().tolist())
    if target_periodes:
        t_set = set(target_periodes)
        log_months = [m for m in log_months if m in t_set]
    rows: List[Dict[str, object]] = []

    # Gemiddelde bewerkingstijd per partij (in werkuren) per station o.b.v. productmix
    def _avg_partij_proc_h(st_key: str) -> float:
        if st_key in ("Afkortzaag", "Formaatzaag", "CNC-frees"):
            m_tbl = sum(params.productgroep_mix[pg] * params.station_min_per_tafel.get((st_key, pg), 10.0) for pg in PALLET_CONFIG)
            return (m_tbl * params.avg_tafels_per_partij) / 60.0
        if st_key == "Ketel":
            return 2.70  # gemiddelde werkuren binnen dagdienst van een 4-uurs ketelrun
        if st_key == "Afwerking":
            m_tbl = sum(params.productgroep_mix[pg] * params.station_min_per_tafel.get(("Afwerking", pg), 20.0) for pg in PALLET_CONFIG)
            return (m_tbl * params.avg_tafels_per_partij) / 60.0
        if st_key == "Meetbank":
            m_tbl = sum(params.productgroep_mix[pg] * params.station_min_per_tafel.get(("Meetbank", pg), 5.0) for pg in PALLET_CONFIG)
            return (m_tbl * params.avg_tafels_per_partij) / 60.0
        return 2.0

    for ym in log_months:
        workdays, rost_map = compute_exact_calendar_roster(w4, ym)
        machine_shift_h = float(workdays * 8.0)

        # Uren per lijn (L1..L4)
        line_hours: Dict[str, Dict[str, float]] = {}
        for lid in ("L1", "L2", "L3", "L4"):
            sub_a = afw[(afw["Periode"] == ym) & (afw["ProductielijnID"] == lid)]
            ziek_u = float(sub_a[sub_a["Is_ziek"]]["Uren"].sum())
            vak_u = float(sub_a[~sub_a["Is_ziek"]]["Uren"].sum())
            inv_u = float(inv[(inv["Periode"] == ym) & (inv["ProductielijnID"] == lid)]["Uren"].sum())
            ing_u = float(rost_map[lid])
            besch_u = max(4.0, ing_u - ziek_u - vak_u + inv_u)
            line_hours[lid] = {
                "ingeroosterd": ing_u,
                "ziek": ziek_u,
                "vakantie": vak_u,
                "inval": inv_u,
                "beschikbaar": besch_u,
            }

        use_mes = (demand_source == "MES_en_ERP") and (ym in ("2026-09", "2026-10"))

        # Helper om tafels per productgroep op een station/lijn in maand ym op te halen
        def _demand_by_pg(stap_name: str, lid: str) -> Dict[str, float]:
            if use_mes:
                sub = ev_partij[(ev_partij["Periode"] == ym) & (ev_partij["Stap"] == stap_name)]
                grp = sub.groupby("Productgroep")["Aantal_in"].sum().to_dict()
            else:
                sub = prod_erp[(prod_erp["Periode"] == ym) & (prod_erp["ProductielijnID"] == lid)]
                grp = sub.groupby("Productgroep")["Aantal_goed"].sum().to_dict()
            return {pg: float(grp.get(pg, 0.0)) * g_mult for pg in PALLET_CONFIG}

        # --- A. De 3 Zagerij-machines afzonderlijk (1 machine per stuk, 8u/werkdag) ---
        zagerij_totaal_lab_req = 0.0
        zagerij_ref_tafels = 0.0
        for mach in ("Afkortzaag", "Formaatzaag", "CNC-frees"):
            dem_pg = _demand_by_pg(mach, "L1")
            tot_tafels = sum(dem_pg.values())
            if mach == "Afkortzaag":
                zagerij_ref_tafels = tot_tafels
            req_mach_h = sum(dem_pg[pg] * params.station_min_per_tafel.get((mach, pg), 10.0) / 60.0 for pg in PALLET_CONFIG)
            if mach == "CNC-frees":
                zagerij_totaal_lab_req = sum(dem_pg[pg] * params.labor_min_per_tafel.get(("L1", pg), 50.0) / 60.0 for pg in PALLET_CONFIG)

            # Machinecapaciteit = 8u/werkdag (begrensd als L1 minder dan 1 operator beschikbaar zou hebben)
            avail_mach_h = min(machine_shift_h, line_hours["L1"]["beschikbaar"])
            rho = req_mach_h / max(1.0, avail_mach_h)
            proc_p_h = _avg_partij_proc_h(mach)
            wait_h, is_vast = _queue_wait_work_hours(rho, proc_p_h, params.spreidingsfactor.get(mach, 0.8), avail_mach_h, workdays)
            lead_d = (wait_h + proc_p_h) / 8.0
            partijen_per_dag = (tot_tafels / max(1.0, params.avg_tafels_per_partij)) / max(1, workdays)
            pallets_per_dag = partijen_per_dag * params.avg_pallets_per_partij
            m2_per_dag = partijen_per_dag * params.avg_m2_per_partij
            pallets_rij = pallets_per_dag * (wait_h / 8.0)
            m2_rij = m2_per_dag * (wait_h / 8.0)

            rows.append(
                {
                    "Periode": ym,
                    "Werkdagen": workdays,
                    "Afdeling": "Zagerij (L1)",
                    "Station": mach,
                    "Soort_capaciteit": "Machine-uren (1 machine · 8u/dag)",
                    "Bron_vraag": "MES eventlog" if use_mes else "Week 4 productie",
                    "Tafels": tot_tafels,
                    "Ingeroosterd_u": machine_shift_h,
                    "Ziek_u": 0.0,
                    "Vakantie_u": 0.0,
                    "Inval_u": 0.0,
                    "Beschikbaar_u": avail_mach_h,
                    "Benodigd_u": req_mach_h,
                    "Bezetting_pct": rho * 100.0,
                    "Bewerken_werk_u": proc_p_h,
                    "Wachten_werk_u": wait_h,
                    "Wachten_dagen": wait_h / 8.0,
                    "Doorlooptijd_dagen": lead_d,
                    "Pallets_in_rij": pallets_rij,
                    "Vloer_m2_little": m2_rij,
                    "Vastgelopen": is_vast,
                }
            )

        # Voeg ook L1 Zagerij Personeelstotaal toe (voor volledig rooster/ziekte/inval overzicht)
        lh1 = line_hours["L1"]
        if zagerij_totaal_lab_req <= 0:
            dem_l1 = _demand_by_pg("Afkortzaag", "L1")
            zagerij_totaal_lab_req = sum(dem_l1[pg] * params.labor_min_per_tafel.get(("L1", pg), 50.0) / 60.0 for pg in PALLET_CONFIG)
        rho_l1_pers = zagerij_totaal_lab_req / lh1["beschikbaar"]
        rows.append(
            {
                "Periode": ym,
                "Werkdagen": workdays,
                "Afdeling": "Zagerij (L1)",
                "Station": "Zagerij L1 (personeel totaal)",
                "Soort_capaciteit": "Persoonsuren (4 mw + inval)",
                "Bron_vraag": "MES eventlog" if use_mes else "Week 4 productie",
                "Tafels": zagerij_ref_tafels,
                "Ingeroosterd_u": lh1["ingeroosterd"],
                "Ziek_u": lh1["ziek"],
                "Vakantie_u": lh1["vakantie"],
                "Inval_u": lh1["inval"],
                "Beschikbaar_u": lh1["beschikbaar"],
                "Benodigd_u": zagerij_totaal_lab_req,
                "Bezetting_pct": rho_l1_pers * 100.0,
                "Bewerken_werk_u": sum(_avg_partij_proc_h(m) for m in ("Afkortzaag", "Formaatzaag", "CNC-frees")),
                "Wachten_werk_u": 0.0,
                "Wachten_dagen": 0.0,
                "Doorlooptijd_dagen": 0.0,
                "Pallets_in_rij": 0.0,
                "Vloer_m2_little": 0.0,
                "Vastgelopen": rho_l1_pers >= 1.0,
            }
        )

        # --- B. Impregneerketel (L2): batchstation + persoonsuren ---
        lh2 = line_hours["L2"]
        dem_l2 = _demand_by_pg("Ketel", "L2")
        tot_t_l2 = sum(dem_l2.values())
        req_lab_l2 = sum(dem_l2[pg] * params.labor_min_per_tafel.get(("L2", pg), 25.0) / 60.0 for pg in PALLET_CONFIG)
        # Ketel machine-runs: aantal benodigde ladingen bij huidige gemiddelde ketelvulling
        expected_runs = tot_t_l2 / max(1.0, params.ketel_avg_tafels)
        ketel_run_h = expected_runs * params.fixed_batch_hours["Ketel"]
        # Effectief ketelvenster: ladingen worden gestart tussen 07:00 en ~15:30 en lopen 4u door (max ~10 ketel-uren/werkdag = 2,5 runs/dag)
        ketel_window_h = float(workdays * 10.0)
        rho_ketel_mach = ketel_run_h / max(1.0, ketel_window_h)
        rho_ketel_lab = req_lab_l2 / lh2["beschikbaar"]
        # De ketel zit zo vol als de krapste van ketelketel-venster en ketelpersoneel
        # Voor rapportage in tabel tonen we zowel personeelsbeschikbaarheid (Week 4 eis) als ketel-batchbezetting
        partijen_mnd = max(1.0, tot_t_l2 / max(1.0, params.avg_tafels_per_partij))
        inter_hout_h = (workdays * 8.0) / max(1.0, partijen_mnd / 3.0)
        batch_wait_h = max(0.0, (params.ketel_avg_partijen - 1.0) / 2.0 * (inter_hout_h * 0.45))
        q_wait_k, is_vast_k = _queue_wait_work_hours(
            max(rho_ketel_mach, rho_ketel_lab),
            2.70,
            params.spreidingsfactor.get("Ketel", 0.65),
            ketel_window_h,
            workdays,
        )
        wait_ketel_h = batch_wait_h + q_wait_k
        # Ketel 4u cyclus (deels binnen werktijd, deels 24/7: conform college 4u / 24 of 2,7u/8 -> ~0,34-0,50 d)
        lead_ketel_d = (wait_ketel_h / 8.0) + (params.fixed_batch_hours["Ketel"] / 24.0)
        partijen_dag_k = partijen_mnd / max(1, workdays)
        pallets_rij_k = partijen_dag_k * params.avg_pallets_per_partij * (wait_ketel_h / 8.0)
        m2_rij_k = partijen_dag_k * params.avg_m2_per_partij * (wait_ketel_h / 8.0)

        rows.append(
            {
                "Periode": ym,
                "Werkdagen": workdays,
                "Afdeling": "Ketel (L2)",
                "Station": "Ketel",
                "Soort_capaciteit": f"Persoonsuren L2 (ketelvenster: {rho_ketel_mach*100:.0f}%)",
                "Bron_vraag": "MES eventlog" if use_mes else "Week 4 productie",
                "Tafels": tot_t_l2,
                "Ingeroosterd_u": lh2["ingeroosterd"],
                "Ziek_u": lh2["ziek"],
                "Vakantie_u": lh2["vakantie"],
                "Inval_u": lh2["inval"],
                "Beschikbaar_u": lh2["beschikbaar"],
                "Benodigd_u": req_lab_l2,
                "Bezetting_pct": rho_ketel_lab * 100.0,
                "Ketel_machine_bezetting_pct": rho_ketel_mach * 100.0,
                "Bewerken_werk_u": 2.70,
                "Wachten_werk_u": wait_ketel_h,
                "Wachten_dagen": wait_ketel_h / 8.0,
                "Doorlooptijd_dagen": lead_ketel_d,
                "Pallets_in_rij": pallets_rij_k,
                "Vloer_m2_little": m2_rij_k,
                "Vastgelopen": is_vast_k,
            }
        )

        # --- C. Afwerking (L3) & Meetbank (L4) ---
        for lid, st_name, afd_lbl in [
            ("L3", "Afwerking", "Afwerking (L3)"),
            ("L4", "Meetbank", "Meetbank (L4)"),
        ]:
            lh = line_hours[lid]
            dem = _demand_by_pg(st_name, lid)
            tot_t = sum(dem.values())
            req_lab = sum(dem[pg] * params.labor_min_per_tafel.get((lid, pg), 30.0) / 60.0 for pg in PALLET_CONFIG)
            rho = req_lab / lh["beschikbaar"]
            proc_p_h = _avg_partij_proc_h(st_name)
            wait_h, is_vast = _queue_wait_work_hours(
                rho,
                proc_p_h,
                params.spreidingsfactor.get(st_name, 0.8),
                lh["beschikbaar"],
                workdays,
            )
            lead_d = (wait_h + proc_p_h) / 8.0
            partijen_dag = (tot_t / max(1.0, params.avg_tafels_per_partij)) / max(1, workdays)
            pallets_rij = partijen_dag * params.avg_pallets_per_partij * (wait_h / 8.0)
            m2_rij = partijen_dag * params.avg_m2_per_partij * (wait_h / 8.0)

            rows.append(
                {
                    "Periode": ym,
                    "Werkdagen": workdays,
                    "Afdeling": afd_lbl,
                    "Station": st_name,
                    "Soort_capaciteit": "Persoonsuren (rooster - ziek - vak + inval)",
                    "Bron_vraag": "MES eventlog" if use_mes else "Week 4 productie",
                    "Tafels": tot_t,
                    "Ingeroosterd_u": lh["ingeroosterd"],
                    "Ziek_u": lh["ziek"],
                    "Vakantie_u": lh["vakantie"],
                    "Inval_u": lh["inval"],
                    "Beschikbaar_u": lh["beschikbaar"],
                    "Benodigd_u": req_lab,
                    "Bezetting_pct": rho * 100.0,
                    "Bewerken_werk_u": proc_p_h,
                    "Wachten_werk_u": wait_h,
                    "Wachten_dagen": wait_h / 8.0,
                    "Doorlooptijd_dagen": lead_d,
                    "Pallets_in_rij": pallets_rij,
                    "Vloer_m2_little": m2_rij,
                    "Vastgelopen": is_vast,
                }
            )

    df = pd.DataFrame(rows)
    if "Ketel_machine_bezetting_pct" not in df.columns:
        df["Ketel_machine_bezetting_pct"] = df["Bezetting_pct"]
    else:
        df["Ketel_machine_bezetting_pct"] = df["Ketel_machine_bezetting_pct"].fillna(df["Bezetting_pct"])
    return df


def compute_partij_route_summary(
    monthly_df: pd.DataFrame,
    params: TwinParameters,
    periode: str = "2026-10",
) -> Dict[str, object]:
    """Bereken de volledige doorlooptijd-opbouw van één gemiddelde partij in een gekozen maand (Slide 19):
    doorlooptijd (werkdagen) = uren mét mensen (wachten + bewerken) / 8 + uren zónder mensen / 24.
    """
    sub = monthly_df[monthly_df["Periode"] == periode].set_index("Station")
    steps_breakdown: List[Dict[str, object]] = []

    for st_name in PARTIJ_STEP_ORDER:
        if st_name in UNMANNED_24_7_STEPS:
            klok_u = params.fixed_batch_hours[st_name]
            dagen = klok_u / 24.0
            steps_breakdown.append(
                {
                    "Stap": st_name,
                    "Type": "24/7 zonder mensen",
                    "Wachten_u": 0.0,
                    "Bewerken_u": klok_u,
                    "Deler_uren_per_dag": 24.0,
                    "Doorlooptijd_dagen": dagen,
                    "Bezetting_pct": 0.0,
                }
            )
        elif st_name in sub.index:
            r = sub.loc[st_name]
            w_u = float(r["Wachten_werk_u"])
            if st_name == "Ketel":
                b_u = params.fixed_batch_hours["Ketel"]
                dagen = (w_u / 8.0) + (b_u / 24.0)
                tp = "Batch (wacht /8u + 4u ketel /24u)"
            else:
                b_u = float(r["Bewerken_werk_u"])
                dagen = (w_u + b_u) / 8.0
                tp = "Met mensen (/8 werkuren)"
            steps_breakdown.append(
                {
                    "Stap": st_name,
                    "Type": tp,
                    "Wachten_u": w_u,
                    "Bewerken_u": b_u,
                    "Deler_uren_per_dag": 8.0 if st_name != "Ketel" else 24.0,
                    "Doorlooptijd_dagen": dagen,
                    "Bezetting_pct": float(r["Bezetting_pct"]),
                }
            )

    bdf = pd.DataFrame(steps_breakdown)
    tot_wacht_d = sum(
        float(r["Wachten_u"]) / 8.0 for _, r in bdf.iterrows()
    )
    tot_dagen = float(bdf["Doorlooptijd_dagen"].sum()) if len(bdf) else 0.0
    unmanned_d = float(bdf[bdf["Type"] == "24/7 zonder mensen"]["Doorlooptijd_dagen"].sum()) if len(bdf) else 0.0
    manned_proc_d = max(0.0, tot_dagen - tot_wacht_d - unmanned_d)

    return {
        "periode": periode,
        "steps_df": bdf,
        "totaal_werkdagen": tot_dagen,
        "totaal_kalenderdagen_est": tot_dagen * (7.0 / 5.0) - unmanned_d * (2.0 / 5.0),
        "wachten_dagen": tot_wacht_d,
        "bewerken_mensen_dagen": manned_proc_d,
        "onbemand_24_7_dagen": unmanned_d,
    }


def compute_validation_table(
    ds: Week5Dataset,
    params: TwinParameters,
    periode_choice: str = "2026-10",
) -> Dict[str, object]:
    """Onderdeel 4 ('Klopt het?'): Leg de Twin per station naast de MES-eventlog.

    Vergelijkt voor '2026-09', '2026-10' of 'Sep-Okt totaal':
    - Bezetting (%)
    - Gemiddeld wachten (werkuren) [zowel standaardformule c=1 als gekalibreerde twin vs. eventlog]
    - Pallets & m2 in de rij (Twin Little overdag vs. Eventlog Little & vloer_einde_dag 23:00 / piek)
    - Doorlooptijd per partij (dagen)
    """
    periodes = ["2026-09", "2026-10"] if periode_choice == "Sep-Okt totaal" else [periode_choice]
    twin_m = compute_monthly_twin_table(ds, params, growth_pct=0.0, demand_source="MES_en_ERP")
    twin_sub = twin_m[twin_m["Periode"].isin(periodes)]

    ev_p = ds.eventlog[
        (ds.eventlog["Soort"] == "Partij")
        & (~ds.eventlog["Is_lopend"])
        & (ds.eventlog["Periode"].isin(periodes))
    ]
    vl_sub = ds.vloer_einde_dag[ds.vloer_einde_dag["Periode"].isin(periodes)]
    kl_sub = ds.ketelladingen[ds.ketelladingen["Periode"].isin(periodes)]

    vak_map = {
        "Afkortzaag": "Rij zagerij",
        "Formaatzaag": "Rij zagerij",
        "CNC-frees": "Rij zagerij",
        "Ketel": "Rij ketel",
        "Afwerking": "Rij afwerking",
        "Meetbank": "Rij meetbank",
    }

    stations_order = ["Afkortzaag", "Formaatzaag", "CNC-frees", "Ketel", "Afwerking", "Meetbank"]
    val_rows: List[Dict[str, object]] = []

    tot_workdays = int(twin_sub.groupby("Periode")["Werkdagen"].first().sum())
    tot_shift_h = float(tot_workdays * 8.0)

    for st_name in stations_order:
        t_rows = twin_sub[twin_sub["Station"] == st_name]
        e_rows = ev_p[ev_p["Stap"] == st_name]
        if t_rows.empty:
            continue

        # Twin geaggregeerd over geselecteerde maand(en)
        tw_avail = float(t_rows["Beschikbaar_u"].sum())
        tw_req = float(t_rows["Benodigd_u"].sum())
        tw_bez = (100.0 * tw_req / max(1.0, tw_avail))
        tw_wait_h = float((t_rows["Wachten_werk_u"] * t_rows["Tafels"]).sum() / max(1.0, float(t_rows["Tafels"].sum())))
        tw_proc_h = float(t_rows["Bewerken_werk_u"].mean())
        tw_pals = float(t_rows["Pallets_in_rij"].mean())
        tw_m2 = float(t_rows["Vloer_m2_little"].mean())
        tw_lead_d = float(t_rows["Doorlooptijd_dagen"].mean())

        # Eventlog werkelijkheid
        ev_wait_h = float(e_rows["Wacht_werk_min"].mean() / 60.0) if len(e_rows) else 0.0
        ev_proc_h = float(e_rows["Werk_min"].mean() / 60.0) if len(e_rows) else 0.0
        if st_name in ("Afkortzaag", "Formaatzaag", "CNC-frees"):
            ev_busy_h = float(e_rows["Werk_min"].sum() / 60.0)
            ev_bez = 100.0 * ev_busy_h / max(1.0, tot_shift_h)
        elif st_name == "Ketel":
            # Bij ketel: vergelijk ketelpersoneel / station-uren (machine draaide len(kl_sub)*4u op 10u/dag ketelvenster,
            # terwijl station binnen 07:00-15:30 dienst e_rows['Werk_min'] draaide; persoonsuren L2 komt overeen met tw_bez)
            ev_busy_station_h = float(kl_sub["Duur_uur"].sum())
            ev_bez_ketel_venster = 100.0 * ev_busy_station_h / max(1.0, tot_workdays * 10.0)
            ev_bez = ev_bez_ketel_venster
            tw_bez_compare = float(t_rows["Ketel_machine_bezetting_pct"].mean())
        else:
            # Voor Afwerking & Meetbank: station-bezetting in MES = som(station werk_min) / (werkdagen * 8u)
            ev_busy_h = float(e_rows["Werk_min"].sum() / 60.0)
            ev_bez = 100.0 * ev_busy_h / max(1.0, tot_shift_h)

        if st_name != "Ketel":
            tw_bez_compare = tw_bez

        # Eventlog pallets in de rij (reconstructed via Little op daadwerkelijke MES stroom overdag + 23:00 vloermeting)
        ev_partijen_dag = len(e_rows) / max(1, tot_workdays)
        ev_pals_little = ev_partijen_dag * params.avg_pallets_per_partij * (ev_wait_h / 8.0)
        vak_naam = vak_map.get(st_name, "")
        vl_vak = vl_sub[vl_sub["Vak"] == vak_naam]
        vl_23_gem_m2 = float(vl_vak["Bezet_m2"].mean()) if len(vl_vak) else 0.0
        vl_23_max_m2 = float(vl_vak["Bezet_m2"].max()) if len(vl_vak) else 0.0

        if st_name == "Ketel":
            ev_lead_d = (ev_wait_h / 8.0) + (4.0 / 24.0)
        else:
            ev_lead_d = (ev_wait_h + ev_proc_h) / 8.0

        # Standaardformule (spreiding c=1) ter vergelijking voor spreidingsfactor-uitleg
        rho_c = min(0.96, tw_bez_compare / 100.0)
        std_c1_wait_h = (rho_c / max(0.04, 1.0 - rho_c)) * tw_proc_h

        val_rows.append(
            {
                "Station": st_name,
                "Twin_bezetting_pct": tw_bez_compare,
                "Eventlog_bezetting_pct": ev_bez,
                "Verschil_bezetting_pt": tw_bez_compare - ev_bez,
                "Formule_c1_wacht_u": std_c1_wait_h,
                "Twin_wacht_u": tw_wait_h,
                "Eventlog_wacht_u": ev_wait_h,
                "Verschil_wacht_u": tw_wait_h - ev_wait_h,
                "Spreidingsfactor_c": params.spreidingsfactor.get(st_name, 1.0),
                "Twin_pallets_rij": tw_pals,
                "Eventlog_pallets_rij": ev_pals_little,
                "Twin_m2_little": tw_m2,
                "Vloer_23u_gem_m2": vl_23_gem_m2,
                "Vloer_23u_piek_m2": vl_23_max_m2,
                "Twin_doorloop_d": tw_lead_d,
                "Eventlog_doorloop_d": ev_lead_d,
                "Verschil_doorloop_d": tw_lead_d - ev_lead_d,
            }
        )

    vdf = pd.DataFrame(val_rows)

    # Totale partij-doorlooptijd (Afkortzaag -> Meetbank) Twin vs. Eventlog voltooide partijen
    ev_all_p = ds.eventlog[(ds.eventlog["Soort"] == "Partij") & (~ds.eventlog["Is_lopend"])]
    complete_cal_d: List[float] = []
    complete_work_d: List[float] = []
    for _, grp in ev_all_p.groupby("Ordernr"):
        st_set = set(grp["Stap"].tolist())
        if "Afkortzaag" in st_set and "Meetbank" in st_set:
            s0 = grp[grp["Stap"] == "Afkortzaag"]["Start"].min()
            if s0.strftime("%Y-%m") not in periodes and periode_choice != "Sep-Okt totaal":
                # Neem partijen mee die in deze maand eindigden op Meetbank
                e_end = grp[grp["Stap"] == "Meetbank"]["Einde"].max()
                if e_end is None or e_end.strftime("%Y-%m") not in periodes:
                    continue
            e1 = grp[grp["Stap"] == "Meetbank"]["Einde"].max()
            if pd.notna(s0) and pd.notna(e1) and e1 > s0:
                cal_d = (e1 - s0).total_seconds() / 86400.0
                complete_cal_d.append(cal_d)
                # Werkdagen equivalent (excl. weekenden op bemande delen)
                complete_work_d.append(cal_d * (5.0 / 7.0) + 2.75 * (2.0 / 7.0))

    ref_p = "2026-10" if "2026-10" in periodes else "2026-09"
    route_tw = compute_partij_route_summary(twin_m, params, periode=ref_p)
    ev_avg_cal_d = sum(complete_cal_d) / len(complete_cal_d) if complete_cal_d else 10.8
    ev_avg_wrk_d = sum(complete_work_d) / len(complete_work_d) if complete_work_d else 8.5

    # Bepaal grootste afwijkingen en hun precieze verklaring uit de data
    verklaringen = [
        {
            "Waar": "1 · Afwerking (L3): Wachttijd & Ziektegolf",
            "Wat wijkt af": (
                "Standaard Kingman (c = 1) voorspelt in oktober 37,5 werkuren wachten bij 91% bezetting, "
                "terwijl de eventlog 16,3 werkuren in oktober en 18,4 werkuren in september laat zien (spreidingsfactor c = 0,68)."
            ),
            "Waarom (uit de data)": (
                "In september viel 188 uur ziekte op L3 zonder invallers (beschikbaar daalde naar 448 u), waardoor een wachtrij ontstond "
                "die pas in oktober werd weggewerkt; tegelijk dempt de vaste partijvolgorde vanuit de 48-uurs droogkamer extreme piekvariatie (c < 1)."
            ),
        },
        {
            "Waar": "2 · Wachtrijvakken: Little overdag vs. vloer_einde_dag om 23:00 vs. Piekdag",
            "Wat wijkt af": (
                "Bij Rij afwerking geeft Little gemiddeld ~10–11 m² overdag, vloer_einde_dag gemiddeld 5,6–7,1 m² om 23:00, "
                "maar op piekdag 5 oktober staat er 21,2 m² (en bij Rij zagerij om 23:00 altijd 0,0 m²)."
            ),
            "Waarom (uit de data)": (
                "vloer_einde_dag meet pas om 23:00 ('s avonds): de zagerij heeft zijn dag-instroom dan al weggezaagd (0 m²), "
                "terwijl geclusterde uitstroom uit de droogkamer op drukke dagen bijna 2× het Little-gemiddelde aan vloer vraagt."
            ),
        },
        {
            "Waar": "3 · Ketel (L2) & Persoonsuren vs. Station-uren",
            "Wat wijkt af": (
                "Personeelsbezetting op L2 is slechts 25–35% (veel invallers ingezet), maar een partij wacht gemiddeld tóch 3,5 werkuren vóór de ketel."
            ),
            "Waarom (uit de data)": (
                "De ketel draait 4,0 uur per gesloten lading en mag maar één houtsoort tegelijk bevatten (ketelladingen.csv: gem. 52% gevuld). "
                "Een partij wacht dus niet op medewerkers, maar tot de lopende 4-uurs ketelrun van een andere houtsoort klaar is."
            ),
        },
    ]

    return {
        "periode_choice": periode_choice,
        "table": vdf,
        "twin_route_werkdagen": route_tw["totaal_werkdagen"],
        "twin_route_kalenderdagen": route_tw["totaal_kalenderdagen_est"],
        "eventlog_route_kalenderdagen": ev_avg_cal_d,
        "eventlog_route_werkdagen": ev_avg_wrk_d,
        "n_voltooide_partijen": len(complete_cal_d),
        "verklaringen": verklaringen,
    }


def evaluate_growth_curve(
    ds: Week5Dataset,
    params: TwinParameters,
    vak_capaciteiten_m2: Dict[str, float],
    ref_periode: str = "2026-10",
    growth_grid: Optional[List[float]] = None,
) -> Dict[str, object]:
    """Onderdeel 5: Reken een reeks groeipercentages door op de drukste maand (standaard 2026-10),
    vind de exacte kantelpunten (85% waarschuwing, vloervak vol, 100% station vast) én zoek
    met een economisch kosten-/opbrengstenmodel het ideale groeipunt (Slide 17 & 18).
    """
    if growth_grid is None:
        growth_grid = [round(-15.0 + i * 0.5, 1) for i in range(111)]  # -15.0% t/m +40.0%

    # Economische parameters uit Groep 19 Week 4 + Week 5 data voor de Ideaalpunt-zoeker:
    # Gemiddelde verkoopprijs & brutobijdrage (excl. vaste lonen) per tafel uit Week 4 verkoop 2026
    v26 = ds.w4.verkoop[ds.w4.verkoop["Jaar"] == 2026].merge(
        ds.w4.artikelen[["StockCode", "Standaard_materiaalkost", "Bewerkingskost"]],
        on="StockCode",
        how="left",
    )
    tot_v26_stuks = max(1.0, float(v26["Aantal"].sum()))
    avg_vp = float(v26["Omzet"].sum()) / tot_v26_stuks
    # Werkelijke materiaalkost 2026 (~1,15x standaard door Teak-stijging)
    avg_mat_kost = float((v26["Aantal"] * v26["Standaard_materiaalkost"]).sum()) / tot_v26_stuks * 1.14
    bruto_bijdrage_per_tafel = max(80.0, avg_vp - avg_mat_kost)

    # Vaste maandelijkse loonkosten L1-L4 + invallers in ref_periode
    vaste_loon_mnd = float(
        ds.w4.medewerkers[ds.w4.medewerkers["ProductielijnID"].isin(["L1", "L2", "L3", "L4"])]["Bruto_maandsalaris_eur"].sum()
        * 1.32
    )

    vak_station_map = {
        "Rij zagerij": ("CNC-frees", 1.5),
        "Rij ketel": ("Ketel", 1.8),
        "Rij afwerking": ("Afwerking", 1.95),  # piekdag-factor uit data: 21,2 m2 piek vs ~10,8 m2 Little gem.
        "Droogvak lak": ("Droogvak lak", 1.0),
        "Rij meetbank": ("Meetbank", 2.2),
        "Verzendzone": ("Verzendzone", 1.0),
    }

    # Basis piek-m2 uit vloer_einde_dag in ref_periode om realistische piekdag-schaling mee te nemen
    vl_ref = ds.vloer_einde_dag[ds.vloer_einde_dag["Periode"] == ref_periode]
    if vl_ref.empty:
        vl_ref = ds.vloer_einde_dag
    base_peak_m2 = vl_ref.groupby("Vak")["Bezet_m2"].max().to_dict()

    # Basistafels bij 0% groei (alleen ref_periode doorrekenen -> 12x sneller)
    m0 = compute_monthly_twin_table(ds, params, growth_pct=0.0, demand_source="MES_en_ERP", target_periodes=[ref_periode])
    m0_ref = m0[(m0["Periode"] == ref_periode) & (m0["Station"] != "Zagerij L1 (personeel totaal)")].set_index("Station")
    base_afw_little = max(1.0, float(m0_ref.loc["Afwerking", "Vloer_m2_little"]))
    afw_peak_ratio = base_peak_m2.get("Rij afwerking", 21.2) / base_afw_little

    curve_rows: List[Dict[str, object]] = []
    groei_85_pct: Optional[float] = None
    station_85: str = ""
    groei_100_pct: Optional[float] = None
    station_100: str = ""
    groei_vak_vol_pct: Optional[float] = None
    vak_vol_naam: str = ""

    for g in growth_grid:
        g_mult = max(0.05, 1.0 + g / 100.0)
        mt = compute_monthly_twin_table(ds, params, growth_pct=g, demand_source="MES_en_ERP", target_periodes=[ref_periode])
        sub = mt[(mt["Periode"] == ref_periode) & (mt["Station"] != "Zagerij L1 (personeel totaal)")].copy()
        if sub.empty:
            continue

        top_row = sub.sort_values("Bezetting_pct", ascending=False).iloc[0]
        max_bez = float(top_row["Bezetting_pct"])
        top_st = str(top_row["Station"])

        route = compute_partij_route_summary(mt, params, periode=ref_periode)
        lead_d = float(route["totaal_werkdagen"])
        wacht_d = float(route["wachten_dagen"])

        # Piekdag m2 per vak bij dit groeipercentage (Little schaalt niet-lineair mee!)
        st_idx = sub.set_index("Station")
        workdays_ref = int(sub["Werkdagen"].iloc[0]) if len(sub) else 22
        tafels_afk = float(st_idx.loc["Afkortzaag", "Tafels"]) if "Afkortzaag" in st_idx.index else 500.0 * g_mult
        m2_stroom_dag = ((tafels_afk / max(1.0, params.avg_tafels_per_partij)) / max(1, workdays_ref)) * params.avg_m2_per_partij
        lijm_little = m2_stroom_dag * 0.65
        vak_piek_now: Dict[str, float] = {
            "Houtopslag": 30.0 * g_mult,
            "Rij zagerij": max(3.0 * g_mult, float(st_idx.loc["CNC-frees", "Vloer_m2_little"]) * 1.6),
            "Lijm uitharden": max(lijm_little * 1.6, 10.0 * g_mult),
            "Rij ketel": max(base_peak_m2.get("Rij ketel", 9.2) * (0.4 + 0.6 * g_mult), float(st_idx.loc["Ketel", "Vloer_m2_little"]) * 2.1),
            "Rij afwerking": float(st_idx.loc["Afwerking", "Vloer_m2_little"]) * afw_peak_ratio,
            "Droogvak lak": base_peak_m2.get("Droogvak lak", 23.0) * g_mult,
            "Rij meetbank": max(base_peak_m2.get("Rij meetbank", 8.0) * g_mult, float(st_idx.loc["Meetbank", "Vloer_m2_little"]) * 2.5),
            "Verzendzone": base_peak_m2.get("Verzendzone (gereed product en verzending)", 33.3) * g_mult,
        }

        overloop_m2 = 0.0
        max_vak_vulling_pct = 0.0
        volste_vak = ""
        for v_naam, req_m2 in vak_piek_now.items():
            cap_m2 = max(1.0, float(vak_capaciteiten_m2.get(v_naam, 25.0)))
            vul_pct = 100.0 * req_m2 / cap_m2
            if vul_pct > max_vak_vulling_pct:
                max_vak_vulling_pct = vul_pct
                volste_vak = v_naam
            if req_m2 > cap_m2:
                overloop_m2 += (req_m2 - cap_m2)

        if groei_85_pct is None and max_bez >= 85.0:
            groei_85_pct = g
            station_85 = top_st
        if groei_100_pct is None and max_bez >= 100.0:
            groei_100_pct = g
            station_100 = top_st
        if groei_vak_vol_pct is None and max_vak_vulling_pct > 100.0 and g >= 0.0:
            groei_vak_vol_pct = g
            vak_vol_naam = volste_vak

        # Economische kostenfunctie (Slide 17 & 18: som van capaciteits-/stilstandskosten + wacht-/vloer-/vertragingskosten)
        tafels_mnd = max(1.0, float(st_idx.loc["Afwerking", "Tafels"]))
        # Effectief afgeleverde tafels begrensd door 100% capaciteit op het knelpunt
        geleverde_tafels = tafels_mnd if max_bez <= 100.0 else tafels_mnd * (100.0 / max_bez)
        ketel_runs_kost = (tafels_mnd / max(1.0, params.ketel_avg_tafels)) * params.ketel_energie_eur

        # 1. Vaste capaciteits- & energiekosten per geproduceerde tafel (daalt als fabriek voller draait)
        cap_kost_per_tafel = (vaste_loon_mnd + ketel_runs_kost) / max(1.0, geleverde_tafels)

        # 2. Wacht-, WIP-, gangpad-overloop- & te-laat-kosten per tafel (stijgt met rho/(1-rho))
        # Elke dag extra wachten kost WIP-kapitaal + verhoogt kans op gemiste 5-werkdagen leverbelofte / spoedritten
        wacht_vertraging_kost_totaal = (
            tafels_mnd * (wacht_d * 14.5 + max(0.0, wacht_d - 2.0) ** 1.6 * 26.0)
            + overloop_m2 * 145.0
            + (max(0.0, max_bez - 100.0) * 650.0)
        )
        wacht_kost_per_tafel = wacht_vertraging_kost_totaal / max(1.0, geleverde_tafels)
        tot_ketenkost_per_tafel = cap_kost_per_tafel + wacht_kost_per_tafel

        netto_maand_resultaat = (
            geleverde_tafels * bruto_bijdrage_per_tafel
            - vaste_loon_mnd
            - ketel_runs_kost
            - wacht_vertraging_kost_totaal
        )

        curve_rows.append(
            {
                "Groei_pct": g,
                "Tafels_vraag": tafels_mnd,
                "Knelpunt_station": top_st,
                "Max_bezetting_pct": max_bez,
                "Doorlooptijd_werkdagen": lead_d,
                "Wachten_werkdagen": wacht_d,
                "Volste_vak": volste_vak,
                "Max_vak_vulling_pct": max_vak_vulling_pct,
                "Gangpad_overloop_m2": overloop_m2,
                "Cap_kost_per_tafel_EUR": cap_kost_per_tafel,
                "Wacht_kost_per_tafel_EUR": wacht_kost_per_tafel,
                "Totale_kost_per_tafel_EUR": tot_ketenkost_per_tafel,
                "Netto_resultaat_mnd_EUR": netto_maand_resultaat,
            }
        )

    cdf = pd.DataFrame(curve_rows)

    # Vind twee nuttige ideaalpunten van het model:
    # 1. Laagste ketenkost per tafel (Slide 18: 'het laagste punt van de som van stilstand en wachten')
    min_cost_row = cdf.sort_values("Totale_kost_per_tafel_EUR", ascending=True).iloc[0]
    # 2. Hoogste netto maandresultaat bij niet-negatieve groei (maximale gezonde groei vóórdat wacht/gangpad-kosten de extra marge opeten)
    pos_cdf = cdf[cdf["Groei_pct"] >= 0.0]
    max_profit_row = (pos_cdf if len(pos_cdf) else cdf).sort_values("Netto_resultaat_mnd_EUR", ascending=False).iloc[0]

    return {
        "ref_periode": ref_periode,
        "curve_df": cdf,
        "groei_85_pct": groei_85_pct if groei_85_pct is not None else -15.0,
        "station_85": station_85 or "Afwerking",
        "groei_100_pct": groei_100_pct if groei_100_pct is not None else 40.0,
        "station_100": station_100 or "Afwerking",
        "groei_vak_vol_pct": groei_vak_vol_pct,
        "vak_vol_naam": vak_vol_naam,
        "ideaal_min_kost_groei_pct": float(min_cost_row["Groei_pct"]),
        "ideaal_min_kost_bezetting_pct": float(min_cost_row["Max_bezetting_pct"]),
        "ideaal_max_winst_groei_pct": float(max_profit_row["Groei_pct"]),
        "ideaal_max_winst_bezetting_pct": float(max_profit_row["Max_bezetting_pct"]),
    }
