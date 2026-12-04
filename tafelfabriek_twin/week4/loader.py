"""Automatische data-loader, opschoon-pipeline en opschoonlog voor Week 4 (Tafelfabriek Groep 19)."""

from __future__ import annotations

import csv
import glob
import os
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import pandas as pd

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_DIR = os.path.dirname(_BASE_DIR)
_WEEK3_DIR = os.path.dirname(_PROJECT_DIR)

CANDIDATE_DATASET_DIRS = [
    os.path.join(_WEEK3_DIR, "Week 4", "Tafelfabriek_datasets_alle_groepen", "Tafelfabriek_groep19"),
    os.path.join(_WEEK3_DIR, "Tafelfabriek_datasets_alle_groepen", "Tafelfabriek_groep19"),
    os.path.join(_PROJECT_DIR, "Tafelfabriek_groep19"),
] + sorted(
    glob.glob(
        os.path.join(
            _WEEK3_DIR,
            "Week 4",
            "Tafelfabriek_datasets_alle_groepen*",
            "Tafelfabriek_groep19",
        )
    )
)


def resolve_dataset_dir(custom_dir: Optional[str] = None) -> str:
    if custom_dir and os.path.isdir(custom_dir):
        return custom_dir
    for cand in CANDIDATE_DATASET_DIRS:
        if os.path.isdir(cand):
            return cand
    return CANDIDATE_DATASET_DIRS[0]


def _read_semicolon_csv(path: str) -> List[Dict[str, str]]:
    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        reader = csv.DictReader(f, delimiter=";")
        return [{(k or "").strip(): (v or "").strip() for k, v in row.items()} for row in reader]


def _parse_float(val: str, default: float = 0.0) -> float:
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


