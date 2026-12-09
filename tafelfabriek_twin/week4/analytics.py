"""KPI-berekeningen, marges, offerte-TCO, ABC-voorraad, capaciteit & definitiekaarten voor Week 4."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import pandas as pd

from week4.loader import CleanDataset


def fmt_nl(val: float, decimals: int = 0) -> str:
    """Formatteer getal volgens Nederlandse notatie (punt voor duizendtallen, komma voor decimalen)."""
    s = f"{float(val):,.{decimals}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_nl_signed(val: float, decimals: int = 0) -> str:
    """Formatteer getal met expliciet +/- teken volgens Nederlandse notatie."""
    s = f"{float(val):+,.{decimals}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")

DEFINITIEKAARTEN: List[Dict[str, str]] = [
    {
        "KPI": "Omzet (€)",
        "Formule": "SUM(Aantal * Verkoopprijs) over opgeschoonde Verkoop (excl. negatieve retourregels)",
        "Bronnen": "Verkoop/verkoop_*.csv",
        "Detailniveau": "Factuurregel -> Maand / Productgroep / Klant",
        "Doel": "Geen norm in opdracht",
        "Eigenaar": "Commercieel Directeur",
        "Verversing": "Maandelijks (bij nieuwe verkoop-CSV)",
    },
    {
        "KPI": "Werkelijke Brutomarge (%)",
        "Formule": "(Omzet - Werkelijke materiaalkost [EUR/plank * Stuklijst] - Bewerkingskost) / Omzet * 100",
        "Bronnen": "Verkoop, Inkoop_ERP, Stamdata/stuklijst, koersen, artikelen",
        "Detailniveau": "Maand & Houtsoort (Eiken / Noten / Teak)",
        "Doel": "Geen norm in opdracht",
        "Eigenaar": "Directie & Inkoop",
        "Verversing": "Maandelijks",
    },
    {
        "KPI": "Prijs per plank (EUR)",
        "Formule": "SUM(Regeltotaal_EUR) / SUM(Aantal) per leverancier en maand",
        "Bronnen": "Inkoop_ERP, Stamdata/koersen, leveranciers",
        "Detailniveau": "Leverancier x Grondstof x Maand",
        "Doel": "Geen norm in opdracht",
        "Eigenaar": "Duo Supply Chain / Inkoop",
        "Verversing": "Maandelijks",
    },
    {
        "KPI": "Omloopsnelheid & Dekking",
        "Formule": "Omloop = Kostprijs verkopen (jaarbasis) / Gem. voorraadwaarde; Dekking = Voorraad / Gem. maandvraag",
        "Bronnen": "Voorraad/*.csv, Verkoop, Stamdata/artikelen, stuklijst",
        "Detailniveau": "StockCode & ABC-klasse (A/B/C)",
        "Doel": "Geen norm in opdracht",
        "Eigenaar": "Duo Voorraad / Planning",
        "Verversing": "Maandelijks (peildatum einde maand)",
    },
    {
        "KPI": "Station-bezetting (%)",
        "Formule": "Gewerkte productie-uren / Netto beschikbare roosteruren (Rooster - Afwezigheid + Invallers) * 100",
        "Bronnen": "Logboeken/productie, afwezigheid, invallers, Stamdata/rooster, productielijnen",
        "Detailniveau": "Productielijn (L1–L4) x Maand",
        "Doel": "Geen norm in opdracht",
        "Eigenaar": "Operations Manager",
        "Verversing": "Maandelijks",
    },
    {
        "KPI": "Afkeurpercentage (%)",
        "Formule": "SUM(Aantal_afgekeurd L1–L4) / (SUM(Aantal_goed op eindstation L4 Meetbank) + SUM(Aantal_afgekeurd)) * 100",
        "Bronnen": "Logboeken/uitval_*.csv, productie_*.csv (L4 = gereed product)",
        "Detailniveau": "Keten (t.o.v. L4 gereed product) & per station (L1–L4)",
        "Doel": "Geen norm in opdracht",
        "Eigenaar": "Kwaliteit / Meetbank",
        "Verversing": "Maandelijks",
    },
]


def _filtered_verkoop(ds: CleanDataset, periodes: Optional[List[str]], productgroepen: Optional[List[str]]) -> pd.DataFrame:
    v = ds.verkoop.merge(
        ds.artikelen[["StockCode", "Productgroep", "Materiaal", "GrondstofID", "Standaard_materiaalkost", "Bewerkingskost"]],
        on="StockCode",
        how="left",
    )
    if periodes:
        v = v[v["Periode"].isin(periodes)]
    if productgroepen:
        v = v[v["Productgroep"].isin(productgroepen)]
    return v


def _monthly_plank_eur_map(ds: CleanDataset) -> Dict[Tuple[str, str], float]:
    """Werkelijke gewogen inkoopprijs per plank in EUR per (Periode, GrondstofID), met fallback op standaardprijs."""
    ink = ds.inkoop.groupby(["Periode", "GrondstofID"], as_index=False).agg(
        totaal_eur=("Regeltotaal_EUR", "sum"),
        aantal=("Aantal", "sum"),
    )
    ink["eur_per_plank"] = ink["totaal_eur"] / ink["aantal"].clip(lower=1)
    mp: Dict[Tuple[str, str], float] = {
        (str(r["Periode"]), str(r["GrondstofID"])): float(r["eur_per_plank"])
        for _, r in ink.iterrows()
    }
    # Fallback naar laatste bekende prijs van die grondstof, of standaardprijs
    std_map = dict(zip(ds.grondstoffen["GrondstofID"], ds.grondstoffen["Standaard_prijs_eur"]))
    last_known = dict(std_map)
    for p in ds.kalender["Periode"].tolist():
        for gid in ds.grondstoffen["GrondstofID"].tolist():
            if (p, gid) in mp:
                last_known[gid] = mp[(p, gid)]
            else:
                mp[(p, gid)] = float(last_known[gid])
    return mp


def compute_overview_and_margin(
    ds: CleanDataset,
    periodes: Optional[List[str]] = None,
    productgroepen: Optional[List[str]] = None,
) -> Dict[str, object]:
    """Bereken KPI's voor Pagina 1 (Overzicht) en maandreeks Omzet vs Werkelijke Brutomarge."""
    v = _filtered_verkoop(ds, periodes, productgroepen)
    v = v.merge(ds.stuklijst[["StockCode", "Aantal_per_tafel"]], on="StockCode", how="left")
    plank_map = _monthly_plank_eur_map(ds)

    v["Plank_EUR"] = [
        plank_map.get((str(p), str(g)), 20.0)
        for p, g in zip(v["Periode"], v["GrondstofID"])
    ]
    v["Werk_materiaal"] = v["Aantal"] * v["Aantal_per_tafel"] * v["Plank_EUR"]
    v["Werk_bewerking"] = v["Aantal"] * v["Bewerkingskost"]
    v["Werk_marge"] = v["Omzet"] - v["Werk_materiaal"] - v["Werk_bewerking"]
    v["Std_marge"] = v["Omzet"] - v["Aantal"] * (v["Standaard_materiaalkost"] + v["Bewerkingskost"])

    monthly = (
        v.groupby(["Periode", "Jaar", "Maand"], as_index=False)
        .agg(
            Omzet=("Omzet", "sum"),
            Werk_marge=("Werk_marge", "sum"),
            Std_marge=("Std_marge", "sum"),
            Aantal=("Aantal", "sum"),
        )
        .sort_values("Periode")
    )
    monthly["Werk_marge_pct"] = (monthly["Werk_marge"] / monthly["Omzet"].clip(lower=1)) * 100.0
    monthly["Std_marge_pct"] = (monthly["Std_marge"] / monthly["Omzet"].clip(lower=1)) * 100.0

    # Vergelijking 2026 vs zelfde maanden in 2025 (of huidige selectie vs vorig jaar)
    v26 = v[v["Jaar"] == 2026]
    months_26 = sorted(v26["Maand"].unique().tolist())
    v25_comp = v[(v["Jaar"] == 2025) & (v["Maand"].isin(months_26))] if months_26 else v[v["Jaar"] == 2025]

    omzet_cur = float(v26["Omzet"].sum()) if len(v26) else float(v["Omzet"].sum())
    omzet_vj = float(v25_comp["Omzet"].sum()) if len(v25_comp) else 0.0
    marge_cur_eur = float(v26["Werk_marge"].sum()) if len(v26) else float(v["Werk_marge"].sum())
    marge_cur_pct = (100.0 * marge_cur_eur / omzet_cur) if omzet_cur > 0 else 0.0
    marge_vj_pct = (100.0 * float(v25_comp["Werk_marge"].sum()) / omzet_vj) if omzet_vj > 0 else 0.0

    # Productie & Uitval (let op: Logboeken lopen 2025-11 t/m 2026-10)
    prod = ds.productie.merge(ds.artikelen[["StockCode", "Productgroep"]], on="StockCode", how="left")
    uit = ds.uitval.merge(ds.artikelen[["StockCode", "Productgroep"]], on="StockCode", how="left")
    if periodes:
        prod = prod[prod["Periode"].isin(periodes)]
        uit = uit[uit["Periode"].isin(periodes)]
    if productgroepen:
        prod = prod[prod["Productgroep"].isin(productgroepen)]
        uit = uit[uit["Productgroep"].isin(productgroepen)]

    # Gereed product = alleen eindstation L4 (Meetbank), anders tel je elke tafel 4x mee (L1+L2+L3+L4)!
    prod_l4 = prod[prod["ProductielijnID"] == "L4"]
    tot_goed = float(prod_l4["Aantal_goed"].sum())
    tot_afkeur = float(uit["Aantal_afgekeurd"].sum())
    afkeur_pct = (100.0 * tot_afkeur / (tot_goed + tot_afkeur)) if (tot_goed + tot_afkeur) > 0 else 0.0

    # Voorraadwaarde laatste peildatum in selectie
    vg = ds.voorraad_gereed.merge(ds.artikelen[["StockCode", "Productgroep", "Standaard_materiaalkost", "Bewerkingskost"]], on="StockCode", how="left")
    vgr = ds.voorraad_grondstof.merge(ds.grondstoffen[["GrondstofID", "Standaard_prijs_eur"]], on="GrondstofID", how="left")
    if periodes:
        vg_sub = vg[vg["Periode"].isin(periodes)]
        vgr_sub = vgr[vgr["Periode"].isin(periodes)]
        if len(vg_sub):
            vg = vg_sub
        if len(vgr_sub):
            vgr = vgr_sub
    if productgroepen:
        vg = vg[vg["Productgroep"].isin(productgroepen)]

    last_vg_p = vg["Periode"].max() if len(vg) else ""
    last_vgr_p = vgr["Periode"].max() if len(vgr) else ""
    vg_last = vg[vg["Periode"] == last_vg_p]
    vgr_last = vgr[vgr["Periode"] == last_vgr_p]
    val_gereed = float((vg_last["Voorraad_stuks"] * (vg_last["Standaard_materiaalkost"] + vg_last["Bewerkingskost"])).sum())
    val_grond = float((vgr_last["Voorraad_planken"] * vgr_last["Standaard_prijs_eur"]).sum())
    voorraadwaarde = val_gereed + val_grond

    # Bezetting (gemiddeld over stations in selectie)
    cap_df = compute_capaciteit_analysis(ds, periodes, productgroepen)["stations"]
    gem_bezetting = float(cap_df["Bezetting_pct"].mean()) if len(cap_df) else 0.0
    knelpunt_row = cap_df.sort_values("Bezetting_pct", ascending=False).iloc[0] if len(cap_df) else None

    return {
        "verkoop_enriched": v,
        "monthly": monthly,
        "omzet_cur": omzet_cur,
        "omzet_vj": omzet_vj,
        "marge_cur_eur": marge_cur_eur,
        "marge_cur_pct": marge_cur_pct,
        "marge_vj_pct": marge_vj_pct,
        "gem_bezetting": gem_bezetting,
        "knelpunt": knelpunt_row["Productielijn"] if knelpunt_row is not None else "-",
        "knelpunt_pct": float(knelpunt_row["Bezetting_pct"]) if knelpunt_row is not None else 0.0,
        "afkeur_pct": afkeur_pct,
        "voorraadwaarde": voorraadwaarde,
        "val_gereed": val_gereed,
        "val_grond": val_grond,
        "last_voorraad_periode": last_vg_p,
    }


