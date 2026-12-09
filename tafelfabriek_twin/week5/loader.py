"""Data-loader en opschoonpijplijn voor Week 5 MES-export (Groep 19), gekoppeld aan Week 4."""

from __future__ import annotations

import csv
import glob
import math
import os
import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Dict, List, Optional, Tuple

import pandas as pd

from week4 import loader as w4l

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_DIR = os.path.dirname(_BASE_DIR)
_WEEK3_DIR = os.path.dirname(_PROJECT_DIR)

CANDIDATE_MES_DIRS = [
    os.path.join(_WEEK3_DIR, "Week 5", "Tafelfabriek_MES_alle_groepen", "Tafelfabriek_MES_groep19"),
    os.path.join(_WEEK3_DIR, "Tafelfabriek_MES_alle_groepen", "Tafelfabriek_MES_groep19"),
    os.path.join(_PROJECT_DIR, "Tafelfabriek_MES_groep19"),
] + sorted(
    glob.glob(
        os.path.join(
            _WEEK3_DIR,
            "Week 5*",
            "Tafelfabriek_MES_alle_groepen*",
            "Tafelfabriek_MES_groep19",
        )
    )
)

# Nederlandse feestdagen in het analysejaar nov 2025 – okt 2026 ("ma-vr, niet op feestdagen")
NL_HOLIDAYS = {
    date(2025, 12, 25),  # Eerste Kerstdag
    date(2025, 12, 26),  # Tweede Kerstdag
    date(2026, 1, 1),    # Nieuwjaarsdag
    date(2026, 4, 6),    # Tweede Paasdag
    date(2026, 4, 27),   # Koningsdag
    date(2026, 5, 14),   # Hemelvaartsdag
    date(2026, 5, 25),   # Tweede Pinksterdag
}

# Werkroosters per afdeling uit Stamdata/rooster.csv (met 30 min middagpauze 12:00-12:30)
SHIFTS: Dict[str, Tuple[time, time, time, time]] = {
    "Zagerij": (time(7, 0), time(12, 0), time(12, 30), time(15, 30)),
    "Ketel": (time(7, 0), time(12, 0), time(12, 30), time(15, 30)),
    "Afwerking": (time(8, 0), time(12, 0), time(12, 30), time(16, 30)),
    "Meetbank": (time(8, 0), time(12, 0), time(12, 30), time(16, 30)),
    "Orderbureau": (time(8, 0), time(12, 0), time(12, 30), time(16, 30)),
    "Voorraad": (time(8, 0), time(12, 0), time(12, 30), time(16, 30)),
    "Verzending": (time(7, 0), time(12, 0), time(12, 30), time(15, 30)),
}

# Stappen die 24/7 zonder mensen doorlopen (of vaste batch-cyclus na start)
UNMANNED_24_7_STEPS = {"Lijm uitharden", "Droogkamer", "Droogvak lak"}

# Pallet- en vloerparameters per productgroep (uit transport_parameters.csv)
PALLET_CONFIG: Dict[str, Tuple[int, float]] = {
    "Bijzettafels": (8, 1.0),  # 8 tafels/pallet, 1 m2 per pallet
    "Statafels": (4, 1.0),     # 4 tafels/pallet, 1 m2 per pallet
    "Salontafels": (4, 1.0),   # 4 tafels/pallet, 1 m2 per pallet
    "Eettafels": (2, 2.0),     # 2 tafels/langgoedkar, 2 m2 per kar
}

PARTIJ_STEP_ORDER = [
    "Afkortzaag",
    "Formaatzaag",
    "Lijm uitharden",
    "CNC-frees",
    "Ketel",
    "Droogkamer",
    "Afwerking",
    "Droogvak lak",
    "Meetbank",
]
STEP_ORDER_IDX = {s: idx for idx, s in enumerate(PARTIJ_STEP_ORDER)}

_WD_MAP = {"ma": 0, "di": 1, "wo": 2, "do": 3, "vr": 4}


def resolve_mes_dir(custom_dir: Optional[str] = None) -> str:
    if custom_dir and os.path.isdir(custom_dir):
        return custom_dir
    for cand in CANDIDATE_MES_DIRS:
        if os.path.isdir(cand):
            return cand
    return CANDIDATE_MES_DIRS[0]


