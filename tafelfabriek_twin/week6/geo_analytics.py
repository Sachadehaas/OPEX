"""Regionale verkoopkaart & levertijd-causaliteit (Week 4 verkoop/klanten + Week 5 MES klantorders)."""

from __future__ import annotations

import os
from typing import Dict

import pandas as pd

from week4.analytics import _monthly_plank_eur_map
from week5.loader import Week5Dataset


COUNTRY_TO_ISO3: Dict[str, str] = {
    "Nederland": "NLD",
    "Duitsland": "DEU",
    "België": "BEL",
    "Oostenrijk": "AUT",
    "Zwitserland": "CHE",
    "Noorwegen": "NOR",
    "Frankrijk": "FRA",
    "Italië": "ITA",
    "Spanje": "ESP",
    "Estland": "EST",
}

COUNTRY_COORDS: Dict[str, tuple[float, float]] = {
    "Nederland": (52.25, 5.45),
    "Duitsland": (51.15, 10.45),
    "België": (50.65, 4.55),
    "Oostenrijk": (47.55, 14.55),
    "Zwitserland": (46.80, 8.20),
    "Noorwegen": (61.20, 8.80),
    "Frankrijk": (46.60, 2.35),
    "Italië": (42.85, 12.55),
    "Spanje": (40.20, -3.70),
    "Estland": (58.65, 25.00),
}