def compute_inkoop_analysis(
    ds: CleanDataset,
    periodes: Optional[List[str]] = None,
    productgroepen: Optional[List[str]] = None,
) -> Dict[str, object]:
    """Bereken Pagina 2 (Inkoop): prijs/plank per leverancier per maand, marge/houtsoort/maand & offertes."""
    ink = ds.inkoop.merge(ds.leveranciers[["SupplierID", "Leverancier", "Land"]], on="SupplierID", how="left")
    ink = ink.merge(ds.grondstoffen[["GrondstofID", "Materiaal", "Standaard_prijs_eur"]], on="GrondstofID", how="left")
    if periodes:
        ink = ink[ink["Periode"].isin(periodes)]

    price_by_sup_month = (
        ink.groupby(["Periode", "SupplierID", "Leverancier", "GrondstofID", "Materiaal"], as_index=False)
        .agg(Aantal=("Aantal", "sum"), Totaal_EUR=("Regeltotaal_EUR", "sum"))
        .sort_values(["Periode", "Materiaal", "Leverancier"])
    )
    price_by_sup_month["Prijs_per_plank_EUR"] = price_by_sup_month["Totaal_EUR"] / price_by_sup_month["Aantal"].clip(lower=1)

    # Marge per houtsoort per maand
    ov = compute_overview_and_margin(ds, periodes, productgroepen)
    v = ov["verkoop_enriched"]
    marge_hout_maand = (
        v.groupby(["Periode", "Materiaal"], as_index=False)
        .agg(Omzet=("Omzet", "sum"), Werk_marge=("Werk_marge", "sum"), Aantal=("Aantal", "sum"))
        .sort_values(["Periode", "Materiaal"])
    )
    marge_hout_maand["Marge_pct"] = (marge_hout_maand["Werk_marge"] / marge_hout_maand["Omzet"].clip(lower=1)) * 100.0

    # Huidige benchmark vs offertes (jaarkosten TCO)
    tco_rows: List[Dict[str, object]] = []
    latest_by_sup = (
        ds.inkoop.sort_values("Periode")
        .groupby(["GrondstofID", "SupplierID"], as_index=False)
        .agg(Aantal=("Aantal", "sum"), Totaal_EUR=("Regeltotaal_EUR", "sum"))
    )
    # Laatste maandprijs per (GrondstofID, SupplierID) voor eerlijke vergelijking met huidig contract
    last_periode_sup = (
        ds.inkoop.sort_values("Periode")
        .groupby(["GrondstofID", "SupplierID", "Periode"], as_index=False)
        .agg(Aantal=("Aantal", "sum"), Totaal_EUR=("Regeltotaal_EUR", "sum"))
        .sort_values("Periode")
        .groupby(["GrondstofID", "SupplierID"], as_index=False)
        .last()
    )
    last_periode_sup["Laatste_EUR"] = last_periode_sup["Totaal_EUR"] / last_periode_sup["Aantal"].clip(lower=1)
    sup_price_map = {
        (str(r["GrondstofID"]), str(r["SupplierID"])): float(r["Laatste_EUR"])
        for _, r in last_periode_sup.iterrows()
    }
    fallback_price_map = dict(zip(ds.grondstoffen["GrondstofID"], ds.grondstoffen["Standaard_prijs_eur"]))

    for _, req in ds.offerteaanvraag.iterrows():
        gid = str(req["GrondstofID"])
        vol = int(req["Jaarbehoefte_planken"])
        cur_sup = str(req["SupplierID_huidig"])
        cur_sup_name = str(ds.leveranciers.loc[ds.leveranciers["SupplierID"] == cur_sup, "Leverancier"].iloc[0])
        mat = str(ds.grondstoffen.loc[ds.grondstoffen["GrondstofID"] == gid, "Materiaal"].iloc[0])
        cur_px = float(sup_price_map.get((gid, cur_sup), fallback_price_map.get(gid, 20.0)))
        cur_tco = round(vol * cur_px, 0)

        tco_rows.append(
            {
                "GrondstofID": gid,
                "Houtsoort": mat,
                "Behoefte_planken": vol,
                "OfferteID": f"HUIDIG ({cur_sup})",
                "Aanbieder": f"Huidig: {cur_sup_name}",
                "Staffelprijs_EUR": round(cur_px, 2),
                "Plankkosten_EUR": cur_tco,
                "Vaste_en_afschrijving_EUR": 0.0,
                "Jaarkosten_TCO_EUR": cur_tco,
                "Verschil_vs_huidig_EUR": 0.0,
                "Levertijd_dagen": int(ds.leveranciers.loc[ds.leveranciers["SupplierID"] == cur_sup, "Gem_levertijd_dagen"].iloc[0]),
                "Capaciteit_opmerking": "Huidig contract (laatste factuurprijs)",
                "Is_huidig": True,
            }
        )

        sub_rules = ds.offerteregels[ds.offerteregels["GrondstofID"] == gid]
        for oid in sub_rules["OfferteID"].unique().tolist():
            off_row = ds.offertes[ds.offertes["OfferteID"] == oid].iloc[0]
            rules_o = sub_rules[sub_rules["OfferteID"] == oid].sort_values("Vanaf_planken_per_jaar")

            # Capaciteitscheck: zelf maken (OF-2611-29) heeft max 5.000 planken/jr totaal;
            # per houtsoort getoetst met 100% van de vaste + afschrijvingslasten zodat besparing hard is.
            cap_total = float(off_row["Capaciteit_planken_per_jaar"] or 0.0)
            eff_vol = vol
            cap_note = "Volledig volume mogelijk"
            if cap_total > 0:
                eff_vol = min(vol, int(cap_total))
                if vol <= cap_total:
                    cap_note = f"Past in eigen cap. ({fmt_nl(vol)}/{fmt_nl(cap_total)} planken/jr)"
                else:
                    cap_note = f"Max {fmt_nl(cap_total)}/jr zelf; rest extern"

            # Zoek passende staffel
            matched = None
            for _, rl in rules_o.iterrows():
                vmin = float(rl["Vanaf_planken_per_jaar"] or 0.0)
                vmax = float(rl["Tot_planken_per_jaar"]) if pd.notna(rl["Tot_planken_per_jaar"]) else 1e9
                if vmin <= eff_vol <= vmax:
                    matched = rl
                    break
            if matched is None:
                matched = rules_o.iloc[0]
                cap_note = "Minimum/maximum staffel afwijkend — controleer afname"

            looptijd = max(1, int(off_row["Looptijd_jaren"]))
            px_eur = float(matched["Prijs_per_plank_EUR"])
            qual_yr = float(matched["Kwalificatie_per_grondstof_eur"] or 0.0) / looptijd
            once_yr = float(off_row["Eenmalige_kosten_eur"] or 0.0) / looptijd
            fixed_yr = float(off_row["Vaste_kosten_per_jaar_eur"] or 0.0)
            # LET OP: Reeds_uitgegeven_eur (sunk cost €26.000) wordt bewust NIET meegenomen in TCO!

            plank_cost = eff_vol * px_eur
            rem_cost = max(0, vol - eff_vol) * cur_px
            tco_yr = round(plank_cost + rem_cost + qual_yr + once_yr + fixed_yr, 0)

            tco_rows.append(
                {
                    "GrondstofID": gid,
                    "Houtsoort": mat,
                    "Behoefte_planken": vol,
                    "OfferteID": oid,
                    "Aanbieder": str(off_row["Leverancier"]),
                    "Staffelprijs_EUR": round(px_eur, 2),
                    "Plankkosten_EUR": round(plank_cost + rem_cost, 0),
                    "Vaste_en_afschrijving_EUR": round(qual_yr + once_yr + fixed_yr, 0),
                    "Jaarkosten_TCO_EUR": tco_yr,
                    "Verschil_vs_huidig_EUR": round(tco_yr - cur_tco, 0),
                    "Levertijd_dagen": int(off_row["Levertijd_dagen"]),
                    "Capaciteit_opmerking": cap_note,
                    "Is_huidig": False,
                }
            )

    tco_df = pd.DataFrame(tco_rows).sort_values(["GrondstofID", "Jaarkosten_TCO_EUR"]).reset_index(drop=True)
    # Markeer de goedkoopste keuze per houtsoort (rekening houdend dat OF-2611-29 max 5.000 planken/jr heeft)
    best_idx = tco_df.groupby("GrondstofID")["Jaarkosten_TCO_EUR"].idxmin()
    tco_df["Aanbevolen"] = tco_df.index.isin(best_idx.values)
    totale_besparing_eur = float(-tco_df.loc[tco_df["Aanbevolen"], "Verschil_vs_huidig_EUR"].clip(upper=0).sum())

    return {
        "inkoop_filtered": ink,
        "price_by_sup_month": price_by_sup_month,
        "marge_hout_maand": marge_hout_maand,
        "tco_df": tco_df,
        "totale_besparing_eur": totale_besparing_eur,
    }