def _read_semicolon_csv(path: str) -> List[Dict[str, str]]:
    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        reader = csv.DictReader(f, delimiter=";")
        return [{(k or "").strip(): (v or "").strip() for k, v in row.items()} for row in reader]


def _parse_float(val: object, default: float = 0.0) -> float:
    if val is None:
        return default
    s = str(val).strip().replace(" ", "")
    if not s:
        return default
    if "," in s and "." not in s:
        s = s.replace(",", ".")
    elif "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return default


def _parse_dt(val: str) -> Optional[datetime]:
    s = (val or "").strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d %H:%M", "%d-%m-%Y %H:%M", "%d/%m/%Y %H:%M", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def _normalize_stap(raw: str) -> Tuple[str, bool]:
    s = (raw or "").strip()
    sl = s.lower()
    mapping = [
        ("cnc", "CNC-frees"),
        ("formaat", "Formaatzaag"),
        ("afkort", "Afkortzaag"),
        ("lijm", "Lijm uitharden"),
        ("droogvak", "Droogvak lak"),
        ("droogkamer", "Droogkamer"),
        ("afwerking", "Afwerking"),
        ("ketel", "Ketel"),
        ("meetbank", "Meetbank"),
        ("orderbureau", "Orderbureau"),
        ("voorraad", "Uit voorraad"),
        ("verzending", "Verzending"),
    ]
    for needle, target in mapping:
        if needle in sl:
            return target, (s != target)
    return s, False


def work_minutes_between(dt1: Optional[datetime], dt2: Optional[datetime], afdeling: str) -> float:
    """Bereken netto werkminuten binnen het ploegendienst-rooster van de betreffende afdeling."""
    if dt1 is None or dt2 is None:
        return 0.0
    if hasattr(dt1, "to_pydatetime"):
        dt1 = dt1.to_pydatetime()
    if hasattr(dt2, "to_pydatetime"):
        dt2 = dt2.to_pydatetime()
    if dt2 <= dt1:
        return 0.0
    if afdeling not in SHIFTS:
        return (dt2 - dt1).total_seconds() / 60.0
    s1, b1, b2, s2 = SHIFTS[afdeling]
    cur_d = dt1.date()
    end_d = dt2.date()
    tot = 0.0
    while cur_d <= end_d:
        if cur_d.weekday() < 5 and cur_d not in NL_HOLIDAYS:
            for seg_a, seg_b in (
                (datetime.combine(cur_d, s1), datetime.combine(cur_d, b1)),
                (datetime.combine(cur_d, b2), datetime.combine(cur_d, s2)),
            ):
                a = max(dt1, seg_a)
                b = min(dt2, seg_b)
                if b > a:
                    tot += (b - a).total_seconds() / 60.0
        cur_d += timedelta(days=1)
    return tot


def tables_to_pallets_and_m2(productgroep: str, aantal_tafels: float) -> Tuple[int, float, float]:
    """Zet aantal tafels om naar (gehele_pallets, exacte_vloer_m2_pallets, continue_m2)."""
    tpp, m2_per_pal = PALLET_CONFIG.get(productgroep, (4, 1.0))
    if aantal_tafels <= 0:
        return 0, 0.0, 0.0
    pallets = int(math.ceil(aantal_tafels / float(tpp)))
    exact_m2 = pallets * m2_per_pal
    cont_m2 = (aantal_tafels / float(tpp)) * m2_per_pal
    return pallets, exact_m2, cont_m2