def _parse_date(val: str) -> Tuple[Optional[str], bool]:
    """Normaliseer datum naar YYYY-MM-DD. Retourneert (iso_str, was_reformatted)."""
    s = (val or "").strip()
    if re.match(r"^\d{4}-\d{2}-\d{2}$", s):
        return s, False
    for fmt in ("%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            dt = datetime.strptime(s, fmt)
            return dt.strftime("%Y-%m-%d"), True
        except ValueError:
            continue
    return None, False


def _parse_hours(val: str) -> Tuple[float, bool]:
    """Zet '8', '8 uur', '1 dag', '08:00' om naar uren (float)."""
    s = (val or "").strip().lower()
    if re.match(r"^\d+(\.\d+)?$", s):
        return float(s), False
    if "dag" in s:
        num = re.findall(r"\d+(?:[.,]\d+)?", s)
        return (float(num[0].replace(",", ".")) * 8.0 if num else 8.0), True
    if "uur" in s:
        num = re.findall(r"\d+(?:[.,]\d+)?", s)
        return (float(num[0].replace(",", ".")) if num else 0.0), True
    if ":" in s:
        parts = s.split(":")
        try:
            return float(parts[0]) + float(parts[1]) / 60.0, True
        except ValueError:
            return 0.0, True
    return _parse_float(s, 0.0), True


def _clean_mw_id(val: str) -> Tuple[str, bool]:
    s = (val or "").strip().upper().replace("-", "")
    changed = s != (val or "")
    m = re.match(r"^MW(\d+)$", s)
    if m:
        norm = f"MW{int(m.group(1)):02d}"
        return norm, (norm != (val or "")) or changed
    return s, changed


@dataclass
class CleanDataset:
    dataset_dir: str
    # Stamdata
    artikelen: pd.DataFrame
    grondstoffen: pd.DataFrame
    stuklijst: pd.DataFrame
    klanten: pd.DataFrame
    leveranciers: pd.DataFrame
    koersen: pd.DataFrame
    kostenplaatsen: pd.DataFrame
    productielijnen: pd.DataFrame
    bewerkingstijden: pd.DataFrame
    medewerkers: pd.DataFrame
    rooster: pd.DataFrame
    # Feitentabellen (opgeschoond)
    verkoop: pd.DataFrame
    inkoop: pd.DataFrame
    productie: pd.DataFrame
    uitval: pd.DataFrame
    afwezigheid: pd.DataFrame
    invallers: pd.DataFrame
    voorraad_gereed: pd.DataFrame
    voorraad_grondstof: pd.DataFrame
    offertes: pd.DataFrame
    offerteregels: pd.DataFrame
    offerteaanvraag: pd.DataFrame
    # Gedeelde dimensie Kalender + Opschoonlog
    kalender: pd.DataFrame
    opschoonlog: List[Dict[str, str]]


def load_and_clean_dataset(custom_dir: Optional[str] = None) -> CleanDataset:
    """Laad alle Groep 19 CSV's, schoon ze reproduceerbaar op en leg elke stap vast in opschoonlog."""
    ds_dir = resolve_dataset_dir(custom_dir)
    log: List[Dict[str, str]] = []

    def _stam(name: str) -> pd.DataFrame:
        return pd.DataFrame(_read_semicolon_csv(os.path.join(ds_dir, "Stamdata", name)))

    artikelen = _stam("artikelen.csv")
    for col in ("Verkoopprijs", "Standaard_materiaalkost", "Bewerkingskost"):
        artikelen[col] = artikelen[col].map(_parse_float)

    grondstoffen = _stam("grondstoffen.csv")
    grondstoffen["Standaard_prijs_eur"] = grondstoffen["Standaard_prijs_eur"].map(_parse_float)

    stuklijst = _stam("stuklijst.csv")
    stuklijst["Aantal_per_tafel"] = stuklijst["Aantal_per_tafel"].map(lambda x: int(_parse_float(x)))

    klanten = _stam("klanten.csv")
    leveranciers = _stam("leveranciers.csv")
    for col in ("Betaaltermijn", "Gem_levertijd_dagen", "Risicoscore"):
        leveranciers[col] = leveranciers[col].map(lambda x: int(_parse_float(x)))

    kostenplaatsen = _stam("kostenplaatsen.csv")
    productielijnen = _stam("productielijnen.csv")
    productielijnen["Capaciteit_per_uur"] = productielijnen["Capaciteit_per_uur"].map(_parse_float)

    bewerkingstijden = _stam("bewerkingstijden.csv")
    bewerkingstijden["Minuten_per_tafel"] = bewerkingstijden["Minuten_per_tafel"].map(_parse_float)

    medewerkers = _stam("medewerkers.csv")
    medewerkers["Contracturen_per_week"] = medewerkers["Contracturen_per_week"].map(_parse_float)
    medewerkers["Bruto_maandsalaris_eur"] = medewerkers["Bruto_maandsalaris_eur"].map(_parse_float)

    rooster = _stam("rooster.csv")
    rooster["Uren_per_dag"] = rooster["Uren_per_dag"].map(_parse_float)
    rooster["Medewerkers"] = rooster["Medewerkers"].map(lambda x: int(_parse_float(x)))

    # 1. Koersen + missende USD 2025-07 aanvullen
    koersen_raw = _stam("koersen.csv")
    koersen_rows = []
    for _, r in koersen_raw.iterrows():
        koersen_rows.append(
            {
                "Valuta": r["Valuta"],
                "Jaar": int(_parse_float(r["Jaar"])),
                "Maand": int(_parse_float(r["Maand"])),
                "Koers_naar_EUR": _parse_float(r["Koers_naar_EUR"]),
            }
        )
    koersen = pd.DataFrame(koersen_rows)
    if not ((koersen["Valuta"] == "USD") & (koersen["Jaar"] == 2025) & (koersen["Maand"] == 7)).any():
        jun_val = koersen.loc[(koersen["Valuta"] == "USD") & (koersen["Jaar"] == 2025) & (koersen["Maand"] == 6), "Koers_naar_EUR"]
        aug_val = koersen.loc[(koersen["Valuta"] == "USD") & (koersen["Jaar"] == 2025) & (koersen["Maand"] == 8), "Koers_naar_EUR"]
        if len(jun_val) and len(aug_val):
            interp = round((float(jun_val.iloc[0]) + float(aug_val.iloc[0])) / 2.0, 4)
            koersen = pd.concat(
                [koersen, pd.DataFrame([{"Valuta": "USD", "Jaar": 2025, "Maand": 7, "Koers_naar_EUR": interp}])],
                ignore_index=True,
            )
            log.append(
                {
                    "Tabel": "Stamdata/koersen.csv",
                    "Probleem": "Koers USD voor juli 2025 ontbreekt",
                    "Keuze & actie": f"Lineair geïnterpoleerd tussen juni (0.8624) en augustus (0.9163) -> {interp}",
                    "Waarom logisch": "Voorkomt lege EUR-bedragen bij USD-inkoopfacturen in juli 2025.",
                }
            )

    rate_map: Dict[Tuple[str, int, int], float] = {
        (str(r["Valuta"]), int(r["Jaar"]), int(r["Maand"])): float(r["Koers_naar_EUR"])
        for _, r in koersen.iterrows()
    }
    latest_usd = float(koersen[koersen["Valuta"] == "USD"].sort_values(["Jaar", "Maand"]).iloc[-1]["Koers_naar_EUR"])
    latest_gbp = float(koersen[koersen["Valuta"] == "GBP"].sort_values(["Jaar", "Maand"]).iloc[-1]["Koers_naar_EUR"])

    def _to_eur(valuta: str, jaar: int, maand: int, bedrag: float) -> float:
        v = (valuta or "EUR").upper()
        if v == "EUR":
            return bedrag
        rate = rate_map.get((v, jaar, maand), latest_usd if v == "USD" else latest_gbp)
        return bedrag * rate

    # 2. Verkoop opschonen (alle maand-CSV's in Verkoop/)
    v_dir = os.path.join(ds_dir, "Verkoop")
    v_files = sorted(f for f in os.listdir(v_dir) if f.endswith(".csv") and not f.startswith("."))
    valid_klanten = set(klanten["KlantID"].tolist())
    v_clean_rows: List[Dict[str, object]] = []
    v_seen_exact: set[Tuple[str, ...]] = set()
    cnt_v_dup = 0
    cnt_v_date = 0
    cnt_v_comma = 0
    cnt_v_neg = 0
    cnt_v_klant = 0

    for fn in v_files:
        for r in _read_semicolon_csv(os.path.join(v_dir, fn)):
            sig = tuple(r.get(k, "") for k in ("Factuurnummer", "Factuurdatum", "KlantID", "StockCode", "Aantal", "Verkoopprijs"))
            if sig in v_seen_exact:
                cnt_v_dup += 1
                continue
            v_seen_exact.add(sig)

            iso_d, d_fixed = _parse_date(r.get("Factuurdatum", ""))
            if d_fixed:
                cnt_v_date += 1
            if iso_d is None:
                continue

            prijs_raw = r.get("Verkoopprijs", "")
            if "," in prijs_raw:
                cnt_v_comma += 1
            prijs = _parse_float(prijs_raw)
            aantal = int(round(_parse_float(r.get("Aantal", "0"))))
            if aantal <= 0:
                cnt_v_neg += 1
                continue

            kid = r.get("KlantID", "").strip()
            if not kid or kid not in valid_klanten:
                cnt_v_klant += 1
                kid_clean = "ONBEKEND"
            else:
                kid_clean = kid

            jaar = int(iso_d[:4])
            maand = int(iso_d[5:7])
            v_clean_rows.append(
                {
                    "Factuurnummer": r.get("Factuurnummer", ""),
                    "Datum": iso_d,
                    "Jaar": jaar,
                    "Maand": maand,
                    "Periode": iso_d[:7],
                    "KlantID": kid_clean,
                    "StockCode": r.get("StockCode", ""),
                    "Omschrijving": r.get("Omschrijving", ""),
                    "Aantal": aantal,
                    "Verkoopprijs": prijs,
                    "Omzet": round(aantal * prijs, 2),
                }
            )

    verkoop = pd.DataFrame(v_clean_rows)
    if cnt_v_dup:
        log.append({"Tabel": "Verkoop/*.csv", "Probleem": f"{cnt_v_dup} exact dubbele factuurregels", "Keuze & actie": "Exacte duplicaten verwijderd", "Waarom logisch": "Voorkomt dubbeltelling van omzet en stuks."})
    if cnt_v_date:
        log.append({"Tabel": "Verkoop/*.csv", "Probleem": f"{cnt_v_date} datums in DD-MM-YYYY formaat", "Keuze & actie": "Omgezet naar ISO YYYY-MM-DD", "Waarom logisch": "Nodig voor één uniforme kalenderkoppeling."})
    if cnt_v_comma:
        log.append({"Tabel": "Verkoop/*.csv", "Probleem": f"{cnt_v_comma} prijzen met decimaalkomma", "Keuze & actie": "Komma genormaliseerd naar decimaalpunt (float)", "Waarom logisch": "Anders mislukken omzetberekeningen."})
    if cnt_v_neg:
        log.append({"Tabel": "Verkoop/*.csv", "Probleem": f"{cnt_v_neg} regels met negatief aantal (retour/correctie)", "Keuze & actie": "Uitgefilterd voor bruto vraag- & ABC-analyse (apart gemeld)", "Waarom logisch": "Negatieve aantallen vertekenen aantallen en ABC-omzet per klant."})
    if cnt_v_klant:
        log.append({"Tabel": "Verkoop/*.csv", "Probleem": f"{cnt_v_klant} regels met lege of onbekende KlantID (K87/K99)", "Keuze & actie": "Gelabeld als 'ONBEKEND' i.p.v. verwijderen", "Waarom logisch": "Omzet blijft behouden in totaal, zonder referentiefout op klantdimensie."})

    # 3. Inkoop_ERP opschonen & naar EUR omrekenen
    ink_dir = os.path.join(ds_dir, "Inkoop_ERP")
    ink_files = sorted(f for f in os.listdir(ink_dir) if f.endswith(".csv") and not f.startswith("."))
    inkoop_raw: List[Dict[str, str]] = []
    for fn in ink_files:
        inkoop_raw.extend(_read_semicolon_csv(os.path.join(ink_dir, fn)))
    inkoop_rows: List[Dict[str, object]] = []
    cnt_fx = 0
    for r in inkoop_raw:
        iso_d, _ = _parse_date(r.get("Factuurdatum", ""))
        if not iso_d:
            continue
        jaar, maand = int(iso_d[:4]), int(iso_d[5:7])
        valuta = r.get("Valuta", "EUR").upper()
        aantal = int(round(_parse_float(r.get("Aantal", "0"))))
        prijs_orig = _parse_float(r.get("Inkoopprijs", "0"))
        totaal_orig = _parse_float(r.get("Regeltotaal", "0"))
        prijs_eur = _to_eur(valuta, jaar, maand, prijs_orig)
        totaal_eur = _to_eur(valuta, jaar, maand, totaal_orig)
        if valuta != "EUR":
            cnt_fx += 1
        inkoop_rows.append(
            {
                "Factuurnummer": r.get("Factuurnummer", ""),
                "Datum": iso_d,
                "Jaar": jaar,
                "Maand": maand,
                "Periode": iso_d[:7],
                "SupplierID": r.get("SupplierID", ""),
                "GrondstofID": r.get("GrondstofID", ""),
                "Aantal": aantal,
                "Valuta": valuta,
                "Inkoopprijs_orig": prijs_orig,
                "Inkoopprijs_EUR": round(prijs_eur, 2),
                "Regeltotaal_EUR": round(totaal_eur, 2),
            }
        )
    inkoop = pd.DataFrame(inkoop_rows)
    if cnt_fx:
        log.append({"Tabel": "Inkoop_ERP/*.csv", "Probleem": f"{cnt_fx} inkoopregels in USD/GBP", "Keuze & actie": "Omgerekend naar EUR via maandkoersen in koersen.csv", "Waarom logisch": "Leveranciers in VS/VK zijn alleen eerlijk vergelijkbaar in EUR."})

    # 4. Logboeken opschonen (productie, uitval, afwezigheid, invallers)
    log_dir = os.path.join(ds_dir, "Logboeken")
    log_files = sorted(f for f in os.listdir(log_dir) if f.endswith(".csv") and not f.startswith("."))

    prod_rows = []
    for fn in [f for f in log_files if f.startswith("productie_")]:
        for r in _read_semicolon_csv(os.path.join(log_dir, fn)):
            iso_d, _ = _parse_date(r.get("Datum", ""))
            if not iso_d:
                continue
            prod_rows.append(
                {
                    "Datum": iso_d,
                    "Jaar": int(iso_d[:4]),
                    "Maand": int(iso_d[5:7]),
                    "Periode": iso_d[:7],
                    "ProductielijnID": r.get("ProductielijnID", "").strip(),
                    "StockCode": r.get("StockCode", "").strip(),
                    "Aantal_goed": int(round(_parse_float(r.get("Aantal_goed", "0")))),
                    "Arbeidsuren": _parse_float(r.get("Arbeidsuren", "0")),
                }
            )
    productie = pd.DataFrame(prod_rows)

    uitval_rows = []
    for fn in [f for f in log_files if f.startswith("uitval_")]:
        for r in _read_semicolon_csv(os.path.join(log_dir, fn)):
            iso_d, _ = _parse_date(r.get("Datum", ""))
            if not iso_d:
                continue
            uitval_rows.append(
                {
                    "Datum": iso_d,
                    "Jaar": int(iso_d[:4]),
                    "Maand": int(iso_d[5:7]),
                    "Periode": iso_d[:7],
                    "ProductielijnID": r.get("ProductielijnID", "").strip(),
                    "StockCode": r.get("StockCode", "").strip(),
                    "Aantal_afgekeurd": int(round(_parse_float(r.get("Aantal_afgekeurd", "0")))),
                    "Afkeurreden": r.get("Afkeurreden", "").strip(),
                }
            )
    uitval = pd.DataFrame(uitval_rows)

    afw_rows = []
    cnt_mw_fmt = 0
    cnt_uren_fmt = 0
    for fn in [f for f in log_files if f.startswith("afwezigheid_")]:
        for r in _read_semicolon_csv(os.path.join(log_dir, fn)):
            iso_d, _ = _parse_date(r.get("Datum", ""))
            if not iso_d:
                continue
            mw, mw_ch = _clean_mw_id(r.get("MedewerkerID", ""))
            if mw_ch:
                cnt_mw_fmt += 1
            uren, u_ch = _parse_hours(r.get("Uren", "0"))
            if u_ch:
                cnt_uren_fmt += 1
            afw_rows.append(
                {
                    "Datum": iso_d,
                    "Jaar": int(iso_d[:4]),
                    "Maand": int(iso_d[5:7]),
                    "Periode": iso_d[:7],
                    "MedewerkerID": mw,
                    "Soort": r.get("Soort", "").strip(),
                    "Uren": uren,
                }
            )
    afwezigheid = pd.DataFrame(afw_rows)
    if cnt_mw_fmt:
        log.append({"Tabel": "Logboeken/afwezigheid_*.csv", "Probleem": f"{cnt_mw_fmt} afwijkende MedewerkerID's (spaties, lowercase, streepjes)", "Keuze & actie": "Genormaliseerd naar formaat MW01..MW23", "Waarom logisch": "Noodzakelijk om te kunnen koppelen aan medewerkers.csv."})
    if cnt_uren_fmt:
        log.append({"Tabel": "Logboeken/afwezigheid_*.csv", "Probleem": f"{cnt_uren_fmt} uren als tekst ('8 uur', '1 dag', '08:00')", "Keuze & actie": "Omgezet naar decimaal aantal uren (1 dag = 8 uur)", "Waarom logisch": "Nodig om afwezigheidsuren op te tellen per lijn/maand."})

    inv_rows = []
    for fn in [f for f in log_files if f.startswith("inzet_invallers_")]:
        for r in _read_semicolon_csv(os.path.join(log_dir, fn)):
            iso_d, _ = _parse_date(r.get("Datum", ""))
            if not iso_d:
                continue
            mw, _ = _clean_mw_id(r.get("MedewerkerID", ""))
            uren, _ = _parse_hours(r.get("Uren", "0"))
            inv_rows.append(
                {
                    "Datum": iso_d,
                    "Jaar": int(iso_d[:4]),
                    "Maand": int(iso_d[5:7]),
                    "Periode": iso_d[:7],
                    "MedewerkerID": mw,
                    "ProductielijnID": r.get("ProductielijnID", "").strip(),
                    "Uren": uren,
                }
            )
    invallers = pd.DataFrame(inv_rows)

    # 5. Voorraad
    vg = pd.DataFrame(_read_semicolon_csv(os.path.join(ds_dir, "Voorraad", "voorraad_gereed_product.csv")))
    vg["Voorraad_stuks"] = vg["Voorraad_stuks"].map(lambda x: int(round(_parse_float(x))))
    vg["Periode"] = vg["Peildatum"].str.slice(0, 7)
    vg["Jaar"] = vg["Peildatum"].str.slice(0, 4).astype(int)
    vg["Maand"] = vg["Peildatum"].str.slice(5, 7).astype(int)

    vgr = pd.DataFrame(_read_semicolon_csv(os.path.join(ds_dir, "Voorraad", "voorraad_grondstof.csv")))
    vgr["Voorraad_planken"] = vgr["Voorraad_planken"].map(lambda x: int(round(_parse_float(x))))
    vgr["Periode"] = vgr["Peildatum"].str.slice(0, 7)
    vgr["Jaar"] = vgr["Peildatum"].str.slice(0, 4).astype(int)
    vgr["Maand"] = vgr["Peildatum"].str.slice(5, 7).astype(int)

    # 6. Offertes (EUR-omrekening van USD-offerte + opschonen)
    offertes = pd.DataFrame(_read_semicolon_csv(os.path.join(ds_dir, "Offertes", "offertes.csv")))
    for col in ("Looptijd_jaren", "Levertijd_dagen"):
        offertes[col] = offertes[col].map(lambda x: int(round(_parse_float(x, 1.0))))
    for col in ("Afkeur_proefserie_pct", "Eenmalige_kosten_eur", "Vaste_kosten_per_jaar_eur", "Capaciteit_planken_per_jaar", "Reeds_uitgegeven_eur"):
        offertes[col] = offertes[col].map(_parse_float)

    offerteregels = pd.DataFrame(_read_semicolon_csv(os.path.join(ds_dir, "Offertes", "offerteregels.csv")))
    for col in ("Vanaf_planken_per_jaar", "Tot_planken_per_jaar", "Prijs_per_plank", "Kwalificatie_per_grondstof_eur"):
        offerteregels[col] = offerteregels[col].map(lambda x: _parse_float(x, 0.0) if str(x).strip() else None)

    # Converteer USD-offerte (OF-2611-57) naar EUR met laatste USD-koers
    usd_offers = set(offertes.loc[offertes["Valuta"].str.upper() == "USD", "OfferteID"].tolist())
    if usd_offers:
        offerteregels["Prijs_per_plank_EUR"] = offerteregels.apply(
            lambda r: round(float(r["Prijs_per_plank"]) * (latest_usd if r["OfferteID"] in usd_offers else 1.0), 2),
            axis=1,
        )
        log.append(
            {
                "Tabel": "Offertes/offerteregels.csv",
                "Probleem": f"Offerte(s) {', '.join(sorted(usd_offers))} luiden in USD",
                "Keuze & actie": f"Staffelprijzen omgerekend naar EUR tegen laatste USD-koers ({latest_usd:.4f})",
                "Waarom logisch": "Maakt directe TCO-vergelijking met EUR-offertes mogelijk.",
            }
        )
    else:
        offerteregels["Prijs_per_plank_EUR"] = offerteregels["Prijs_per_plank"]

    offerteaanvraag = pd.DataFrame(_read_semicolon_csv(os.path.join(ds_dir, "Offertes", "offerteaanvraag.csv")))
    offerteaanvraag["Jaarbehoefte_planken"] = offerteaanvraag["Jaarbehoefte_planken"].map(lambda x: int(round(_parse_float(x))))

    # 7. Eén gedeelde Kalender-dimensie bouwen uit alle aanwezige perioden
    all_periods = sorted(
        set(verkoop["Periode"].tolist())
        | set(inkoop["Periode"].tolist())
        | set(productie["Periode"].tolist())
    )
    kalender = pd.DataFrame(
        [
            {"Periode": p, "Jaar": int(p[:4]), "Maand": int(p[5:7]), "Label": p}
            for p in all_periods
        ]
    )

    return CleanDataset(
        dataset_dir=ds_dir,
        artikelen=artikelen,
        grondstoffen=grondstoffen,
        stuklijst=stuklijst,
        klanten=klanten,
        leveranciers=leveranciers,
        koersen=koersen,
        kostenplaatsen=kostenplaatsen,
        productielijnen=productielijnen,
        bewerkingstijden=bewerkingstijden,
        medewerkers=medewerkers,
        rooster=rooster,
        verkoop=verkoop,
        inkoop=inkoop,
        productie=productie,
        uitval=uitval,
        afwezigheid=afwezigheid,
        invallers=invallers,
        voorraad_gereed=vg,
        voorraad_grondstof=vgr,
        offertes=offertes,
        offerteregels=offerteregels,
        offerteaanvraag=offerteaanvraag,
        kalender=kalender,
        opschoonlog=log,
    )