def compute_geo_sales_and_leadtime(
    ds: Week5Dataset,
    sales_year: str = "Alle jaren (2025–2026)",
) -> Dict[str, object]:
    """Bouw landen-, regio- en causaliteitstabellen op basis van Week 4 verkoop/klanten en Week 5 MES klantorders."""
    klanten = ds.w4.klanten[["KlantID", "KlantNaam", "KlantSegment", "Regio", "Land"]].copy()

    # 1. Week 4 sales + werkelijke marge per land (identiek aan week4/analytics.py)
    verk = (
        ds.w4.verkoop.merge(klanten, on="KlantID", how="left")
        .merge(ds.w4.artikelen[["StockCode", "GrondstofID", "Bewerkingskost"]], on="StockCode", how="left")
        .merge(ds.w4.stuklijst[["StockCode", "Aantal_per_tafel"]], on="StockCode", how="left")
    )
    plank_map = _monthly_plank_eur_map(ds.w4)
    verk["Plank_EUR"] = [
        plank_map.get((str(p), str(g)), 20.0)
        for p, g in zip(verk["Periode"], verk["GrondstofID"])
    ]
    verk["Werk_marge"] = (
        verk["Omzet"]
        - verk["Aantal"] * verk["Aantal_per_tafel"] * verk["Plank_EUR"]
        - verk["Aantal"] * verk["Bewerkingskost"]
    )

    if sales_year == "Alleen 2026":
        verk = verk[verk["Jaar"] == 2026]
    elif sales_year == "Alleen 2025":
        verk = verk[verk["Jaar"] == 2025]

    sales_by_land = (
        verk.groupby(["Regio", "Land"], as_index=False)
        .agg(
            Omzet_EUR=("Omzet", "sum"),
            Marge_EUR=("Werk_marge", "sum"),
            Tafels_verkocht=("Aantal", "sum"),
            Facturen=("Factuurnummer", "nunique"),
            Klanten=("KlantID", "nunique"),
        )
    )
    sales_by_land["Marge_pct"] = 100.0 * sales_by_land["Marge_EUR"] / sales_by_land["Omzet_EUR"].clip(lower=1.0)

    # 2. Week 5 MES klantorders: splits Besteld -> Uit_voorraad (fabriek) en Uit_voorraad -> Geleverd (verzend/vrachtwagen)
    ko_path = os.path.join(ds.mes_dir, "klantorders.csv")
    ko = pd.read_csv(ko_path, sep=";")
    ko["Besteld_dt"] = pd.to_datetime(ko["Besteld"])
    ko["Beloofd_dt"] = pd.to_datetime(ko["Beloofd"])
    ko["Uit_vrd_dt"] = pd.to_datetime(ko["Uit_voorraad"], errors="coerce")
    ko["Geleverd_dt"] = pd.to_datetime(ko["Geleverd"])
    ko["Aantal"] = pd.to_numeric(ko["Aantal"], errors="coerce").fillna(0.0)

    ko["Doorlooptijd_d"] = (ko["Geleverd_dt"] - ko["Besteld_dt"]).dt.total_seconds() / 86400.0
    ko["Wacht_op_voorraad_d"] = (ko["Uit_vrd_dt"] - ko["Besteld_dt"]).dt.total_seconds() / 86400.0
    ko["Verzend_na_voorraad_d"] = (ko["Geleverd_dt"] - ko["Uit_vrd_dt"]).dt.total_seconds() / 86400.0
    ko["Direct_voorraad"] = ko["Wacht_op_voorraad_d"] <= 0.1
    ko["Te_laat"] = ko["Geleverd_dt"] > ko["Beloofd_dt"]

    ko_m = ko.merge(klanten[["KlantID", "Land", "KlantNaam", "KlantSegment"]], on="KlantID", how="left")
    ko_m["Scope"] = ko_m["Regio"].apply(lambda r: "Binnenland (NL)" if r == "Nederland" else "Buitenland (Export)")

    mes_by_land = (
        ko_m.groupby(["Regio", "Land"], as_index=False)
        .agg(
            Orders_MES=("Ordernr", "count"),
            Tafels_MES=("Aantal", "sum"),
            Direct_voorraad_pct=("Direct_voorraad", lambda s: 100.0 * float(s.mean())),
            Te_laat_pct=("Te_laat", lambda s: 100.0 * float(s.mean())),
            Op_tijd_pct=("Te_laat", lambda s: 100.0 * (1.0 - float(s.mean()))),
            Gem_wacht_voorraad_d=("Wacht_op_voorraad_d", "mean"),
            Gem_verzend_na_vrd_d=("Verzend_na_voorraad_d", "mean"),
            Gem_totale_doorloop_d=("Doorlooptijd_d", "mean"),
        )
    )

    country_df = sales_by_land.merge(mes_by_land, on=["Regio", "Land"], how="outer").fillna(0.0)
    # Zorg dat Zwitserland als onderdeel van DACH op de kaart zichtbaar is (met 0 klanten in Groep 19 dataset)
    if "Zwitserland" not in set(country_df["Land"]):
        ch_row = pd.DataFrame(
            [
                {
                    "Regio": "DACH",
                    "Land": "Zwitserland",
                    "Omzet_EUR": 0.0,
                    "Marge_EUR": 0.0,
                    "Marge_pct": 0.0,
                    "Tafels_verkocht": 0.0,
                    "Facturen": 0,
                    "Klanten": 0,
                    "Orders_MES": 0,
                    "Tafels_MES": 0.0,
                    "Direct_voorraad_pct": 0.0,
                    "Te_laat_pct": 0.0,
                    "Op_tijd_pct": 0.0,
                    "Gem_wacht_voorraad_d": 0.0,
                    "Gem_verzend_na_vrd_d": 0.0,
                    "Gem_totale_doorloop_d": 0.0,
                }
            ]
        )
        country_df = pd.concat([country_df, ch_row], ignore_index=True)

    country_df["ISO3"] = country_df["Land"].map(COUNTRY_TO_ISO3)
    country_df["Lat"] = country_df["Land"].map(lambda x: COUNTRY_COORDS.get(x, (50.0, 10.0))[0])
    country_df["Lon"] = country_df["Land"].map(lambda x: COUNTRY_COORDS.get(x, (50.0, 10.0))[1])
    country_df["Scope"] = country_df["Regio"].apply(lambda r: "Binnenland (NL)" if r == "Nederland" else "Buitenland (Export)")
    country_df = country_df.sort_values("Omzet_EUR", ascending=False).reset_index(drop=True)

    # 2b. Aggregatie per Regio (Omzet, Marge, Levertijd)
    reg_sales = (
        verk.groupby("Regio", as_index=False)
        .agg(
            Omzet_EUR=("Omzet", "sum"),
            Marge_EUR=("Werk_marge", "sum"),
            Tafels_verkocht=("Aantal", "sum"),
        )
    )
    reg_sales["Marge_pct"] = 100.0 * reg_sales["Marge_EUR"] / reg_sales["Omzet_EUR"].clip(lower=1.0)
    reg_mes = (
        ko_m.groupby("Regio", as_index=False)
        .agg(
            Orders_MES=("Ordernr", "count"),
            Direct_voorraad_pct=("Direct_voorraad", lambda s: 100.0 * float(s.mean())),
            Te_laat_pct=("Te_laat", lambda s: 100.0 * float(s.mean())),
            Gem_wacht_voorraad_d=("Wacht_op_voorraad_d", "mean"),
            Gem_verzend_na_vrd_d=("Verzend_na_voorraad_d", "mean"),
            Gem_totale_doorloop_d=("Doorlooptijd_d", "mean"),
        )
    )
    regio_df = reg_sales.merge(reg_mes, on="Regio", how="outer").fillna(0.0).sort_values("Omzet_EUR", ascending=False).reset_index(drop=True)

    # 3. Causaliteitstabel: Binnenland vs. Buitenland × Direct uit voorraad
    causality_df = (
        ko_m.groupby(["Scope", "Direct_voorraad"], as_index=False)
        .agg(
            Orders=("Ordernr", "count"),
            Tafels=("Aantal", "sum"),
            Te_laat_pct=("Te_laat", lambda s: 100.0 * float(s.mean())),
            Wacht_op_voorraad_d=("Wacht_op_voorraad_d", "mean"),
            Verzend_na_voorraad_d=("Verzend_na_voorraad_d", "mean"),
            Totale_doorloop_d=("Doorlooptijd_d", "mean"),
        )
    )
    causality_df["Voorraadstatus"] = causality_df["Direct_voorraad"].apply(
        lambda x: "Direct uit voorraad" if x else "Wachten op nieuwe partij"
    )

    # 4. Vrachtwagen-ritten per route (verklaart Uit_voorraad -> Geleverd verschil)
    vw = ds.vrachtwagens.copy()
    vw_summary = (
        vw.groupby("Route", as_index=False)
        .agg(
            Ritten=("Route", "count"),
            Tafels=("Tafels", "sum"),
            Gem_laadvloer_m2=("Laadvloer_m2", "mean"),
            Gem_laadtijd_min=("Laadtijd_min", "mean"),
        )
        .sort_values("Ritten", ascending=False)
    )

    # 5. Top-producten om vooruit aan te leggen (grootste aandeel niet-direct uit voorraad + volume)
    sku_prio = (
        ko_m.groupby("StockCode", as_index=False)
        .agg(
            Orders=("Ordernr", "count"),
            Tafels=("Aantal", "sum"),
            Niet_op_voorraad_orders=("Direct_voorraad", lambda s: int((~s).sum())),
            Te_laat_orders=("Te_laat", "sum"),
        )
        .merge(ds.w4.artikelen[["StockCode", "Artikelnaam", "Productgroep", "Materiaal"]], on="StockCode", how="left")
        .sort_values(["Niet_op_voorraad_orders", "Tafels"], ascending=False)
        .reset_index(drop=True)
    )

    return {
        "country_df": country_df,
        "regio_df": regio_df,
        "causality_df": causality_df,
        "vrachtwagens_df": vw_summary,
        "sku_prio_df": sku_prio,
        "orders_df": ko_m,
    }