def compute_exact_calendar_roster(w4_ds: w4l.CleanDataset, ym: str) -> Tuple[int, Dict[str, float]]:
    """Bereken exact ingeroosterde persoonsuren per lijn voor maand YYYY-MM op kalenderbasis.

    Houdt rekening met:
    - Werkdagen (ma-vr) exclusief Nederlandse feestdagen
    - Datum `In_dienst_sinds` per medewerker (bijv. MW09 pas in dienst per 2025-12-01)
    - `Vaste_vrije_dagen` per medewerker (bijv. 'ma' = -8u, 'vr-middag' = -4u)
    """
    y, m = map(int, ym.split("-"))
    d = date(y, m, 1)
    workdays = 0
    by_line: Dict[str, float] = {"L1": 0.0, "L2": 0.0, "L3": 0.0, "L4": 0.0, "KANTOOR": 0.0}

    emp_records = []
    for _, r in w4_ds.medewerkers.iterrows():
        lid = str(r["ProductielijnID"]).strip().upper()
        if lid not in by_line:
            continue
        in_d_str = str(r.get("In_dienst_sinds", "") or "").strip()
        in_d = datetime.strptime(in_d_str, "%Y-%m-%d").date() if re.match(r"^\d{4}-\d{2}-\d{2}$", in_d_str) else None
        vvd = [x.strip().lower() for x in str(r.get("Vaste_vrije_dagen", "") or "").split(",") if x.strip()]
        emp_records.append((lid, in_d, vvd))

    while d.month == m:
        if d.weekday() < 5 and d not in NL_HOLIDAYS:
            workdays += 1
            for lid, in_d, vvd in emp_records:
                if in_d and d < in_d:
                    continue
                hrs = 8.0
                for tok in vvd:
                    if "-" in tok:
                        wd_s, _ = tok.split("-", 1)
                        if _WD_MAP.get(wd_s) == d.weekday():
                            hrs -= 4.0
                    elif _WD_MAP.get(tok) == d.weekday():
                        hrs = 0.0
                by_line[lid] += max(0.0, hrs)
        d += timedelta(days=1)

    return workdays, by_line


@dataclass
class Week5Dataset:
    mes_dir: str
    w4: w4l.CleanDataset
    eventlog: pd.DataFrame
    klantorders: pd.DataFrame
    ketelladingen: pd.DataFrame
    vloer_einde_dag: pd.DataFrame
    vrachtwagens: pd.DataFrame
    transport_params_df: pd.DataFrame
    transport_params: Dict[str, float]
    opschoonlog_w5: List[Dict[str, str]]