def compute_voorraad_analysis(
    ds: CleanDataset,
    periodes: Optional[List[str]] = None,
    productgroepen: Optional[List[str]] = None,
) -> Dict[str, object]:
    """Bereken Pagina 3 (Voorraad): ABC-analyse, omloopsnelheid, dekking in maanden, stockout-maanden, planken in weken."""
    v = _filtered_verkoop(ds, periodes, productgroepen)
    n_months = max(1, v["Periode"].nunique())
    ann_factor = 12.0 / n_months

    abc = (
        v.groupby(["StockCode", "Productgroep", "Materiaal", "Standaard_materiaalkost", "Bewerkingskost"], as_index=False)
        .agg(Omzet=("Omzet", "sum"), Aantal=("Aantal", "sum"))
        .sort_values("Omzet", ascending=False)
    )
    tot_rev = max(1.0, float(abc["Omzet"].sum()))
    abc["Cum_omzet_pct"] = 100.0 * abc["Omzet"].cumsum() / tot_rev
    abc["ABC_klasse"] = abc["Cum_omzet_pct"].map(lambda p: "A" if p <= 80.5 else ("B" if p <= 95.5 else "C"))

    vg = ds.voorraad_gereed.merge(ds.artikelen[["StockCode", "Productgroep"]], on="StockCode", how="left")
    if periodes:
        vg_sub = vg[vg["Periode"].isin(periodes)]
        if len(vg_sub):
            vg = vg_sub
    if productgroepen:
        vg = vg[vg["Productgroep"].isin(productgroepen)]

    last_p = vg["Periode"].max() if len(vg) else ""
    vg_stats = vg.groupby("StockCode", as_index=False).agg(
        Gem_voorraad_stuks=("Voorraad_stuks", "mean"),
        Maanden_nul=("Voorraad_stuks", lambda s: int((s == 0).sum())),
    )
    vg_last = vg[vg["Periode"] == last_p][["StockCode", "Voorraad_stuks"]].rename(columns={"Voorraad_stuks": "Laatste_voorraad"})

    abc = abc.merge(vg_stats, on="StockCode", how="left").merge(vg_last, on="StockCode", how="left").fillna(0)
    abc["Standaard_kostprijs"] = abc["Standaard_materiaalkost"] + abc["Bewerkingskost"]
    abc["Gem_maandvraag"] = abc["Aantal"] / n_months
    abc["Dekking_maanden"] = abc["Laatste_voorraad"] / abc["Gem_maandvraag"].clip(lower=0.1)
    abc["Gem_voorraadwaarde"] = abc["Gem_voorraad_stuks"] * abc["Standaard_kostprijs"]
    abc["Jaar_COGS"] = abc["Aantal"] * ann_factor * abc["Standaard_kostprijs"]
    abc["Omloopsnelheid"] = abc["Jaar_COGS"] / abc["Gem_voorraadwaarde"].clip(lower=1.0)

    class_summary = (
        abc.groupby("ABC_klasse", as_index=False)
        .agg(
            Artikelen=("StockCode", "count"),
            Omzet=("Omzet", "sum"),
            Gem_voorraadwaarde=("Gem_voorraadwaarde", "sum"),
            Jaar_COGS=("Jaar_COGS", "sum"),
            Maanden_nul=("Maanden_nul", "sum"),
        )
        .sort_values("ABC_klasse")
    )
    class_summary["Omloopsnelheid"] = class_summary["Jaar_COGS"] / class_summary["Gem_voorraadwaarde"].clip(lower=1.0)

    # Grondstof: planken in weken
    v_bom = v.merge(ds.stuklijst[["StockCode", "Aantal_per_tafel"]], on="StockCode", how="left")
    v_bom["Planken_verbruik"] = v_bom["Aantal"] * v_bom["Aantal_per_tafel"]
    n_weeks = n_months * 4.33
    plank_use = v_bom.groupby("GrondstofID", as_index=False).agg(Totaal_verbruik=("Planken_verbruik", "sum"))
    plank_use["Weekverbruik"] = plank_use["Totaal_verbruik"] / max(1.0, n_weeks)

    vgr = ds.voorraad_grondstof
    if periodes:
        vgr_sub = vgr[vgr["Periode"].isin(periodes)]
        if len(vgr_sub):
            vgr = vgr_sub
    last_vgr_p = vgr["Periode"].max() if len(vgr) else ""
    vgr_last = vgr[vgr["Periode"] == last_vgr_p][["GrondstofID", "Voorraad_planken"]]
    max_sup_lt = (
        ds.leveranciers.sort_values("Gem_levertijd_dagen", ascending=False)
        .groupby("GrondstofID", as_index=False)
        .first()[["GrondstofID", "Leverancier", "Gem_levertijd_dagen"]]
        .rename(columns={"Leverancier": "Langste_leverancier", "Gem_levertijd_dagen": "Max_levertijd_dagen"})
    )
    planken_df = (
        ds.grondstoffen[["GrondstofID", "Materiaal", "Standaard_prijs_eur"]]
        .merge(vgr_last, on="GrondstofID", how="left")
        .merge(plank_use, on="GrondstofID", how="left")
        .merge(max_sup_lt, on="GrondstofID", how="left")
        .fillna(0)
    )
    planken_df["Dekking_weken"] = planken_df["Voorraad_planken"] / planken_df["Weekverbruik"].clip(lower=0.1)
    planken_df["Levertijd_weken"] = planken_df["Max_levertijd_dagen"] / 7.0

    # Laatste peildatum voorraadwaarde (verhuisd van Pagina 1 naar Pagina 3: Doel van voorraad)
    vg_last_full = abc["Laatste_voorraad"] * abc["Standaard_kostprijs"]
    val_gereed_last = float(vg_last_full.sum())
    val_grond_last = float((planken_df["Voorraad_planken"] * planken_df["Standaard_prijs_eur"]).sum())
    val_totaal_last = val_gereed_last + val_grond_last

    # Kapitaal boven streefdekking (> 1,5 maand) of in C-klasse
    excess_stuks = (abc["Laatste_voorraad"] - (abc["Gem_maandvraag"] * 1.5)).clip(lower=0.0)
    excess_kapitaal_eur = float((excess_stuks * abc["Standaard_kostprijs"]).sum())
    a_stockouts = int(abc.loc[abc["ABC_klasse"] == "A", "Maanden_nul"].sum())
    tot_stockouts = int(abc["Maanden_nul"].sum())

    return {
        "abc": abc,
        "class_summary": class_summary,
        "planken_df": planken_df,
        "last_periode": last_p,
        "val_gereed": val_gereed_last,
        "val_grond": val_grond_last,
        "voorraadwaarde": val_totaal_last,
        "excess_kapitaal_eur": excess_kapitaal_eur,
        "a_stockouts": a_stockouts,
        "tot_stockouts": tot_stockouts,
    }


