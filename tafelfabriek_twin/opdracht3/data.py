"""Eventlog, Replay-engine en analyses voor Opdracht 3 (Digitale Schaduw) van De Tafelfabriek."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from typing import Dict, List, Literal, Optional, Tuple

from shared import orderlijst_loader as ol

BOARD_STEPS: List[str] = [
    "Bij verkoop",
    "Op de stapel",
    "Bij planning",
    "Uit voorraad",
    "Zagerij",
    "Ketelwachtrij",
    "Ketel",
    "Afwerking en meetbank",
    "Verzending",
]

STANDARD_STEP_SPECS: List[Tuple[int, str, str, str, str, Literal["bezig", "wachten"]]] = [
    (1, "Bij verkoop", "Verkoop", "vrijgave", "bij_orderbureau", "wachten"),
    (2, "Op de stapel", "Orderbureau", "bij_orderbureau", "naar_planning", "wachten"),
    (3, "Bij planning", "Planning", "naar_planning", "bij_zagerij", "wachten"),
    (4, "Zagerij", "Zagerij", "bij_zagerij", "zagerij_klaar", "bezig"),
    (5, "Ketelwachtrij", "Ketel", "zagerij_klaar", "ketel_in", "wachten"),
    (6, "Ketel", "Ketel", "ketel_in", "ketel_uit", "bezig"),
    (7, "Afwerking en meetbank", "Afwerking en meetbank", "ketel_uit", "meetbank_klaar", "bezig"),
    (8, "Verzending", "Verzending", "meetbank_klaar", "geleverd", "wachten"),
]


@dataclass
class RoundOrderRow:
    order_id: str
    klant: str
    artikel: str
    kleur: str
    aantal: int
    spoed: bool
    waarde: int
    beloofd: Optional[int]
    uiterlijk: int
    heeft_papiertje: bool = True
    uit_voorraad: bool = False
    afgekeurd: int = 0
    is_herstel: bool = False
    vrijgave: Optional[int] = None
    bij_orderbureau: Optional[int] = None
    naar_planning: Optional[int] = None
    bij_zagerij: Optional[int] = None
    zagerij_klaar: Optional[int] = None
    ketel_in: Optional[int] = None
    ketel_uit: Optional[int] = None
    meetbank_klaar: Optional[int] = None
    geleverd: Optional[int] = None
    opmerking: str = ""


@dataclass
class EventLogRow:
    Order: str
    Stap_nr: int
    Stap: str
    Rol: str
    Begin_klok: int
    Eind_klok: int
    Duur: int
    Soort: Literal["bezig", "wachten"]
    Opmerking: str = ""


def build_f1_ronde1_default_rows() -> List[RoundOrderRow]:
    """Complete ronde voor Fabriek F1, Ronde 1 (orderlijst + naslag p.10 + herstelorders)."""
    return [
        RoundOrderRow(
            order_id="F1-R1-01",
            klant="Stadsschouwburg",
            artikel="Bijzettafel",
            kleur="wit",
            aantal=1,
            spoed=False,
            waarde=40,
            beloofd=15,
            uiterlijk=8,
            heeft_papiertje=True,
            uit_voorraad=True,
            afgekeurd=0,
            is_herstel=False,
            vrijgave=25,
            bij_orderbureau=25,
            naar_planning=21,
            geleverd=20,
            opmerking="Uit voorraad (V) — exacte tijden naslag p.10",
        ),
        RoundOrderRow(
            order_id="F1-R1-02",
            klant="Coworking De Werf",
            artikel="Eettafel",
            kleur="blauw",
            aantal=4,
            spoed=False,
            waarde=600,
            beloofd=12,
            uiterlijk=8,
            heeft_papiertje=True,
            uit_voorraad=False,
            afgekeurd=1,
            is_herstel=False,
            vrijgave=22,
            bij_orderbureau=22,
            naar_planning=21,
            bij_zagerij=20,
            zagerij_klaar=18,
            ketel_in=18,
            ketel_uit=17,
            meetbank_klaar=16,
            geleverd=5,
            opmerking="1 tafel afgekeurd (wachtte op 02-H1) — exacte tijden naslag p.10",
        ),
        RoundOrderRow(
            order_id="F1-R1-02-H1",
            klant="Coworking De Werf",
            artikel="Eettafel",
            kleur="blauw",
            aantal=1,
            spoed=False,
            waarde=0,
            beloofd=12,
            uiterlijk=8,
            heeft_papiertje=True,
            uit_voorraad=False,
            afgekeurd=0,
            is_herstel=True,
            vrijgave=16,
            bij_orderbureau=16,
            naar_planning=13,
            bij_zagerij=12,
            zagerij_klaar=11,
            ketel_in=8,
            ketel_uit=7,
            meetbank_klaar=6,
            geleverd=5,
            opmerking="Herstelorder bij 02 (via stapel van 3 [H3])",
        ),
        RoundOrderRow(
            order_id="F1-R1-03",
            klant="Café De Kroon",
            artikel="Statafel",
            kleur="blauw",
            aantal=3,
            spoed=False,
            waarde=270,
            beloofd=11,
            uiterlijk=4,
            heeft_papiertje=True,
            uit_voorraad=False,
            afgekeurd=0,
            is_herstel=False,
            vrijgave=21,
            bij_orderbureau=21,
            naar_planning=21,
            bij_zagerij=20,
            zagerij_klaar=16,
            ketel_in=16,
            ketel_uit=15,
            meetbank_klaar=14,
            geleverd=14,
            opmerking="Hele route op tijd — exacte tijden naslag p.10",
        ),
        RoundOrderRow(
            order_id="F1-R1-04",
            klant="Bibliotheek Zuid",
            artikel="Salontafel",
            kleur="wit",
            aantal=5,
            spoed=False,
            waarde=400,
            beloofd=10,
            uiterlijk=7,
            heeft_papiertje=True,
            uit_voorraad=False,
            afgekeurd=0,
            is_herstel=False,
            vrijgave=20,
            bij_orderbureau=19,
            naar_planning=16,
            bij_zagerij=15,
            zagerij_klaar=12,
            ketel_in=9,
            ketel_uit=8,
            meetbank_klaar=7,
            geleverd=6,
            opmerking="Geschat; te laat zonder afkeur (wachten op stapel + ketelwachtrij)",
        ),
        RoundOrderRow(
            order_id="F1-R1-05",
            klant="Woonwinkel Lindeboom",
            artikel="Eettafel",
            kleur="groen",
            aantal=5,
            spoed=False,
            waarde=1000,
            beloofd=6,
            uiterlijk=0,
            heeft_papiertje=True,
            uit_voorraad=False,
            afgekeurd=1,
            is_herstel=False,
            vrijgave=16,
            bij_orderbureau=16,
            naar_planning=13,
            bij_zagerij=12,
            zagerij_klaar=9,
            ketel_in=7,
            ketel_uit=6,
            meetbank_klaar=5,
            geleverd=1,
            opmerking="Geschat; 1 tafel afgekeurd (wachtte op 05-H1)",
        ),
        RoundOrderRow(
            order_id="F1-R1-05-H1",
            klant="Woonwinkel Lindeboom",
            artikel="Eettafel",
            kleur="groen",
            aantal=1,
            spoed=False,
            waarde=0,
            beloofd=6,
            uiterlijk=0,
            heeft_papiertje=True,
            uit_voorraad=False,
            afgekeurd=0,
            is_herstel=True,
            vrijgave=5,
            bij_orderbureau=5,
            naar_planning=4,
            bij_zagerij=4,
            zagerij_klaar=3,
            ketel_in=3,
            ketel_uit=2,
            meetbank_klaar=1,
            geleverd=1,
            opmerking="Geschat; herstelorder bij 05",
        ),
        RoundOrderRow(
            order_id="F1-R1-06",
            klant="Brasserie Aan de Gracht",
            artikel="Bijzettafel",
            kleur="wit",
            aantal=2,
            spoed=True,
            waarde=80,
            beloofd=10,
            uiterlijk=8,
            heeft_papiertje=True,
            uit_voorraad=True,
            afgekeurd=0,
            is_herstel=False,
            vrijgave=15,
            bij_orderbureau=15,
            naar_planning=15,
            geleverd=14,
            opmerking="Geschat; spoed uit voorraad (V)",
        ),
        RoundOrderRow(
            order_id="F1-R1-07",
            klant="Kantoorinrichting Noord",
            artikel="Statafel",
            kleur="blauw",
            aantal=5,
            spoed=False,
            waarde=450,
            beloofd=3,
            uiterlijk=0,
            heeft_papiertje=True,
            uit_voorraad=False,
            afgekeurd=0,
            is_herstel=False,
            vrijgave=13,
            bij_orderbureau=13,
            naar_planning=11,
            bij_zagerij=10,
            zagerij_klaar=7,
            ketel_in=5,
            ketel_uit=4,
            meetbank_klaar=3,
            geleverd=2,
            opmerking="Geschat (voorbeeldronde F1-R1)",
        ),
        RoundOrderRow(
            order_id="F1-R1-08",
            klant="Zorghotel Het Baken",
            artikel="Salontafel",
            kleur="wit",
            aantal=3,
            spoed=True,
            waarde=240,
            beloofd=8,
            uiterlijk=5,
            heeft_papiertje=True,
            uit_voorraad=False,
            afgekeurd=0,
            is_herstel=False,
            vrijgave=13,
            bij_orderbureau=13,
            naar_planning=13,
            bij_zagerij=13,
            zagerij_klaar=11,
            ketel_in=11,
            ketel_uit=10,
            meetbank_klaar=9,
            geleverd=8,
            opmerking="Geschat; spoedorder op tijd (sloeg stapel & ketelrij over)",
        ),
        RoundOrderRow(
            order_id="F1-R1-09",
            klant="Hotel De Gouden Leeuw",
            artikel="Bijzettafel",
            kleur="wit",
            aantal=3,
            spoed=False,
            waarde=120,
            beloofd=1,
            uiterlijk=0,
            heeft_papiertje=True,
            uit_voorraad=False,
            afgekeurd=0,
            is_herstel=False,
            vrijgave=11,
            bij_orderbureau=11,
            naar_planning=8,
            bij_zagerij=7,
            zagerij_klaar=5,
            ketel_in=4,
            ketel_uit=3,
            meetbank_klaar=2,
            geleverd=1,
            opmerking="Geschat (voorbeeldronde F1-R1)",
        ),
        RoundOrderRow(
            order_id="F1-R1-10",
            klant="Restaurant Het Veerhuis",
            artikel="Bijzettafel",
            kleur="groen",
            aantal=5,
            spoed=False,
            waarde=400,
            beloofd=1,
            uiterlijk=0,
            heeft_papiertje=True,
            uit_voorraad=False,
            afgekeurd=0,
            is_herstel=False,
            vrijgave=11,
            bij_orderbureau=10,
            naar_planning=8,
            bij_zagerij=6,
            zagerij_klaar=3,
            ketel_in=1,
            ketel_uit=0,
            opmerking="Geschat; bleef bij klok 0 steken na ketel (25% boete)",
        ),
        RoundOrderRow(
            order_id="F1-R1-11",
            klant="Interieurstudio Oost",
            artikel="Statafel",
            kleur="groen",
            aantal=3,
            spoed=False,
            waarde=360,
            beloofd=0,
            uiterlijk=0,
            heeft_papiertje=True,
            uit_voorraad=False,
            afgekeurd=0,
            is_herstel=False,
            vrijgave=10,
            bij_orderbureau=10,
            naar_planning=0,
            opmerking="Bleef bij klok 0 op de stapel van 3 liggen (Wat-als F, 25% boete)",
        ),
        RoundOrderRow(
            order_id="F1-R1-12",
            klant="Vakantiepark De Duinen",
            artikel="Eettafel",
            kleur="blauw",
            aantal=1,
            spoed=False,
            waarde=150,
            beloofd=0,
            uiterlijk=0,
            heeft_papiertje=False,
            uit_voorraad=False,
            afgekeurd=0,
            is_herstel=False,
            vrijgave=10,
            opmerking="Geen orderpapiertje gekregen / bleef bij verkoop",
        ),
    ]


def build_rows_from_xlsx(factory: str, ronde: int) -> List[RoundOrderRow]:
    """Laad klantorders uit orderlijsten_per_fabriek.xlsx met geschatte starttijden (bewerkbaar)."""
    all_data = ol.load_all_orders()
    raw = [r for r in all_data.get(factory, []) if r["ronde"] == ronde]
    rows: List[RoundOrderRow] = []
    for idx, r in enumerate(raw):
        afg = int(r["afgeven"])
        spoed = bool(r["spoed"])
        bel = max(0, afg - (5 if spoed else 10))
        aant = int(r["aantal"])
        t_ob = afg
        t_pl = afg if spoed else max(0, afg - 2)
        t_zg = max(0, t_pl - 1)
        t_zk = max(0, t_zg - max(1, (aant + 1) // 2))
        t_ki = t_zk if spoed else max(0, t_zk - (1 if idx % 2 == 0 else 2))
        t_ku = max(0, t_ki - 1)
        t_mk = max(0, t_ku - 1)
        t_gel = max(0, t_mk - 1)
        if t_ki == 0 and t_mk == 0:
            # Order haalde einde ronde niet
            rows.append(
                RoundOrderRow(
                    order_id=str(r["order"]),
                    klant=str(r["klant"]),
                    artikel=str(r["tafel"]),
                    kleur=str(r["kleur"]),
                    aantal=aant,
                    spoed=spoed,
                    waarde=int(r["waarde"]),
                    beloofd=bel,
                    uiterlijk=int(r["uiterlijk"]),
                    heeft_papiertje=True,
                    vrijgave=afg,
                    bij_orderbureau=t_ob,
                    naar_planning=0,
                    opmerking="Geschat (niet geleverd voor klok 0 — vul eigen tijden in)",
                )
            )
        else:
            rows.append(
                RoundOrderRow(
                    order_id=str(r["order"]),
                    klant=str(r["klant"]),
                    artikel=str(r["tafel"]),
                    kleur=str(r["kleur"]),
                    aantal=aant,
                    spoed=spoed,
                    waarde=int(r["waarde"]),
                    beloofd=bel,
                    uiterlijk=int(r["uiterlijk"]),
                    heeft_papiertje=True,
                    vrijgave=afg,
                    bij_orderbureau=t_ob,
                    naar_planning=t_pl,
                    bij_zagerij=t_zg,
                    zagerij_klaar=t_zk,
                    ketel_in=t_ki,
                    ketel_uit=t_ku,
                    meetbank_klaar=t_mk,
                    geleverd=t_gel,
                    opmerking="Geschat — vervang door eigen orderpapiertjes",
                )
            )
    return rows


def generate_eventlog(order_rows: List[RoundOrderRow], include_zero_duration: bool = False) -> List[EventLogRow]:
    """Zet de ordertijden om naar één eventlog-tabel volgens opdracht3_beschrijving.pdf."""
    events: List[EventLogRow] = []
    for row in order_rows:
        if not row.heeft_papiertje:
            continue
        if row.uit_voorraad:
            specs: List[Tuple[int, str, str, str, str, Literal["bezig", "wachten"]]] = [
                (1, "Bij verkoop", "Verkoop", "vrijgave", "bij_orderbureau", "wachten"),
                (2, "Op de stapel", "Orderbureau", "bij_orderbureau", "naar_planning", "wachten"),
                (3, "Uit voorraad", "Verzending", "naar_planning", "geleverd", "bezig"),
            ]
        else:
            specs = STANDARD_STEP_SPECS

        for nr, stap, rol, f_begin, f_end, soort in specs:
            b_val = getattr(row, f_begin)
            e_val = getattr(row, f_end)
            if b_val is None or e_val is None:
                continue
            b_int = int(b_val)
            e_int = int(e_val)
            if b_int < e_int:
                continue
            duur = b_int - e_int
            if not include_zero_duration and duur == 0:
                continue
            events.append(
                EventLogRow(
                    Order=row.order_id,
                    Stap_nr=nr,
                    Stap=stap,
                    Rol=rol,
                    Begin_klok=b_int,
                    Eind_klok=e_int,
                    Duur=duur,
                    Soort=soort,
                    Opmerking=row.opmerking,
                )
            )
    return events


def round_row_to_order_record(row: RoundOrderRow):
    """Zet een centrale RoundOrderRow om naar een OrderRecord voor Opdracht 2B/2C."""
    from opdracht2 import data as d2

    v = row.vrijgave if row.vrijgave is not None else 20
    ob = row.bij_orderbureau if row.bij_orderbureau is not None else v
    pl = row.naar_planning if row.naar_planning is not None else ob
    bz = row.bij_zagerij if row.bij_zagerij is not None else pl
    zk = row.zagerij_klaar if row.zagerij_klaar is not None else bz
    ki = row.ketel_in if row.ketel_in is not None else zk
    ku = row.ketel_uit if row.ketel_uit is not None else ki
    mk = row.meetbank_klaar if row.meetbank_klaar is not None else ku
    gel = row.geleverd if row.geleverd is not None else 0
    bel = row.beloofd if row.beloofd is not None else max(0, v - (5 if row.spoed else 10))
    return d2.OrderRecord(
        order_id=row.order_id,
        klant=row.klant,
        artikel=row.artikel,
        kleur=row.kleur,
        aantal=row.aantal,
        spoed=row.spoed,
        afgekeurd=row.afgekeurd,
        uit_voorraad=row.uit_voorraad,
        waarde=row.waarde,
        beloofd=bel,
        vrijgave=v,
        bij_orderbureau=ob,
        naar_planning=pl,
        bij_zagerij=bz,
        zagerij_klaar=zk,
        ketel_in=ki,
        ketel_uit=ku,
        meetbank_klaar=mk,
        geleverd=gel,
        herstel_opmerking=row.opmerking,
    )


def validate_eventlog(order_rows: List[RoundOrderRow], eventlog: List[EventLogRow]) -> None:
    """Controleer consistentie: geldige tijden, duur = begin - eind, max 1 actieve stap per klokstand."""
    by_order: Dict[str, List[EventLogRow]] = {}
    for ev in eventlog:
        assert ev.Begin_klok >= ev.Eind_klok, f"{ev.Order} stap {ev.Stap}: Begin_klok {ev.Begin_klok} < Eind_klok {ev.Eind_klok}"
        assert ev.Duur == ev.Begin_klok - ev.Eind_klok, f"{ev.Order} stap {ev.Stap}: Duur klopt niet"
        assert ev.Soort in ("bezig", "wachten"), f"Ongeldige soort {ev.Soort}"
        assert ev.Stap in BOARD_STEPS, f"Onbekende stap {ev.Stap}"
        by_order.setdefault(ev.Order, []).append(ev)

    for order_id, evs in by_order.items():
        for k in range(25, -1, -1):
            active = [ev.Stap for ev in evs if ev.Begin_klok >= k > ev.Eind_klok]
            assert len(active) <= 1, f"Order {order_id} zit bij klok {k} in meerdere stappen: {active}"


def board_at_clock(eventlog: List[EventLogRow], k: int) -> List[Dict[str, object]]:
    """Geef per stap (BOARD_STEPS) het aantal bezige en wachtende orders bij klokstand k."""
    rows: List[Dict[str, object]] = []
    for stap in BOARD_STEPS:
        bezig_orders = [ev.Order for ev in eventlog if ev.Stap == stap and ev.Soort == "bezig" and ev.Begin_klok >= k > ev.Eind_klok]
        wacht_orders = [ev.Order for ev in eventlog if ev.Stap == stap and ev.Soort == "wachten" and ev.Begin_klok >= k > ev.Eind_klok]
        rows.append(
            {
                "Stap": stap,
                "bezig": len(bezig_orders),
                "wachten": len(wacht_orders),
                "totaal": len(bezig_orders) + len(wacht_orders),
                "orders_bezig": bezig_orders,
                "orders_wachten": wacht_orders,
            }
        )
    return rows


def order_status_at_clock(row: RoundOrderRow, eventlog: List[EventLogRow], k: int) -> Dict[str, str]:
    """Bepaal de exacte status van een gekozen order bij klokstand k."""
    if not row.heeft_papiertje:
        return {"status": "Geen orderpapiertje", "detail": "Deze order kreeg nooit een orderpapiertje (bleef bij verkoop / geweigerd)."}
    if row.vrijgave is not None and k > row.vrijgave:
        return {"status": "Nog niet binnengekomen", "detail": f"Komt pas binnen bij klokstand {row.vrijgave}."}

    evs = [ev for ev in eventlog if ev.Order == row.order_id]
    for ev in evs:
        if ev.Begin_klok >= k > ev.Eind_klok:
            return {
                "status": f"{ev.Stap} ({ev.Soort})",
                "detail": f"Stap {ev.Stap_nr} · {ev.Rol} · klok {ev.Begin_klok} -> {ev.Eind_klok} (duur {ev.Duur} min).",
            }

    if row.geleverd is not None and k <= row.geleverd:
        if row.beloofd is not None and row.geleverd >= row.beloofd:
            return {"status": "Geleverd (op tijd)", "detail": f"Geleverd bij klokstand {row.geleverd} (beloofd {row.beloofd})."}
        return {"status": "Geleverd (te laat)", "detail": f"Geleverd bij klokstand {row.geleverd} (beloofd {row.beloofd})."}

    return {"status": "Niet geleverd bij klok 0", "detail": "Order is voor einde ronde (klok 0) niet afgerond (25% boete volgens R9)."}


def wait_time_by_step(eventlog: List[EventLogRow]) -> List[Dict[str, object]]:
    """Totale wachttijd per stap over alle orders samen, grootste wachtplek bovenaan (opdracht 2D)."""
    totals: Dict[str, Dict[str, object]] = {}
    for ev in eventlog:
        if ev.Soort != "wachten":
            continue
        entry = totals.setdefault(ev.Stap, {"Stap": ev.Stap, "Rol": ev.Rol, "Wachttijd_min": 0, "Aantal_orders": 0})
        entry["Wachttijd_min"] = int(entry["Wachttijd_min"]) + ev.Duur
        if ev.Duur > 0:
            entry["Aantal_orders"] = int(entry["Aantal_orders"]) + 1

    total_wait = max(1, sum(int(v["Wachttijd_min"]) for v in totals.values()))
    ranked = sorted(totals.values(), key=lambda r: int(r["Wachttijd_min"]), reverse=True)
    for r in ranked:
        r["Aandeel_pct"] = round(100.0 * int(r["Wachttijd_min"]) / total_wait, 1)
    return ranked


def cumulative_flow(order_rows: List[RoundOrderRow]) -> List[Dict[str, int]]:
    """Cumulatieve stroom (orders binnen vs. geleverd) voor klok 25 naar 0."""
    klant_orders = [r for r in order_rows if not r.is_herstel]
    out: List[Dict[str, int]] = []
    for k in range(25, -1, -1):
        binnen = sum(1 for r in klant_orders if r.vrijgave is not None and r.vrijgave >= k and r.heeft_papiertje)
        geleverd = sum(1 for r in klant_orders if r.geleverd is not None and r.geleverd >= k)
        out.append({"klok": k, "binnen": binnen, "geleverd": geleverd, "wip": max(0, binnen - geleverd)})
    return out


def delivery_performance(order_rows: List[RoundOrderRow]) -> Dict[str, object]:
    """Bereken per klantorder (excl. herstel-dubbeltelling) status en omzet/boete (R9)."""
    items: List[Dict[str, object]] = []
    counts = {"Op tijd": 0, "Te laat": 0, "Niet geleverd (boete 25%)": 0, "Geen papiertje": 0}
    total_omzet = 0.0
    total_boete = 0.0

    for r in order_rows:
        if r.is_herstel:
            continue
        if not r.heeft_papiertje:
            status = "Geen papiertje"
            bedrag = 0.0
        elif r.geleverd is not None and (r.vrijgave is None or r.geleverd <= r.vrijgave):
            if r.beloofd is not None and r.geleverd >= r.beloofd:
                status = "Op tijd"
                bedrag = float(r.waarde)
            else:
                status = "Te laat"
                bedrag = 0.5 * float(r.waarde)
            total_omzet += bedrag
        else:
            status = "Niet geleverd (boete 25%)"
            bedrag = -0.25 * float(r.waarde)
            total_boete += abs(bedrag)

        counts[status] += 1
        items.append(
            {
                "Order": r.order_id,
                "Klant": r.klant,
                "Tafel": f"{r.aantal}x {r.artikel} {r.kleur}",
                "Spoed": "Ja" if r.spoed else "Nee",
                "Beloofd": str(r.beloofd) if r.beloofd is not None else "-",
                "Geleverd": str(r.geleverd) if r.geleverd is not None else "-",
                "Status": status,
                "Waarde (€)": r.waarde,
                "Resultaat (€)": bedrag,
            }
        )

    return {
        "items": items,
        "counts": counts,
        "omzet": total_omzet,
        "boetes": total_boete,
        "netto": total_omzet - total_boete,
    }


def scenario_breakdown(order_rows: List[RoundOrderRow], eventlog: List[EventLogRow]) -> List[Dict[str, object]]:
    """Vergelijk Spoed vs. Gewoon (zonder afkeur) vs. Met afkeur/herstel."""
    ev_by_order: Dict[str, List[EventLogRow]] = {}
    for ev in eventlog:
        ev_by_order.setdefault(ev.Order, []).append(ev)

    groups: Dict[str, List[RoundOrderRow]] = {
        "Spoedorder": [],
        "Gewoon (zonder afkeur)": [],
        "Met afkeur & herstel": [],
    }
    for r in order_rows:
        if r.is_herstel or not r.heeft_papiertje:
            continue
        if r.afgekeurd > 0:
            groups["Met afkeur & herstel"].append(r)
        elif r.spoed:
            groups["Spoedorder"].append(r)
        else:
            groups["Gewoon (zonder afkeur)"].append(r)

    out: List[Dict[str, object]] = []
    for name, grp in groups.items():
        if not grp:
            out.append({"Categorie": name, "Aantal": 0, "Gem_doorlooptijd": 0.0, "Gem_wachttijd": 0.0, "Op_tijd_pct": 0.0})
            continue
        dlt_list = []
        wait_list = []
        on_time = 0
        for r in grp:
            if r.vrijgave is not None and r.geleverd is not None:
                dlt_list.append(r.vrijgave - r.geleverd)
            if r.geleverd is not None and r.beloofd is not None and r.geleverd >= r.beloofd:
                on_time += 1
            wait_list.append(sum(ev.Duur for ev in ev_by_order.get(r.order_id, []) if ev.Soort == "wachten"))
        out.append(
            {
                "Categorie": name,
                "Aantal": len(grp),
                "Gem_doorlooptijd": round(sum(dlt_list) / max(1, len(dlt_list)), 1) if dlt_list else 0.0,
                "Gem_wachttijd": round(sum(wait_list) / max(1, len(wait_list)), 1),
                "Op_tijd_pct": round(100.0 * on_time / len(grp), 1),
            }
        )
    return out


def station_utilization(eventlog: List[EventLogRow]) -> List[Dict[str, object]]:
    """Bezetting per station uit de momentopnames (klok 25 t/m 1 = 25 minuten)."""
    out: List[Dict[str, object]] = []
    total_mins = 25.0
    for stap in BOARD_STEPS:
        busy_mins = 0
        wait_mins = 0
        for k in range(25, 0, -1):
            has_busy = any(ev.Stap == stap and ev.Soort == "bezig" and ev.Begin_klok >= k > ev.Eind_klok for ev in eventlog)
            has_wait = any(ev.Stap == stap and ev.Soort == "wachten" and ev.Begin_klok >= k > ev.Eind_klok for ev in eventlog)
            if has_busy:
                busy_mins += 1
            elif has_wait:
                wait_mins += 1
        idle_mins = int(total_mins) - busy_mins - wait_mins
        out.append(
            {
                "Station": stap,
                "Bezig_pct": round(100.0 * busy_mins / total_mins, 1),
                "Wachten_pct": round(100.0 * wait_mins / total_mins, 1),
                "Leeg_pct": round(100.0 * idle_mins / total_mins, 1),
            }
        )
    return out


def generate_conclusion_title(order_rows: List[RoundOrderRow], eventlog: List[EventLogRow]) -> str:
    """Genereer een korte, krachtige conclusietitel (niet het onderwerp), zoals vereist in opdracht 3."""
    total_bezig = sum(ev.Duur for ev in eventlog if ev.Soort == "bezig")
    total_wacht = sum(ev.Duur for ev in eventlog if ev.Soort == "wachten")
    denom = max(1, total_bezig + total_wacht)
    wacht_pct = round(100.0 * total_wacht / denom)

    ranked = wait_time_by_step(eventlog)
    top_wait = ranked[0] if ranked else {"Stap": "onbekend", "Wachttijd_min": 0}
    return f"{wacht_pct}% van alle tijd was wachten — vooral '{top_wait['Stap']}' ({top_wait['Wachttijd_min']} min)"


def eventlog_to_csv_bytes(eventlog: List[EventLogRow]) -> bytes:
    """Exporteer eventlog als UTF-8 CSV (klaar voor Excel & Power BI in week 5)."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Order", "Stap_nr", "Stap", "Rol", "Begin_klok", "Eind_klok", "Duur", "Soort", "Opmerking"])
    for ev in eventlog:
        writer.writerow([ev.Order, ev.Stap_nr, ev.Stap, ev.Rol, ev.Begin_klok, ev.Eind_klok, ev.Duur, ev.Soort, ev.Opmerking])
    return buf.getvalue().encode("utf-8")