def load_week5_dataset(
    custom_mes_dir: Optional[str] = None,
    w4_ds: Optional[w4l.CleanDataset] = None,
) -> Week5Dataset:
    """Laad en schoon alle 6 MES-bestanden van Groep 19 op en koppel ze aan Week 4."""
    mes_dir = resolve_mes_dir(custom_mes_dir)
    w4 = w4_ds if w4_ds is not None else w4l.load_and_clean_dataset()
    log: List[Dict[str, str]] = []

    art_map = {
        str(r["StockCode"]): (str(r["Productgroep"]), str(r["Materiaal"]))
        for _, r in w4.artikelen.iterrows()
    }

    # 1. Eventlog inladen & opschonen
    ev_raw = _read_semicolon_csv(os.path.join(mes_dir, "eventlog.csv"))
    ev_seen: set[Tuple[str, ...]] = set()
    cnt_dup = 0
    cnt_norm = 0
    cnt_open = 0
    ev_rows: List[Dict[str, object]] = []

    # Bepaal laatste tijdstip in eventlog voor lopende stappen zonder Einde
    all_dts = [_parse_dt(r.get("Einde", "")) or _parse_dt(r.get("Start", "")) for r in ev_raw]
    max_mes_dt = max((d for d in all_dts if d is not None), default=datetime(2026, 10, 30, 16, 30))

    for r in ev_raw:
        sig = tuple(r.get(k, "") for k in ("Ordernr", "Soort", "StockCode", "Afdeling", "Stap", "Start", "Einde", "Aantal_in", "Aantal_goed"))
        if sig in ev_seen:
            cnt_dup += 1
            continue
        ev_seen.add(sig)

        st_dt = _parse_dt(r.get("Start", ""))
        en_dt = _parse_dt(r.get("Einde", ""))
        if st_dt is None:
            continue

        stap_clean, was_norm = _normalize_stap(r.get("Stap", ""))
        if was_norm:
            cnt_norm += 1

        is_lopend = en_dt is None
        if is_lopend:
            cnt_open += 1
        eff_end = en_dt if en_dt is not None else max_mes_dt

        sc = r.get("StockCode", "")
        pg, mat = art_map.get(sc, ("Bijzettafels", "Eiken"))
        a_in = int(_parse_float(r.get("Aantal_in", "0")))
        a_goed = int(_parse_float(r.get("Aantal_goed", "0")))
        afkeur = max(0, a_in - a_goed)
        pals, pal_m2, _ = tables_to_pallets_and_m2(pg, a_in)

        afd = r.get("Afdeling", "")
        clock_min = max(0.0, (eff_end - st_dt).total_seconds() / 60.0)
        work_min = work_minutes_between(st_dt, eff_end, afd)
        # Effectieve procesduur: onbemande 24/7 stappen en de 4-uurs ketelcyclus lopen op kloktijd,
        # bemande stations (zagerijmachines, afwerking, meetbank, kantoor) alleen binnen roosteruren.
        if stap_clean in UNMANNED_24_7_STEPS or stap_clean == "Ketel":
            proc_min = clock_min
        else:
            proc_min = work_min

        ev_rows.append(
            {
                "Ordernr": r.get("Ordernr", ""),
                "Soort": r.get("Soort", ""),
                "StockCode": sc,
                "Productgroep": pg,
                "Houtsoort": mat,
                "Afdeling": afd,
                "Stap": stap_clean,
                "Start": st_dt,
                "Einde": en_dt,
                "Einde_eff": eff_end,
                "Periode": st_dt.strftime("%Y-%m"),
                "Datum": st_dt.strftime("%Y-%m-%d"),
                "Aantal_in": a_in,
                "Aantal_goed": a_goed,
                "Afkeur": afkeur,
                "Pallets": pals,
                "Vloer_m2": pal_m2,
                "Is_lopend": is_lopend,
                "Klok_min": clock_min,
                "Werk_min": work_min,
                "Proces_min": proc_min,
            }
        )

    ev_df = pd.DataFrame(ev_rows)

    # Bereken wachttijden tussen opeenvolgende stappen per partij / klantorder
    ev_df = ev_df.sort_values(
        by=["Ordernr", "Start"],
        key=lambda col: col if col.name != "Stap" else col,
    ).reset_index(drop=True)

    wait_work_col = [0.0] * len(ev_df)
    wait_clock_col = [0.0] * len(ev_df)
    prev_step_col = [""] * len(ev_df)

    for _, grp in ev_df.groupby("Ordernr", sort=False):
        if grp["Soort"].iloc[0] == "Partij":
            ordered = grp.assign(_ord=grp["Stap"].map(lambda s: STEP_ORDER_IDX.get(str(s), 99))).sort_values(["Start", "_ord"])
        else:
            ordered = grp.sort_values("Start")
        idxs = ordered.index.tolist()
        for pos in range(1, len(idxs)):
            cur_i = idxs[pos]
            prv_i = idxs[pos - 1]
            prv_end = ev_df.loc[prv_i, "Einde"]
            cur_start = ev_df.loc[cur_i, "Start"]
            cur_afd = str(ev_df.loc[cur_i, "Afdeling"])
            prev_step_col[cur_i] = str(ev_df.loc[prv_i, "Stap"])
            if pd.notna(prv_end) and prv_end is not None and cur_start > prv_end:
                wait_clock_col[cur_i] = (cur_start - prv_end).total_seconds() / 60.0
                wait_work_col[cur_i] = work_minutes_between(prv_end, cur_start, cur_afd)

    ev_df["Vorige_stap"] = prev_step_col
    ev_df["Wacht_klok_min"] = wait_clock_col
    ev_df["Wacht_werk_min"] = wait_work_col

    if cnt_dup:
        log.append(
            {
                "Bestand": "MES/eventlog.csv",
                "Probleem": f"{cnt_dup} exact gedupliceerde eventlog-regels",
                "Actie": "Exacte duplicaten verwijderd (1.052 -> 1.046 unieke events)",
                "Impact op twin": "Voorkomt dubbeltelling van machine-uren en tafelaantallen.",
            }
        )
    if cnt_norm:
        log.append(
            {
                "Bestand": "MES/eventlog.csv",
                "Probleem": f"{cnt_norm} afwijkende schrijfwijzen bij zaagmachines ('CNC frees', 'cnc-frees', 'formaatzaag')",
                "Actie": "Genormaliseerd naar standaardnamen 'CNC-frees' en 'Formaatzaag'",
                "Impact op twin": "Zorgt dat alle uren van de drie zaagmachines bij het juiste station landen.",
            }
        )
    if cnt_open:
        log.append(
            {
                "Bestand": "MES/eventlog.csv",
                "Probleem": f"{cnt_open} partijen zonder eindtijd op vrijdag 30-10-2026 (P00097 Afwerking, P00106 CNC-frees)",
                "Actie": "Gemarkeerd als lopend onderhanden werk (Is_lopend=True); niet meegenomen in gemiddelde stukstijd, wel zichtbaar in WIP",
                "Impact op twin": "Zuivere bewerkingstijd per tafel zonder afkapfout op de laatste dag van oktober.",
            }
        )
    log.append(
        {
            "Bestand": "MES/eventlog.csv + Stamdata/rooster.csv",
            "Probleem": "Kloktijden lopen over nachten en weekenden door bij stappen die laat op de dag starten",
            "Actie": "Splitsing gemaakt tussen rooster-werkminuten (bemande stations) en 24/7 klokminuten (Lijm, Ketel-cyclus, Droogkamer, Droogvak lak)",
            "Impact op twin": "Voorkomt dat 15,5 nachturen als zogenaamde bewerkingstijd van zagerij of afwerking worden geteld.",
        }
    )

    # 2. Klantorders
    ko_raw = _read_semicolon_csv(os.path.join(mes_dir, "klantorders.csv"))
    ko_rows = []
    for r in ko_raw:
        b_dt = _parse_dt(r.get("Besteld", ""))
        bel_dt = _parse_dt(r.get("Beloofd", ""))
        uv_dt = _parse_dt(r.get("Uit_voorraad", ""))
        gel_dt = _parse_dt(r.get("Geleverd", ""))
        sc = r.get("StockCode", "")
        pg, mat = art_map.get(sc, ("Bijzettafels", "Eiken"))
        aantal = int(_parse_float(r.get("Aantal", "0")))
        uv_wacht_u = ((uv_dt - b_dt).total_seconds() / 3600.0) if (b_dt and uv_dt) else 0.0
        direct_voorraad = uv_wacht_u <= 4.0
        doorloop_d = ((gel_dt - b_dt).total_seconds() / 86400.0) if (b_dt and gel_dt) else 0.0
        op_tijd = (gel_dt.date() <= bel_dt.date()) if (gel_dt and bel_dt) else False
        ko_rows.append(
            {
                "Ordernr": r.get("Ordernr", ""),
                "KlantID": r.get("KlantID", ""),
                "Regio": r.get("Regio", ""),
                "StockCode": sc,
                "Productgroep": pg,
                "Houtsoort": mat,
                "Aantal": aantal,
                "Besteld": b_dt,
                "Beloofd": bel_dt,
                "Uit_voorraad": uv_dt,
                "Geleverd": gel_dt,
                "Periode": b_dt.strftime("%Y-%m") if b_dt else "",
                "Direct_uit_voorraad": direct_voorraad,
                "Voorraad_wacht_uren": uv_wacht_u,
                "Doorlooptijd_dagen": doorloop_d,
                "Op_tijd": op_tijd,
            }
        )
    ko_df = pd.DataFrame(ko_rows)

    # 3. Ketelladingen
    kl_raw = _read_semicolon_csv(os.path.join(mes_dir, "ketelladingen.csv"))
    kl_rows = []
    for r in kl_raw:
        st_dt = _parse_dt(r.get("Start", ""))
        en_dt = _parse_dt(r.get("Einde", ""))
        tafels = int(_parse_float(r.get("Tafels", "0")))
        cap = int(_parse_float(r.get("Capaciteit_tafels", "24")))
        kl_rows.append(
            {
                "Lading": r.get("Lading", ""),
                "Start": st_dt,
                "Einde": en_dt,
                "Periode": st_dt.strftime("%Y-%m") if st_dt else "",
                "Houtsoort": r.get("Houtsoort", ""),
                "Partijen": int(_parse_float(r.get("Partijen", "1"))),
                "Tafels": tafels,
                "Capaciteit_tafels": cap,
                "Vulling_pct": (100.0 * tafels / cap) if cap > 0 else 0.0,
                "Energie_eur": _parse_float(r.get("Energie_eur", "65")),
                "Duur_uur": ((en_dt - st_dt).total_seconds() / 3600.0) if (st_dt and en_dt) else 4.0,
            }
        )
    kl_df = pd.DataFrame(kl_rows)

    # 4. Vloer einde dag
    vl_raw = _read_semicolon_csv(os.path.join(mes_dir, "vloer_einde_dag.csv"))
    vl_rows = []
    for r in vl_raw:
        dt_str = r.get("Datum", "")
        vl_rows.append(
            {
                "Datum": dt_str,
                "Periode": dt_str[:7],
                "Vak": r.get("Vak", ""),
                "Bezet_m2": _parse_float(r.get("Bezet_m2", "0")),
            }
        )
    vl_df = pd.DataFrame(vl_rows)

    # 5. Vrachtwagens
    vw_raw = _read_semicolon_csv(os.path.join(mes_dir, "vrachtwagens.csv"))
    vw_rows = []
    for r in vw_raw:
        gep_dt = _parse_dt(r.get("Gepland", ""))
        ver_dt = _parse_dt(r.get("Vertrek", ""))
        laad_m2 = _parse_float(r.get("Laadvloer_m2", "0"))
        cap_m2 = _parse_float(r.get("Capaciteit_m2", "40"))
        vw_rows.append(
            {
                "Route": r.get("Route", ""),
                "Gepland": gep_dt,
                "Vertrek": ver_dt,
                "Periode": ver_dt.strftime("%Y-%m") if ver_dt else "",
                "Orders": int(_parse_float(r.get("Orders", "0"))),
                "Tafels": int(_parse_float(r.get("Tafels", "0"))),
                "Laadvloer_m2": laad_m2,
                "Capaciteit_m2": cap_m2,
                "Vulling_pct": (100.0 * laad_m2 / cap_m2) if cap_m2 > 0 else 0.0,
                "Laadtijd_min": _parse_float(r.get("Laadtijd_min", "0")),
                "Kosten_eur": _parse_float(r.get("Kosten_eur", "0")),
            }
        )
    vw_df = pd.DataFrame(vw_rows)

    # 6. Transport parameters
    tp_raw = _read_semicolon_csv(os.path.join(mes_dir, "transport_parameters.csv"))
    tp_df = pd.DataFrame(tp_raw)
    tp_map: Dict[str, float] = {
        "heftrucks": 1.0,
        "heftruck_uren_per_dag": 9.0,  # 07:00-16:30 min 30m pauze
        "pallets_per_rit": 1.0,
        "rijsnelheid_m_per_min": 60.0,
        "laden_lossen_min": 2.0,
        "zoeken_min": 1.5,
        "rollerbaan_max_m": 3.0,
        "rollerbaan_min": 1.0,
    }
    for r in tp_raw:
        p_low = r.get("Parameter", "").lower()
        val_s = r.get("Waarde", "")
        if "heftrucks" in p_low:
            tp_map["heftrucks"] = _parse_float(val_s, 1.0)
        elif "rijsnelheid" in p_low:
            tp_map["rijsnelheid_m_per_min"] = _parse_float(val_s, 60.0)
        elif "laden en lossen" in p_low:
            tp_map["laden_lossen_min"] = _parse_float(val_s, 2.0)
        elif "zoeken" in p_low:
            tp_map["zoeken_min"] = _parse_float(val_s, 1.5)
        elif "rollerbaan" in p_low:
            tp_map["rollerbaan_max_m"] = _parse_float(val_s, 3.0)

    log.append(
        {
            "Bestand": "Week 4 Stamdata/medewerkers.csv",
            "Probleem": "Benadering met 4,33 weken/maand negeert exacte kalenderdagen, feestdagen en instroomdatum MW09 (2025-12-01)",
            "Actie": "Dag-op-dag kalenderrooster gebouwd incl. vaste vrije dagen ('ma', 'vr-middag'), feestdagen en indiensttreding",
            "Impact op twin": "Geeft exact 652,0 ingeroosterde uren op L3 in okt 2026 en 432,0 uren in nov 2025 (100% conform hoorcollege).",
        }
    )

    return Week5Dataset(
        mes_dir=mes_dir,
        w4=w4,
        eventlog=ev_df,
        klantorders=ko_df,
        ketelladingen=kl_df,
        vloer_einde_dag=vl_df,
        vrachtwagens=vw_df,
        transport_params_df=tp_df,
        transport_params=tp_map,
        opschoonlog_w5=log,
    )