def compute_capaciteit_analysis(
    ds: CleanDataset,
    periodes: Optional[List[str]] = None,
    productgroepen: Optional[List[str]] = None,
) -> Dict[str, object]:
    """Bereken Pagina 4 (Capaciteit): bezetting, max output, afwezigheid, invallers, loonkosten & afkeur per station."""
    prod = ds.productie.merge(ds.artikelen[["StockCode", "Productgroep"]], on="StockCode", how="left")
    uit = ds.uitval.merge(ds.artikelen[["StockCode", "Productgroep"]], on="StockCode", how="left")
    afw = ds.afwezigheid.merge(ds.medewerkers[["MedewerkerID", "ProductielijnID"]], on="MedewerkerID", how="left")
    inv = ds.invallers

    if periodes:
        prod = prod[prod["Periode"].isin(periodes)]
        uit = uit[uit["Periode"].isin(periodes)]
        afw = afw[afw["Periode"].isin(periodes)]
        inv = inv[inv["Periode"].isin(periodes)]
    if productgroepen:
        prod = prod[prod["Productgroep"].isin(productgroepen)]
        uit = uit[uit["Productgroep"].isin(productgroepen)]

    n_months = max(1, prod["Periode"].nunique() if len(prod) else 12)
    # Werkdagen per maand ~ 21.5 werkdagen * 8 uur = 172 roosteruren per FTE (of naar ratio contracturen)
    mw_station = (
        ds.medewerkers.groupby("ProductielijnID", as_index=False)
        .agg(
            Medewerkers=("MedewerkerID", "count"),
            Contracturen_week=("Contracturen_per_week", "sum"),
            Maand_salaris_EUR=("Bruto_maandsalaris_eur", "sum"),
        )
    )
    mw_station["Loonkosten_periode_EUR"] = mw_station["Maand_salaris_EUR"] * n_months

    p_grp = prod.groupby("ProductielijnID", as_index=False).agg(
        Aantal_goed=("Aantal_goed", "sum"),
        Arbeidsuren=("Arbeidsuren", "sum"),
    )
    u_grp = uit.groupby("ProductielijnID", as_index=False).agg(Aantal_afgekeurd=("Aantal_afgekeurd", "sum"))
    a_grp = afw.groupby("ProductielijnID", as_index=False).agg(Afwezig_uren=("Uren", "sum"))
    i_grp = inv.groupby("ProductielijnID", as_index=False).agg(Invaller_uren=("Uren", "sum"))

    st_df = (
        ds.productielijnen.merge(mw_station, on="ProductielijnID", how="left")
        .merge(p_grp, on="ProductielijnID", how="left")
        .merge(u_grp, on="ProductielijnID", how="left")
        .merge(a_grp, on="ProductielijnID", how="left")
        .merge(i_grp, on="ProductielijnID", how="left")
        .fillna(0)
    )
    st_df["Bruto_rooster_uren"] = st_df["Contracturen_week"] * (n_months * 4.33)
    st_df["Netto_beschikbare_uren"] = (st_df["Bruto_rooster_uren"] - st_df["Afwezig_uren"] + st_df["Invaller_uren"]).clip(lower=1.0)
    st_df["Invaller_kosten_EUR"] = st_df["Invaller_uren"] * 28.0
    st_df["Totale_loonkosten_EUR"] = st_df["Loonkosten_periode_EUR"] + st_df["Invaller_kosten_EUR"]
    st_df["Bezetting_pct"] = (100.0 * st_df["Arbeidsuren"] / st_df["Netto_beschikbare_uren"]).clip(upper=140.0)
    st_df["Max_output_tafels"] = (st_df["Netto_beschikbare_uren"] * st_df["Capaciteit_per_uur"]).round(0)
    st_df["Afkeur_pct"] = 100.0 * st_df["Aantal_afgekeurd"] / (st_df["Aantal_goed"] + st_df["Aantal_afgekeurd"]).clip(lower=1)

    uitval_redenen = (
        uit.groupby(["ProductielijnID", "Afkeurreden"], as_index=False)
        .agg(Aantal_afgekeurd=("Aantal_afgekeurd", "sum"))
        .sort_values("Aantal_afgekeurd", ascending=False)
    )

    # Tijdreeks per maand (Over de tijd): Knelpunt L3 Afwerking bezetting + afwezigheid vs. Voorraad gereed product
    l3_contract_wk = float(
        ds.medewerkers[ds.medewerkers["ProductielijnID"] == "L3"]["Contracturen_per_week"].sum()
    )
    l3_bruto_mnd = max(1.0, l3_contract_wk * 4.33)

    prod_m_l3 = (
        prod[prod["ProductielijnID"] == "L3"]
        .groupby("Periode", as_index=False)
        .agg(L3_arbeidsuren=("Arbeidsuren", "sum"), L3_goed=("Aantal_goed", "sum"))
    )
    afw_m_l3 = (
        afw[afw["ProductielijnID"] == "L3"]
        .groupby("Periode", as_index=False)
        .agg(L3_afwezig_uren=("Uren", "sum"))
    )
    inv_m_l3 = (
        inv[inv["ProductielijnID"] == "L3"]
        .groupby("Periode", as_index=False)
        .agg(L3_invaller_uren=("Uren", "sum"))
    )

    vg_filt = ds.voorraad_gereed.merge(ds.artikelen[["StockCode", "Productgroep"]], on="StockCode", how="left")
    if productgroepen:
        vg_filt = vg_filt[vg_filt["Productgroep"].isin(productgroepen)]
    vg_m = (
        vg_filt.groupby("Periode", as_index=False)
        .agg(
            Voorraad_gereed_stuks=("Voorraad_stuks", "sum"),
            Stockout_skus=("Voorraad_stuks", lambda s: int((s == 0).sum())),
        )
    )

    log_periodes = sorted(prod["Periode"].unique().tolist())
    ts_df = pd.DataFrame({"Periode": log_periodes})
    ts_df = (
        ts_df.merge(prod_m_l3, on="Periode", how="left")
        .merge(afw_m_l3, on="Periode", how="left")
        .merge(inv_m_l3, on="Periode", how="left")
        .merge(vg_m, on="Periode", how="left")
        .fillna(0)
    )
    ts_df["L3_netto_uren"] = (l3_bruto_mnd - ts_df["L3_afwezig_uren"] + ts_df["L3_invaller_uren"]).clip(lower=40.0)
    ts_df["L3_bezetting_pct"] = (100.0 * ts_df["L3_arbeidsuren"] / ts_df["L3_netto_uren"]).clip(upper=140.0)

    return {
        "stations": st_df.sort_values("ProductielijnID"),
        "uitval_redenen": uitval_redenen,
        "monthly_l3_chain": ts_df.sort_values("Periode").reset_index(drop=True),
    }
