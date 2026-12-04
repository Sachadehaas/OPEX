"""Procesmodel, Swimlane (2A), Rollentabel (2A), Tijdlijn-analyse (2B) en Scenario's (2C) voor Opdracht 2."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Tuple

from opdracht1.data import FlowType, ShapeType

SWIM_W = 2480
SWIM_H = 1750
LANE_LABEL_W = 166
LANE_X = 24
LANE_W = 2432
LANE_Y0 = 116
LANE_H = 158

HandoffType = Literal["product", "orderpapiertje", "bon", "vraag"]

HANDOFF_COLORS: Dict[str, str] = {
    "product": "#1B4965",
    "orderpapiertje": "#6D28D9",
    "bon": "#DC2626",
    "vraag": "#0369A1",
}

LANES: List[Dict[str, object]] = [
    {"role": "Klant", "group": "Klant & Kantoor", "fill": "#F5F3FF", "label_bg": "#DDD6FE", "stroke": "#6B21A8"},
    {"role": "Verkoop", "group": "Klant & Kantoor", "fill": "#EDE9FE", "label_bg": "#C4B5FD", "stroke": "#9D174D"},
    {"role": "Orderbureau", "group": "Klant & Kantoor", "fill": "#F5F3FF", "label_bg": "#DDD6FE", "stroke": "#3730A3"},
    {"role": "Planning", "group": "Klant & Kantoor", "fill": "#EDE9FE", "label_bg": "#C4B5FD", "stroke": "#86198F"},
    {"role": "Inkoop", "group": "Klant & Kantoor", "fill": "#F5F3FF", "label_bg": "#DDD6FE", "stroke": "#334155"},
    {"role": "Zagerij", "group": "Fabriek", "fill": "#EFF6FF", "label_bg": "#DBEAFE", "stroke": "#1D4ED8"},
    {"role": "Ketel", "group": "Fabriek", "fill": "#E0F2FE", "label_bg": "#BFDBFE", "stroke": "#312E81"},
    {"role": "Afwerking", "group": "Fabriek", "fill": "#EFF6FF", "label_bg": "#DBEAFE", "stroke": "#0369A1"},
    {"role": "Meetbank", "group": "Fabriek", "fill": "#E0F2FE", "label_bg": "#BFDBFE", "stroke": "#9F1239"},
    {"role": "Verzending", "group": "Fabriek", "fill": "#EFF6FF", "label_bg": "#DBEAFE", "stroke": "#1E3A8A"},
]

LANE_INDEX: Dict[str, int] = {str(l["role"]): idx for idx, l in enumerate(LANES)}


def lane_bounds(role: str) -> Tuple[float, float]:
    idx = LANE_INDEX[role]
    y0 = LANE_Y0 + idx * LANE_H
    return y0, y0 + LANE_H


@dataclass
class SwimNode:
    id: str
    label: str
    shape: ShapeType
    role: str
    x: float
    y: float
    w: float
    h: float
    decider: str = ""
    huisregels: List[str] = field(default_factory=list)
    detail: str = ""


@dataclass
class SwimEdge:
    id: str
    src: str
    dst: str
    flow_type: FlowType
    label: str
    points: List[Tuple[float, float]]
    label_pos: Tuple[float, float]
    handoff_id: str = ""
    handoff_type: Optional[HandoffType] = None
    huisregels: List[str] = field(default_factory=list)


SWIM_NODES: List[SwimNode] = [
    # 0. Klant (y: 116 .. 274)
    SwimNode("s_klant_start", "START: Order afgeven\n(tijdstip Afgeven)", "start_end", "Klant", 206, 152, 168, 76, detail="Klant levert klantorderkaart in bij verkoopbalie op de exacte klokstand (R9)."),
    SwimNode("s_klant_accept", "Accepteert klant\nbelofte? (of weigert)", "decision", "Klant", 626, 140, 184, 100, decider="Klant (R9) / Verkoop (H1)", huisregels=["H1"], detail="Klant accepteert als beloofd hoogstens 2 lager ligt dan uiterlijk (R9). Verkoop mag weigeren in ronde 3."),
    SwimNode("s_klant_weiger", "Geweigerd ('W'):\nkaart terug (€ 0)", "start_end", "Klant", 854, 154, 156, 70, detail="Geweigerde order levert niets op en kost niets (R9, Wat-als A)."),
    SwimNode("s_klant_vraag", "Statusvraag: 'Waar\nblijft order?' (1x)", "activity", "Klant", 1360, 152, 184, 76, huisregels=["H9"], detail="Als klok < Beloofd en order er nog niet is, vraagt klant 1x na (R9, Wat-als H)."),
    SwimNode("s_klant_klopt", "Klopt artikel, kleur\nen aantal?", "decision", "Klant", 1840, 140, 186, 100, decider="Klant (R9)", detail="Klant controleert de levering tegen de klantlijst (R9)."),
    SwimNode("s_klant_akkoord", "Noteer Geleverd &\nbedrag; teken &\ndemonteer [R11]", "activity", "Klant", 2070, 146, 206, 88, detail="Op tijd = 100%, te laat = 50% (R9). Tafels uit elkaar en stenen retour (R11)."),

    # 1. Verkoop (y: 274 .. 432)
    SwimNode("s_verkoop_beloof", "Noem belofte:\nklok - 10 (spoed - 5,\nnooit < 0)", "activity", "Verkoop", 404, 308, 190, 86, huisregels=["H1"], detail="Verkoop schrijft belofte op de klantorderkaart (H1)."),
    SwimNode("s_verkoop_status", "Geen overzicht [H9]:\nloop naar Planning &\nmeld terug", "activity", "Verkoop", 1360, 308, 186, 86, huisregels=["H9"], detail="Verkoop weet het niet en loopt naar Planning om het te vragen (H9)."),
    SwimNode("s_verkoop_fact", "EIND: Getekend\npapier in vak Geleverd", "start_end", "Verkoop", 2076, 312, 196, 78, detail="Eindpunt voor facturatie (Terugweg 2)."),

    # 2. Orderbureau (y: 432 .. 590)
    SwimNode("s_ob_vakin", "Vak In\n(kantoormat)", "queue", "Orderbureau", 652, 470, 132, 76, huisregels=["H3"], detail="Hier komen geaccepteerde klantorders en herstelbonnen van de meetbank binnen."),
    SwimNode("s_ob_schrijf", "Schrijf orderpapiertje;\nkaart -> Open orders\n(of HERSTEL [H3])", "activity", "Orderbureau", 818, 466, 190, 86, huisregels=["H3"], detail="Zet ordergegevens op orderpapiertje en archiveer klantorderkaart."),
    SwimNode("s_ob_spoed", "Spoedorder?", "decision", "Orderbureau", 1042, 458, 158, 100, decider="Orderbureau (H2)", huisregels=["H2"], detail="Spoed gaat meteen naar Planning; gewone orders gaan op Vak Stapel (H2)."),
    SwimNode("s_ob_stapel", "Vak Stapel\n(verzamel 3)", "queue", "Orderbureau", 1236, 470, 138, 76, huisregels=["H2", "H3"], detail="Orders wachten hier tot er drie op de stapel liggen (H2)."),
    SwimNode("s_ob_drie", "3 orders op\nde stapel?", "decision", "Orderbureau", 1408, 458, 168, 100, decider="Orderbureau (H2)", huisregels=["H2"], detail="Pas bij 3 orders loopt het orderbureau naar Planning (H2)."),
    SwimNode("s_ob_einde", "Klok = 0? Blijven\nliggen (25% boete)", "activity", "Orderbureau", 1612, 470, 174, 76, huisregels=["H2"], detail="Wat-als F: onverwerkte orders bij klok 0 kosten 25% boete (R9)."),

    # 3. Planning (y: 590 .. 748)
    SwimNode("s_plan_sort", "Sorteer op kleur\n(W-B-G), spoed\nvooraan", "activity", "Planning", 1030, 624, 182, 86, huisregels=["H4"], detail="Planning sorteert elke stapel op kleur om omstellen te beperken (H4)."),
    SwimNode("s_plan_witte", "Witte BT &\ngenoeg voorraad?", "decision", "Planning", 1246, 616, 188, 100, decider="Planning (H5)", huisregels=["H5"], detail="Check voorraadvak bij Verzending voor witte bijzettafels (H5)."),
    SwimNode("s_plan_uit_voorraad", "Pak voorraad; 'V'+klok\n-> Verzendvak [G]", "activity", "Planning", 1468, 624, 188, 86, huisregels=["H5"], detail="Wat-als G: levert uit voorraadvak en slaat de fabrieksvloer over (H5)."),
    SwimNode("s_plan_vloer", "Zaagwachtrij leeg?\n(<3 ketel, <10 voorr.)", "decision", "Planning", 1690, 616, 192, 100, decider="Planning (H5)", huisregels=["H5"], detail="Elke minuut vloerronde: vul lege zaagwachtrij met voorraadkaarten (H5)."),
    SwimNode("s_plan_kaart", "Voorraadkaart:\n2 witte BT plek 1", "document", "Planning", 1916, 630, 166, 74, huisregels=["H5"], detail="Geen product zonder papier (R7); max 3 voorraadkaarten in ketelwachtrij (H5)."),
    SwimNode("s_plan_zoek", "Zoek order op\nfabrieksvloer [H9]", "activity", "Planning", 2120, 626, 176, 82, huisregels=["H9"], detail="Omdat er geen orderoverzicht is, loopt Planning de vloer af (H9)."),

    # 4. Inkoop (y: 748 .. 906)
    SwimNode("s_ink_check", "Kleurvak W/B/G\n<= 4 stenen?", "decision", "Inkoop", 406, 774, 180, 100, decider="Inkoop (H8)", huisregels=["H8"], detail="Inkoop bestelt per kleur (Wit, Blauw, Groen) bij <= 4 stenen (H8)."),
    SwimNode("s_ink_mon", "Blijf zaagmat\nmonitoren", "activity", "Inkoop", 208, 790, 160, 70, huisregels=["H8"], detail="Boven 4 stenen wordt niet besteld (H8)."),
    SwimNode("s_ink_bon", "Bestelbon:\n20 stenen, klok", "document", "Inkoop", 622, 788, 166, 74, huisregels=["H8"], detail="Bestelbon van 20 stenen van 1 kleur en maat (R6)."),
    SwimNode("s_ink_mat", "Leveranciersmat\n(Bonnen & retour)", "queue", "Inkoop", 826, 786, 174, 78, detail="Alleen Inkoop komt aan de leveranciersmat; klant legt stenen hier terug (R11)."),
    SwimNode("s_ink_klok", "Klok 2 lager dan\nop bon?", "decision", "Inkoop", 1036, 774, 178, 100, decider="Inkoop (R6)", detail="Ophalen mag pas als de klok 2 lager staat dan bij bestellen (R6)."),
    SwimNode("s_ink_vul", "Haal 20 stenen &\nvul zaagmat bij", "activity", "Inkoop", 1252, 784, 178, 80, detail="Breng 20 stenen naar het juiste grondstofvak op de zaagmat (R6)."),

    # 5. Zagerij (y: 906 .. 1064)
    SwimNode("s_zaag_rij", "Zaagwachtrij\n(plek 1 eerst)", "queue", "Zagerij", 210, 944, 152, 78, huisregels=["H4", "H5"], detail="Zagerij pakt uitsluitend plek 1; Planning bepaalt de volgorde."),
    SwimNode("s_zaag_stock", "Grondstofvakken\nper kleur:\nW · B · G", "stock", "Zagerij", 400, 942, 162, 82, huisregels=["H8"], detail="Drie aparte kleurvakken op de zaagmat: Wit (2x4/2x3), Blauw (2x6) en Groen (2x3)."),
    SwimNode("s_zaag_hout", "Genoeg hout van\ndeze kleur? (W/B/G)", "decision", "Zagerij", 602, 932, 178, 100, decider="Zagerij (R2, H8)", huisregels=["H8"], detail="Is een kleurvak leeg, dan wacht Zagerij geblokkeerd op Inkoop (Wat-als C)."),
    SwimNode("s_zaag_wacht", "Wacht geblokkeerd\nop hout [C]", "activity", "Zagerij", 818, 948, 164, 70, detail="Zagerij mag zelf geen stenen halen (R8)."),
    SwimNode("s_zaag_kleur", "Andere kleur?\n(W / B / G)", "decision", "Zagerij", 1018, 932, 182, 100, decider="Zagerij (R2)", detail="Kleurwissel tussen Wit, Blauw en Groen kost 30 seconden omsteltijd (R2)."),
    SwimNode("s_zaag_omstel", "30 sec omstellen;\nhanden plat [R2]", "activity", "Zagerij", 1236, 948, 164, 70, detail="Timer van 30 seconden op telefoon (R2)."),
    SwimNode("s_zaag_bouw", "Bouw per kleur (W/B/G);\nnoteer 'Zagerij klaar'", "activity", "Zagerij", 1436, 940, 188, 86, detail="Bouw volgens kleur-bouwkaart; schrijf klokstand op orderpapiertje."),

    # 6. Ketel (y: 1064 .. 1222)
    SwimNode("s_ketel_rij", "Ketelwachtrij\n(op volgorde)", "queue", "Ketel", 1452, 1102, 156, 78, huisregels=["H6"], detail="Tafels met orderpapiertje wachten achteraan in de rij."),
    SwimNode("s_ketel_vol", "Ketel vol genoeg?\n(>=3 / spoed / >=3m)", "decision", "Ketel", 1644, 1090, 196, 100, decider="Ketel (H6, R3)", huisregels=["H6"], detail="Start bij >=3 vakken van 1 kleur, spoedorder, of oudste >=3 min in rij (H6)."),
    SwimNode("s_ketel_wacht", "Andere kleur of\nwacht 3 min [E]", "activity", "Ketel", 1878, 1106, 168, 70, huisregels=["H6"], detail="Wat-als E: met 2 vakken wacht de ketel of kiest andere kleur."),
    SwimNode("s_ketel_impreg", "Ketel impregneert\n(1 kleur, 1 min, €50)", "activity", "Ketel", 2084, 1098, 198, 86, huisregels=["H6"], detail="Maximaal 8 vakken; 1 minuut zandloper; €50 energiekosten (R3, R10)."),

    # 7. Afwerking (y: 1222 .. 1380)
    SwimNode("s_afw_lak", "Klik afwerkingssteen\nlinks op blad [R4]", "activity", "Afwerking", 2084, 1256, 198, 86, detail="Rode of bruine 2x4 afwerkingssteen op 2 noppen links op blad (R4)."),

    # 8. Meetbank (y: 1380 .. 1538)
    SwimNode("s_meet_d20", "Stuk afgekeurd?\n(d20: W1, B1-2, G1-3)", "decision", "Meetbank", 1814, 1406, 196, 100, decider="Meetbank (d20, R5)", huisregels=["H3"], detail="Gooi 20-zijdige dobbelsteen per stuk (R5)."),
    SwimNode("s_meet_afval", "Afvalvak\n[R5, R10]", "queue", "Meetbank", 1618, 1420, 142, 74, detail="Afgekeurde stuks blijven hier tot het einde van de ronde (R5)."),
    SwimNode("s_meet_herstel", "Herstelbon -> Vak In\n[H3, B]", "document", "Meetbank", 1392, 1420, 180, 74, huisregels=["H3"], detail="Terugweg 4: herstelbon gaat naar Vak In op het Orderbureau (H3)."),
    SwimNode("s_meet_goed", "Noteer afkeur; goede\nstuks -> Verzending", "activity", "Meetbank", 2084, 1414, 198, 86, huisregels=["H7"], detail="Goede stuks gaan vast door naar het verzendvak (H7)."),

    # 9. Verzending (y: 1538 .. 1696)
    SwimNode("s_verz_kaart", "Voorraadkaart?\n[H5]", "decision", "Verzending", 2092, 1564, 182, 100, decider="Verzending (H5)", huisregels=["H5"], detail="Voorraadkaarten vullen het voorraadvak aan (H5)."),
    SwimNode("s_verz_stock", "Voorraadvak\nwitte BT (max 10)", "stock", "Verzending", 1874, 1574, 162, 82, huisregels=["H5"], detail="Max 10 afgewerkte witte bijzettafels op voorraad (H5)."),
    SwimNode("s_verz_vak", "Verzendvak\n(wacht compleet)", "queue", "Verzending", 1656, 1576, 154, 78, huisregels=["H7"], detail="Hier wachten incomplete orders op het HERSTEL-orderpapiertje (H7)."),
    SwimNode("s_verz_comp", "Order compleet?\n[H7]", "decision", "Verzending", 1428, 1564, 182, 100, decider="Verzending (H7)", huisregels=["H7"], detail="Alleen complete orders gaan naar de klant (H7)."),
    SwimNode("s_verz_wacht", "Wacht op HERSTEL\n(of vul witte BT)", "activity", "Verzending", 1196, 1580, 180, 70, huisregels=["H3", "H7"], detail="Wat-als B: wacht tot herstelorder arriveert (of vul witte BT uit voorraad)."),
    SwimNode("s_verz_levert", "Noteer verzendlijst;\nlever aan klant &\npapier terug [T1, T2]", "activity", "Verzending", 956, 1572, 196, 86, huisregels=["H7"], detail="Terugweg 1 & 2: levert tafels aan klant en brengt getekend papier naar Verkoop."),
]


SWIM_EDGES: List[SwimEdge] = [
    # Klant <-> Verkoop (O1, O2)
    SwimEdge(
        id="se_start_verkoop",
        src="s_klant_start",
        dst="s_verkoop_beloof",
        flow_type="informatie",
        label="O1: klantorderkaart",
        points=[(290, 228), (290, 351), (404, 351)],
        label_pos=(330, 290),
        handoff_id="O1",
        handoff_type="orderpapiertje",
    ),
    SwimEdge(
        id="se_verkoop_accept",
        src="s_verkoop_beloof",
        dst="s_klant_accept",
        flow_type="informatie",
        label="O2: belofte (klok)",
        points=[(594, 351), (610, 351), (610, 190), (626, 190)],
        label_pos=(598, 260),
        handoff_id="O2",
        handoff_type="vraag",
        huisregels=["H1"],
    ),
    SwimEdge(
        id="se_accept_nee",
        src="s_klant_accept",
        dst="s_klant_weiger",
        flow_type="informatie",
        label="Nee [A]: weigert",
        points=[(810, 190), (854, 190)],
        label_pos=(832, 174),
    ),
    # Klant -> Orderbureau (O3)
    SwimEdge(
        id="se_accept_ja",
        src="s_klant_accept",
        dst="s_ob_vakin",
        flow_type="informatie",
        label="O3: Ja -> orderkaart",
        points=[(718, 240), (718, 470)],
        label_pos=(718, 396),
        handoff_id="O3",
        handoff_type="orderpapiertje",
    ),
    # Binnen Orderbureau
    SwimEdge(
        id="se_ob_vakin_schrijf",
        src="s_ob_vakin",
        dst="s_ob_schrijf",
        flow_type="informatie",
        label="order / bon",
        points=[(784, 508), (818, 508)],
        label_pos=(801, 492),
    ),
    SwimEdge(
        id="se_ob_schrijf_spoed",
        src="s_ob_schrijf",
        dst="s_ob_spoed",
        flow_type="informatie",
        label="orderpapiertje",
        points=[(1008, 508), (1042, 508)],
        label_pos=(1025, 492),
    ),
    SwimEdge(
        id="se_ob_spoed_nee",
        src="s_ob_spoed",
        dst="s_ob_stapel",
        flow_type="informatie",
        label="Nee: stapel",
        points=[(1200, 508), (1236, 508)],
        label_pos=(1218, 492),
        huisregels=["H2"],
    ),
    SwimEdge(
        id="se_ob_stapel_drie",
        src="s_ob_stapel",
        dst="s_ob_drie",
        flow_type="informatie",
        label="check 3",
        points=[(1374, 508), (1408, 508)],
        label_pos=(1391, 492),
        huisregels=["H2"],
    ),
    SwimEdge(
        id="se_ob_drie_nee",
        src="s_ob_drie",
        dst="s_ob_einde",
        flow_type="informatie",
        label="Nee (<3)",
        points=[(1576, 508), (1612, 508)],
        label_pos=(1594, 492),
    ),
    # Orderbureau -> Planning (O4, O5)
    SwimEdge(
        id="se_ob_spoed_ja",
        src="s_ob_spoed",
        dst="s_plan_sort",
        flow_type="informatie",
        label="O4: Ja -> spoedorder",
        points=[(1121, 558), (1121, 624)],
        label_pos=(1121, 588),
        handoff_id="O4",
        handoff_type="orderpapiertje",
        huisregels=["H2"],
    ),
    SwimEdge(
        id="se_ob_drie_ja",
        src="s_ob_drie",
        dst="s_plan_sort",
        flow_type="informatie",
        label="O5: Ja -> stapel van 3 [H2]",
        points=[(1492, 558), (1492, 598), (1186, 598), (1186, 624)],
        label_pos=(1340, 598),
        handoff_id="O5",
        handoff_type="orderpapiertje",
        huisregels=["H2"],
    ),
    # Binnen Planning
    SwimEdge(
        id="se_plan_sort_witte",
        src="s_plan_sort",
        dst="s_plan_witte",
        flow_type="informatie",
        label="gesorteerd [H4]",
        points=[(1212, 667), (1246, 667)],
        label_pos=(1229, 648),
        huisregels=["H4"],
    ),
    SwimEdge(
        id="se_plan_witte_ja",
        src="s_plan_witte",
        dst="s_plan_uit_voorraad",
        flow_type="informatie",
        label="Ja [G]",
        points=[(1434, 667), (1468, 667)],
        label_pos=(1451, 648),
        huisregels=["H5"],
    ),
    SwimEdge(
        id="se_plan_vloer_ja",
        src="s_plan_vloer",
        dst="s_plan_kaart",
        flow_type="informatie",
        label="Ja [H5]",
        points=[(1882, 667), (1916, 667)],
        label_pos=(1899, 648),
        huisregels=["H5"],
    ),
    SwimEdge(
        id="se_plan_vloer_nee",
        src="s_plan_vloer",
        dst="s_plan_sort",
        flow_type="informatie",
        label="Nee: wacht",
        points=[(1786, 616), (1786, 604), (1154, 604), (1154, 624)],
        label_pos=(1620, 604),
    ),
    # Planning -> Verzending express (O6)
    SwimEdge(
        id="se_plan_express",
        src="s_plan_uit_voorraad",
        dst="s_verz_vak",
        flow_type="product",
        label="O6: witte BT uit voorraad [G]",
        points=[(1562, 710), (1562, 734), (2392, 734), (2392, 1678), (1733, 1678), (1733, 1654)],
        label_pos=(2392, 1180),
        handoff_id="O6",
        handoff_type="product",
        huisregels=["H5"],
    ),
    # Planning -> Zagerij (O7, O8, O24 spoed)
    SwimEdge(
        id="se_plan_zaag",
        src="s_plan_witte",
        dst="s_zaag_rij",
        flow_type="informatie",
        label="O7: Nee -> orderpapiertje",
        points=[(1340, 716), (1340, 734), (384, 734), (384, 924), (286, 924), (286, 944)],
        label_pos=(820, 734),
        handoff_id="O7",
        handoff_type="orderpapiertje",
    ),
    SwimEdge(
        id="se_spoed_zaag",
        src="s_plan_sort",
        dst="s_zaag_rij",
        flow_type="informatie",
        label="O24: SPOED -> plek 1 Zaagrij [H4]",
        points=[(1090, 710), (1090, 742), (376, 742), (376, 932), (318, 932), (318, 944)],
        label_pos=(620, 742),
        handoff_id="O24",
        handoff_type="orderpapiertje",
        huisregels=["H4"],
    ),
    SwimEdge(
        id="se_plan_kaart_zaag",
        src="s_plan_kaart",
        dst="s_zaag_rij",
        flow_type="informatie",
        label="O8: voorraadkaart [H5]",
        points=[(1999, 704), (1999, 724), (392, 724), (392, 916), (254, 916), (254, 944)],
        label_pos=(1820, 724),
        handoff_id="O8",
        handoff_type="orderpapiertje",
        huisregels=["H5"],
    ),
    # Zagerij <-> Inkoop (O9, O10)
    SwimEdge(
        id="se_stock_inkoop",
        src="s_zaag_stock",
        dst="s_ink_check",
        flow_type="informatie",
        label="O9: stenenstand",
        points=[(496, 942), (496, 874)],
        label_pos=(534, 896),
        handoff_id="O9",
        handoff_type="vraag",
        huisregels=["H8"],
    ),
    SwimEdge(
        id="se_ink_nee",
        src="s_ink_check",
        dst="s_ink_mon",
        flow_type="informatie",
        label="Nee (>4)",
        points=[(406, 824), (368, 824)],
        label_pos=(387, 808),
    ),
    SwimEdge(
        id="se_ink_ja",
        src="s_ink_check",
        dst="s_ink_bon",
        flow_type="informatie",
        label="Ja [C] (<=4)",
        points=[(586, 824), (622, 824)],
        label_pos=(604, 806),
        huisregels=["H8"],
    ),
    SwimEdge(
        id="se_ink_bon_mat",
        src="s_ink_bon",
        dst="s_ink_mat",
        flow_type="informatie",
        label="bestelbon",
        points=[(788, 824), (826, 824)],
        label_pos=(807, 806),
    ),
    SwimEdge(
        id="se_ink_mat_klok",
        src="s_ink_mat",
        dst="s_ink_klok",
        flow_type="informatie",
        label="wacht 2 min",
        points=[(1000, 824), (1036, 824)],
        label_pos=(1018, 806),
    ),
    SwimEdge(
        id="se_ink_klok_nee",
        src="s_ink_klok",
        dst="s_ink_mat",
        flow_type="informatie",
        label="Nee",
        points=[(1125, 874), (1125, 892), (913, 892), (913, 864)],
        label_pos=(1020, 892),
    ),
    SwimEdge(
        id="se_ink_klok_ja",
        src="s_ink_klok",
        dst="s_ink_vul",
        flow_type="product",
        label="Ja [C]: 20 stenen",
        points=[(1214, 824), (1252, 824)],
        label_pos=(1233, 806),
    ),
    SwimEdge(
        id="se_ink_vul_stock",
        src="s_ink_vul",
        dst="s_zaag_stock",
        flow_type="product",
        label="O10: 20 nieuwe stenen [R6, C]",
        points=[(1341, 864), (1341, 896), (468, 896), (468, 942)],
        label_pos=(740, 896),
        handoff_id="O10",
        handoff_type="product",
    ),
    # Binnen Zagerij
    SwimEdge(
        id="se_zaag_rij_hout",
        src="s_zaag_rij",
        dst="s_zaag_hout",
        flow_type="informatie",
        label="plek 1 papier",
        points=[(362, 956), (376, 956), (376, 922), (691, 922), (691, 932)],
        label_pos=(500, 922),
    ),
    SwimEdge(
        id="se_zaag_stock_hout",
        src="s_zaag_stock",
        dst="s_zaag_hout",
        flow_type="product",
        label="stenen",
        points=[(562, 982), (602, 982)],
        label_pos=(582, 966),
    ),
    SwimEdge(
        id="se_zaag_hout_nee",
        src="s_zaag_hout",
        dst="s_zaag_wacht",
        flow_type="informatie",
        label="Nee [C]",
        points=[(780, 982), (818, 982)],
        label_pos=(799, 966),
    ),
    SwimEdge(
        id="se_zaag_wacht_terug",
        src="s_zaag_wacht",
        dst="s_zaag_hout",
        flow_type="product",
        label="aangevuld",
        points=[(900, 1018), (900, 1044), (691, 1044), (691, 1032)],
        label_pos=(795, 1044),
    ),
    SwimEdge(
        id="se_zaag_hout_kleur",
        src="s_zaag_hout",
        dst="s_zaag_kleur",
        flow_type="informatie",
        label="Ja: hout ok",
        points=[(691, 932), (691, 916), (1109, 916), (1109, 932)],
        label_pos=(910, 916),
    ),
    SwimEdge(
        id="se_zaag_kleur_ja",
        src="s_zaag_kleur",
        dst="s_zaag_omstel",
        flow_type="informatie",
        label="Ja: kleurwissel",
        points=[(1200, 982), (1236, 982)],
        label_pos=(1218, 966),
    ),
    SwimEdge(
        id="se_zaag_omstel_bouw",
        src="s_zaag_omstel",
        dst="s_zaag_bouw",
        flow_type="informatie",
        label="na 30s",
        points=[(1400, 982), (1436, 982)],
        label_pos=(1418, 966),
    ),
    SwimEdge(
        id="se_zaag_kleur_nee",
        src="s_zaag_kleur",
        dst="s_zaag_bouw",
        flow_type="informatie",
        label="Nee: zelfde kleur",
        points=[(1109, 1032), (1109, 1052), (1530, 1052), (1530, 1026)],
        label_pos=(1320, 1052),
    ),
    # Zagerij -> Ketel (O11)
    SwimEdge(
        id="se_zaag_ketel",
        src="s_zaag_bouw",
        dst="s_ketel_rij",
        flow_type="product",
        label="O11: tafels + papier",
        points=[(1530, 1026), (1530, 1102)],
        label_pos=(1586, 1064),
        handoff_id="O11",
        handoff_type="product",
    ),
    # Binnen Ketel
    SwimEdge(
        id="se_ketel_rij_vol",
        src="s_ketel_rij",
        dst="s_ketel_vol",
        flow_type="product",
        label="check",
        points=[(1608, 1140), (1644, 1140)],
        label_pos=(1626, 1122),
        huisregels=["H6"],
    ),
    SwimEdge(
        id="se_ketel_vol_nee",
        src="s_ketel_vol",
        dst="s_ketel_wacht",
        flow_type="informatie",
        label="Nee [E]",
        points=[(1840, 1140), (1878, 1140)],
        label_pos=(1859, 1122),
        huisregels=["H6"],
    ),
    SwimEdge(
        id="se_ketel_wacht_terug",
        src="s_ketel_wacht",
        dst="s_ketel_rij",
        flow_type="informatie",
        label="na 3 min / andere kleur",
        points=[(1962, 1176), (1962, 1204), (1530, 1204), (1530, 1180)],
        label_pos=(1745, 1204),
    ),
    SwimEdge(
        id="se_ketel_vol_ja",
        src="s_ketel_vol",
        dst="s_ketel_impreg",
        flow_type="product",
        label="Ja [D, E]",
        points=[(1742, 1090), (1742, 1084), (2183, 1084), (2183, 1098)],
        label_pos=(1995, 1084),
        huisregels=["H6"],
    ),
    SwimEdge(
        id="se_spoed_ketel",
        src="s_ketel_rij",
        dst="s_ketel_impreg",
        flow_type="product",
        label="SPOED [D, H6]: direct ketel in",
        points=[(1530, 1102), (1530, 1070), (2135, 1070), (2135, 1098)],
        label_pos=(1710, 1070),
        huisregels=["H6"],
    ),
    # Ketel -> Afwerking (O12)
    SwimEdge(
        id="se_ketel_afw",
        src="s_ketel_impreg",
        dst="s_afw_lak",
        flow_type="product",
        label="O12: geïmpregneerde tafels",
        points=[(2183, 1184), (2183, 1256)],
        label_pos=(2248, 1220),
        handoff_id="O12",
        handoff_type="product",
    ),
    # Afwerking -> Meetbank (O13)
    SwimEdge(
        id="se_afw_meet",
        src="s_afw_lak",
        dst="s_meet_d20",
        flow_type="product",
        label="O13: afgewerkte tafels",
        points=[(2084, 1299), (1912, 1299), (1912, 1406)],
        label_pos=(1990, 1344),
        handoff_id="O13",
        handoff_type="product",
    ),
    # Binnen Meetbank
    SwimEdge(
        id="se_meet_ja",
        src="s_meet_d20",
        dst="s_meet_afval",
        flow_type="product",
        label="Ja [B]: afkeur",
        points=[(1814, 1456), (1760, 1456)],
        label_pos=(1787, 1438),
    ),
    SwimEdge(
        id="se_meet_afval_bon",
        src="s_meet_afval",
        dst="s_meet_herstel",
        flow_type="informatie",
        label="maak bon [B]",
        points=[(1618, 1456), (1572, 1456)],
        label_pos=(1595, 1438),
        huisregels=["H3"],
    ),
    SwimEdge(
        id="se_meet_afval_rest",
        src="s_meet_afval",
        dst="s_meet_goed",
        flow_type="product",
        label="goede stuks [B]",
        points=[(1689, 1494), (1689, 1522), (2183, 1522), (2183, 1500)],
        label_pos=(1940, 1522),
    ),
    SwimEdge(
        id="se_meet_nee",
        src="s_meet_d20",
        dst="s_meet_goed",
        flow_type="product",
        label="Nee: goed",
        points=[(2010, 1456), (2084, 1456)],
        label_pos=(2047, 1438),
    ),
    # Meetbank -> Orderbureau (O14: Terugweg 4 Herstelbon)
    SwimEdge(
        id="se_herstel_terug",
        src="s_meet_herstel",
        dst="s_ob_vakin",
        flow_type="informatie",
        label="O14: Herstelbon -> Vak In [H3, B]",
        points=[(1392, 1457), (196, 1457), (196, 508), (652, 508)],
        label_pos=(420, 508),
        handoff_id="O14",
        handoff_type="bon",
        huisregels=["H3"],
    ),
    # Meetbank -> Verzending (O15)
    SwimEdge(
        id="se_meet_verz",
        src="s_meet_goed",
        dst="s_verz_kaart",
        flow_type="product",
        label="O15: tafels + papier",
        points=[(2183, 1500), (2183, 1564)],
        label_pos=(2244, 1538),
        handoff_id="O15",
        handoff_type="product",
    ),
    # Binnen Verzending
    SwimEdge(
        id="se_verz_kaart_ja",
        src="s_verz_kaart",
        dst="s_verz_stock",
        flow_type="product",
        label="Ja: voorraad",
        points=[(2092, 1614), (2036, 1614)],
        label_pos=(2064, 1596),
        huisregels=["H5"],
    ),
    SwimEdge(
        id="se_verz_kaart_nee",
        src="s_verz_kaart",
        dst="s_verz_vak",
        flow_type="product",
        label="Nee: order",
        points=[(2183, 1664), (2183, 1684), (1712, 1684), (1712, 1654)],
        label_pos=(1945, 1684),
    ),
    SwimEdge(
        id="se_verz_vak_comp",
        src="s_verz_vak",
        dst="s_verz_comp",
        flow_type="product",
        label="compleet?",
        points=[(1656, 1614), (1610, 1614)],
        label_pos=(1633, 1596),
        huisregels=["H7"],
    ),
    SwimEdge(
        id="se_verz_comp_nee",
        src="s_verz_comp",
        dst="s_verz_wacht",
        flow_type="informatie",
        label="Nee [B]",
        points=[(1428, 1614), (1376, 1614)],
        label_pos=(1402, 1596),
        huisregels=["H7"],
    ),
    SwimEdge(
        id="se_verz_wacht_vak",
        src="s_verz_wacht",
        dst="s_verz_vak",
        flow_type="product",
        label="HERSTEL / voorraad erbij",
        points=[(1286, 1580), (1286, 1550), (1733, 1550), (1733, 1576)],
        label_pos=(1510, 1550),
    ),
    SwimEdge(
        id="se_verz_comp_ja",
        src="s_verz_comp",
        dst="s_verz_levert",
        flow_type="product",
        label="Ja [H7]",
        points=[(1519, 1664), (1519, 1682), (1054, 1682), (1054, 1658)],
        label_pos=(1286, 1682),
        huisregels=["H7"],
    ),
    # Verzending -> Klant (O16: Terugweg 1 levering)
    SwimEdge(
        id="se_verz_klant",
        src="s_verz_levert",
        dst="s_klant_klopt",
        flow_type="product",
        label="O16: tafels + papier (T1)",
        points=[(956, 1615), (930, 1615), (930, 1692), (2356, 1692), (2356, 128), (1933, 128), (1933, 140)],
        label_pos=(2180, 128),
        handoff_id="O16",
        handoff_type="product",
    ),
    # Klant levering controle -> geweigerd / akkoord
    SwimEdge(
        id="se_klant_klopt_nee",
        src="s_klant_klopt",
        dst="s_verz_vak",
        flow_type="product",
        label="O17: Nee -> retour Verzending",
        points=[(1933, 240), (1933, 252), (2340, 252), (2340, 1670), (1752, 1670), (1752, 1654)],
        label_pos=(2340, 960),
        handoff_id="O17",
        handoff_type="product",
    ),
    SwimEdge(
        id="se_klant_klopt_ja",
        src="s_klant_klopt",
        dst="s_klant_akkoord",
        flow_type="product",
        label="Ja: ok",
        points=[(2026, 190), (2070, 190)],
        label_pos=(2048, 174),
    ),
    # Klant -> Verkoop (O18: Terugweg 2 getekend papier) & Klant -> Inkoop (O19: R11 stenen retour)
    SwimEdge(
        id="se_klant_fact",
        src="s_klant_akkoord",
        dst="s_verkoop_fact",
        flow_type="informatie",
        label="O18: getekend papier (T2)",
        points=[(2173, 234), (2173, 312)],
        label_pos=(2226, 274),
        handoff_id="O18",
        handoff_type="orderpapiertje",
    ),
    SwimEdge(
        id="se_klant_retour",
        src="s_klant_akkoord",
        dst="s_ink_mat",
        flow_type="product",
        label="O19: stenen retour [R11]",
        points=[(2070, 214), (2048, 214), (2048, 260), (1020, 260), (1020, 764), (913, 764), (913, 786)],
        label_pos=(1135, 260),
        handoff_id="O19",
        handoff_type="product",
    ),
    # Statusvraag terugweg 3 (O20, O21, O22, O23)
    SwimEdge(
        id="se_klant_vraag_verkoop",
        src="s_klant_vraag",
        dst="s_verkoop_status",
        flow_type="informatie",
        label="O20: statusvraag [H]",
        points=[(1452, 228), (1452, 308)],
        label_pos=(1504, 274),
        handoff_id="O20",
        handoff_type="vraag",
        huisregels=["H9"],
    ),
    SwimEdge(
        id="se_verkoop_vraag_plan",
        src="s_verkoop_status",
        dst="s_plan_zoek",
        flow_type="informatie",
        label="O21: navraag vloer [H9]",
        points=[(1546, 351), (1590, 351), (1590, 292), (2298, 292), (2298, 412), (2208, 412), (2208, 626)],
        label_pos=(1820, 292),
        handoff_id="O21",
        handoff_type="vraag",
        huisregels=["H9"],
    ),
    SwimEdge(
        id="se_plan_antw_verkoop",
        src="s_plan_zoek",
        dst="s_verkoop_status",
        flow_type="informatie",
        label="O22: status order [H9]",
        points=[(2296, 667), (2328, 667), (2328, 398), (1492, 398), (1492, 394)],
        label_pos=(1820, 398),
        handoff_id="O22",
        handoff_type="vraag",
        huisregels=["H9"],
    ),
    SwimEdge(
        id="se_verkoop_antw_klant",
        src="s_verkoop_status",
        dst="s_klant_vraag",
        flow_type="informatie",
        label="O23: status terug (T3)",
        points=[(1398, 308), (1398, 228)],
        label_pos=(1344, 274),
        handoff_id="O23",
        handoff_type="vraag",
        huisregels=["H9"],
    ),
]


def get_swim_node_map() -> Dict[str, SwimNode]:
    return {n.id: n for n in SWIM_NODES}


def validate_swimlane(min_margin: float = 10.0) -> None:
    """Valideer dat elke node in zijn eigen baan zit, er geen overlaps zijn en elke baanwissel gemarkeerd is."""
    nmap = get_swim_node_map()
    assert len(nmap) == len(SWIM_NODES), "Dubbele swimnode IDs."
    assert len({e.id for e in SWIM_EDGES}) == len(SWIM_EDGES), "Dubbele swimedge IDs."

    seen_roles = set()
    for i, a in enumerate(SWIM_NODES):
        seen_roles.add(a.role)
        y0, y1 = lane_bounds(a.role)
        assert a.x >= LANE_X + LANE_LABEL_W and a.x + a.w <= LANE_X + LANE_W, (
            f"Node {a.id} buiten horizontaal werkgebied: {a.x}..{a.x+a.w}"
        )
        assert y0 + 6 <= a.y and a.y + a.h <= y1 - 6, (
            f"Node {a.id} buiten eigen baan {a.role} ({y0}..{y1}): {a.y}..{a.y+a.h}"
        )
        for b in SWIM_NODES[i + 1 :]:
            ox = (a.x - min_margin < b.x + b.w) and (a.x + a.w + min_margin > b.x)
            oy = (a.y - min_margin < b.y + b.h) and (a.y + a.h + min_margin > b.y)
            assert not (ox and oy), f"Swimnode overlap tussen {a.id} en {b.id}"

    assert seen_roles == set(LANE_INDEX.keys()), f"Niet alle 10 banen gebruikt: {set(LANE_INDEX) - seen_roles}"

    for e in SWIM_EDGES:
        assert e.src in nmap and e.dst in nmap, f"Ongeldige edge {e.id}"
        s_role = nmap[e.src].role
        d_role = nmap[e.dst].role
        if s_role != d_role:
            assert e.handoff_id, f"Overdracht {e.id} ({s_role}->{d_role}) mist handoff_id"
            assert e.handoff_type in ("product", "orderpapiertje", "bon", "vraag"), (
                f"Overdracht {e.id} heeft ongeldig handoff_type {e.handoff_type}"
            )


# ----------------------------------------------------------------------
# ROLLENTABEL (2A) — exact 6 kolommen per rol
# ----------------------------------------------------------------------
ROLLENTABEL: List[Dict[str, str]] = [
    {
        "Rol": "Klant",
        "Krijgt binnen": "Beloofde levertijd van Verkoop; geleverde tafels + orderpapiertje van Verzending; statusantwoord",
        "Doet": "Geeft klantorderkaarten af op Afgeven; accepteert (>= uiterlijk - 2) of weigert; vraagt max 1x na; controleert levering, tekent & haalt tafels uiteen",
        "Geeft door": "Klantorderkaart aan Verkoop/Vak In; statusvraag aan Verkoop; getekend orderpapiertje aan Verzending; losse stenen terug naar Leveranciersmat",
        "Welke huisregel stuurt het": "H1, H9 (en randvoorwaarde R9, R11)",
        "Wat meet je hier": "Klokstand Afgeven, Beloofd, Geleverd, kruisje Gevraagd, omzet (100% / 50% / 0%) en boetes (25%)",
    },
    {
        "Rol": "Verkoop",
        "Krijgt binnen": "Klantorderkaart of statusvraag van Klant; getekend orderpapiertje van Verzending; statusantwoord van Planning",
        "Doet": "Berekent beloofde klokstand (klok - 10, spoed - 5, min 0); weigert eventueel in ronde 3; loopt bij statusvraag naar Planning",
        "Geeft door": "Belofte en statusantwoord aan Klant; klantorderkaart naar Vak In (Orderbureau); statusvraag aan Planning",
        "Welke huisregel stuurt het": "H1, H9",
        "Wat meet je hier": "Aantal aangenomen vs. geweigerde orders, beloofde klokstand en wachttijd Vrijgave -> Bij orderbureau",
    },
    {
        "Rol": "Orderbureau",
        "Krijgt binnen": "Klantorderkaart uit Vak In; herstelbon van Meetbank",
        "Doet": "Schrijft orderpapiertje (of HERSTEL-papiertje); archiveert klantkaart in Open orders; verzamelt gewone orders per stapel van 3",
        "Geeft door": "Stapel van 3 orderpapiertjes naar Planning; spoedorder meteen apart naar Planning",
        "Welke huisregel stuurt het": "H2, H3",
        "Wat meet je hier": "Tijdstip Bij orderbureau en Naar planning (wachttijd Op de stapel)",
    },
    {
        "Rol": "Planning",
        "Krijgt binnen": "Stapel van 3 of spoedorder van Orderbureau; vloerstatus; statusvraag van Verkoop",
        "Doet": "Sorteert op kleur (W-B-G, spoed vooraan); checkt Voorraadvak voor witte BT; loopt elke minuut vloerronde en vult lege zaagwachtrij met voorraadkaarten; zoekt order op vloer",
        "Geeft door": "Orderpapiertje of voorraadkaart op Zaagwachtrij; witte BT uit voorraad met 'V' naar Verzendvak; bestelsignaal aan Inkoop; locatie aan Verkoop",
        "Welke huisregel stuurt het": "H4, H5, H9",
        "Wat meet je hier": "Tijdstip Bij zagerij (of 'V' + klokstand), voorraadkaarten in omloop en wachttijd Bij planning",
    },
    {
        "Rol": "Inkoop",
        "Krijgt binnen": "Voorraadstand grondstofvakken op de zaagmat; teruggelegde stenen van Klant op Leveranciersmat",
        "Doet": "Monitort zaagmat; schrijft bestelbon voor 20 stenen bij <= 4 stenen; wacht 2 klokminuten en haalt 20 stenen van Leveranciersmat",
        "Geeft door": "20 stenen van één kleur en maat naar het grondstofvak op de zaagmat",
        "Welke huisregel stuurt het": "H8 (en randvoorwaarde R6)",
        "Wat meet je hier": "Bestelklok en ophaalklok op bestelbon; aantal keren zonder stenen bij Zagerij",
    },
    {
        "Rol": "Zagerij",
        "Krijgt binnen": "Orderpapiertje of voorraadkaart op plek 1 van Zaagwachtrij; stenen uit grondstofvakken",
        "Doet": "Stelt 30 sec om bij kleurwissel (handen plat); bouwt tafels 1 voor 1 volgens bouwkaart; noteert 'Zagerij klaar'",
        "Geeft door": "Gebouwde tafels op orderpapiertje of voorraadkaart achteraan in Ketelwachtrij",
        "Welke huisregel stuurt het": "H5 (en randvoorwaarde R2, R10)",
        "Wat meet je hier": "Klokstand Bij zagerij -> Zagerij klaar (incl. zaagwachtrij), omstelminuten en materiaalkosten (50%)",
    },
    {
        "Rol": "Ketel",
        "Krijgt binnen": "Halffabricaten + orderpapiertje/voorraadkaart in Ketelwachtrij",
        "Doet": "Verzamelt 1 kleur per lading (max 8 vakken); wacht op >= 3 vakken (behalve spoed of >= 3 min wachttijd); impregneert 1 minuut (zandloper) en turft € 50",
        "Geeft door": "Geïmpregneerde tafels terug op eigen orderpapiertje naar Afwerking",
        "Welke huisregel stuurt het": "H6 (en randvoorwaarde R3, R10)",
        "Wat meet je hier": "Tijdstip Ketel in & Ketel uit, ketelwachttijd, aantal ladingen (€ 50) en bezettingsgraad per lading",
    },
    {
        "Rol": "Afwerking",
        "Krijgt binnen": "Geïmpregneerde tafels + orderpapiertje/voorraadkaart van Ketel",
        "Doet": "Klikt op elke tafel 1 afwerkingssteen (rood of bruin 2x4) links op het blad",
        "Geeft door": "Afgewerkte tafels + orderpapiertje/voorraadkaart aan Meetbank",
        "Welke huisregel stuurt het": "Geen specifieke huisregel (randvoorwaarde R4)",
        "Wat meet je hier": "Doorlooptijd Ketel uit -> Meetbank klaar (samen met Meetbank)",
    },
    {
        "Rol": "Meetbank",
        "Krijgt binnen": "Afgewerkte tafels + orderpapiertje/voorraadkaart van Afwerking",
        "Doet": "Gooit d20 per tafel (Wit 1, Blauw 1-2, Groen 1-3 afkeur); legt afkeur in Afvalvak; noteert afkeur & maakt herstelbon",
        "Geeft door": "Goede stuks + orderpapiertje (of voorraadkaart) naar Verzending; herstelbon terug naar Vak In (Orderbureau)",
        "Welke huisregel stuurt het": "H3 (en randvoorwaarde R5)",
        "Wat meet je hier": "Tijdstip Meetbank klaar, aantal afgekeurde stuks per order/kleur en aantal herstelbonnen",
    },
    {
        "Rol": "Verzending",
        "Krijgt binnen": "Goede stuks + orderpapiertje/voorraadkaart van Meetbank; gevulde witte BT uit voorraad van Planning",
        "Doet": "Legt voorraadkaarten in Voorraadvak (max 10); verzamelt orders in Verzendvak tot compleet (evt. aanvullen witte BT); noteert op verzendlijst",
        "Geeft door": "Complete order + orderpapiertje aan Klant; getekend leeg orderpapiertje terug naar vak Geleverd bij Verkoop",
        "Welke huisregel stuurt het": "H5, H7, H9",
        "Wat meet je hier": "Wachttijd Meetbank klaar -> Geleverd, aantal geleverde orders en tijdstippen op verzendlijst",
    },
]


# ----------------------------------------------------------------------
# ORDER-TIJDLIJN MODEL (2B & 2C)
# ----------------------------------------------------------------------
STEP_ORDER: List[str] = [
    "Bij verkoop",
    "Op de stapel",
    "Bij planning",
    "Zagerij",
    "Ketelwachtrij",
    "Ketel",
    "Afwerking en meetbank",
    "Verzending",
]


@dataclass
class OrderRecord:
    order_id: str
    klant: str
    artikel: str
    kleur: str
    aantal: int
    spoed: bool
    afgekeurd: int
    uit_voorraad: bool
    waarde: int
    beloofd: int
    vrijgave: int
    bij_orderbureau: int
    naar_planning: int
    bij_zagerij: int
    zagerij_klaar: int
    ketel_in: int
    ketel_uit: int
    meetbank_klaar: int
    geleverd: int
    herstel_opmerking: str = ""


@dataclass
class TimelineStep:
    step_nr: int
    stap: str
    rol: str
    begin_klok: int
    eind_klok: int
    duur: int
    soort: Literal["bezig", "wachten"]
    opmerking: str = ""


ORDER_PRESETS: Dict[str, OrderRecord] = {
    "F1-R1-02 (Te laat · afkeur, naslag p.10)": OrderRecord(
        order_id="F1-R1-02",
        klant="Coworking De Werf",
        artikel="Eettafel",
        kleur="blauw",
        aantal=4,
        spoed=False,
        afgekeurd=1,
        uit_voorraad=False,
        waarde=600,
        beloofd=12,
        vrijgave=22,
        bij_orderbureau=22,
        naar_planning=21,
        bij_zagerij=20,
        zagerij_klaar=18,
        ketel_in=18,
        ketel_uit=17,
        meetbank_klaar=16,
        geleverd=5,
        herstel_opmerking="1 tafel afgekeurd bij Meetbank (klok 16); order wachtte in Verzendvak op herstelorder 02-H1 tot klok 5 (7 min te laat).",
    ),
    "F1-R1-05 (Te laat · stapel & ketelwachtrij)": OrderRecord(
        order_id="F1-R1-05",
        klant="Woonwinkel Lindeboom",
        artikel="Eettafel",
        kleur="groen",
        aantal=5,
        spoed=False,
        afgekeurd=0,
        uit_voorraad=False,
        waarde=1000,
        beloofd=6,
        vrijgave=16,
        bij_orderbureau=15,
        naar_planning=11,
        bij_zagerij=10,
        zagerij_klaar=8,
        ketel_in=5,
        ketel_uit=4,
        meetbank_klaar=3,
        geleverd=2,
        herstel_opmerking="Lang gewacht op de stapel van 3 (4 min) en in de ketelwachtrij op voldoende vakken (3 min); 4 min te laat geleverd.",
    ),
    "F1-R1-08 (Spoedorder · 2C scenario)": OrderRecord(
        order_id="F1-R1-08",
        klant="Zorghotel Het Baken",
        artikel="Salontafel",
        kleur="wit",
        aantal=3,
        spoed=True,
        afgekeurd=0,
        uit_voorraad=False,
        waarde=240,
        beloofd=8,
        vrijgave=13,
        bij_orderbureau=13,
        naar_planning=13,
        bij_zagerij=13,
        zagerij_klaar=11,
        ketel_in=11,
        ketel_uit=10,
        meetbank_klaar=9,
        geleverd=8,
        herstel_opmerking="Spoedorder: sloeg Vak Stapel (H2) en Ketelwachtrij (H6) over en werd op tijd geleverd bij klok 8 (beloofd 8, doorlooptijd 5 min).",
    ),
    "F1-R1-02-H1 (Herstelorder na afkeur · 2C scenario)": OrderRecord(
        order_id="F1-R1-02-H1",
        klant="Coworking De Werf",
        artikel="Eettafel",
        kleur="blauw",
        aantal=1,
        spoed=False,
        afgekeurd=0,
        uit_voorraad=False,
        waarde=0,
        beloofd=12,
        vrijgave=16,
        bij_orderbureau=16,
        naar_planning=13,
        bij_zagerij=12,
        zagerij_klaar=11,
        ketel_in=8,
        ketel_uit=7,
        meetbank_klaar=6,
        geleverd=5,
        herstel_opmerking="Herstelorder liep via H3 eerst naar Orderbureau (3 min in stapel) en daarna 3 min in ketelwachtrij (H6) voordat 02 compleet geleverd kon worden.",
    ),
}


def build_timeline_steps(order: OrderRecord) -> List[TimelineStep]:
    """Bouw de 8 processtappen (of 3 bij uit_voorraad) op basis van de 9 kloktijden."""
    if order.uit_voorraad:
        return [
            TimelineStep(1, "Bij verkoop", "Verkoop", order.vrijgave, order.bij_orderbureau, max(0, order.vrijgave - order.bij_orderbureau), "wachten"),
            TimelineStep(2, "Op de stapel", "Orderbureau", order.bij_orderbureau, order.naar_planning, max(0, order.bij_orderbureau - order.naar_planning), "wachten"),
            TimelineStep(3, "Uit voorraad", "Verzending", order.naar_planning, order.geleverd, max(0, order.naar_planning - order.geleverd), "bezig", "Direct uit voorraadvak (H5)"),
        ]

    specs = [
        (1, "Bij verkoop", "Verkoop", order.vrijgave, order.bij_orderbureau, "wachten", ""),
        (2, "Op de stapel", "Orderbureau", order.bij_orderbureau, order.naar_planning, "wachten", ""),
        (3, "Bij planning", "Planning", order.naar_planning, order.bij_zagerij, "wachten", ""),
        (4, "Zagerij", "Zagerij", order.bij_zagerij, order.zagerij_klaar, "bezig", "Incl. wachten in zaagwachtrij"),
        (5, "Ketelwachtrij", "Ketel", order.zagerij_klaar, order.ketel_in, "wachten", ""),
        (6, "Ketel", "Ketel", order.ketel_in, order.ketel_uit, "bezig", ""),
        (7, "Afwerking en meetbank", "Afwerking & Meetbank", order.ketel_uit, order.meetbank_klaar, "bezig", ""),
        (8, "Verzending", "Verzending", order.meetbank_klaar, order.geleverd, "wachten", "Wacht op compleet / herstel (H7)" if order.afgekeurd > 0 else ""),
    ]
    return [
        TimelineStep(nr, stap, rol, b, e, max(0, b - e), soort, opm)
        for nr, stap, rol, b, e, soort, opm in specs
    ]


def analyze_order(order: OrderRecord) -> Dict[str, object]:
    """Bereken kernstatistieken van één order (doorlooptijd, bezig, wachten, grootste wachtplek, CEO-zin)."""
    steps = build_timeline_steps(order)
    doorlooptijd = max(0, order.vrijgave - order.geleverd)
    bezig_min = sum(s.duur for s in steps if s.soort == "bezig")
    wachten_min = sum(s.duur for s in steps if s.soort == "wachten")
    denom = max(1, bezig_min + wachten_min)
    bezig_pct = round(100.0 * bezig_min / denom, 1)
    wachten_pct = round(100.0 * wachten_min / denom, 1)

    wait_steps = [s for s in steps if s.soort == "wachten"]
    biggest_wait = max(wait_steps, key=lambda s: s.duur) if wait_steps else steps[0]

    te_laat_min = max(0, order.beloofd - order.geleverd)
    op_tijd = order.geleverd >= order.beloofd

    # Actieve banen & overdrachten voor vergelijking 2B vs 2C1
    if order.uit_voorraad:
        banen = ["Klant", "Verkoop", "Orderbureau", "Planning", "Verzending"]
        overdrachten = 6
    else:
        banen = ["Klant", "Verkoop", "Orderbureau", "Planning", "Zagerij", "Ketel", "Afwerking", "Meetbank", "Verzending"]
        overdrachten = 11
        if order.afgekeurd > 0:
            overdrachten += 6  # herstelbon terug naar Orderbureau + herstelroute

    ceo_zin = (
        f"Order {order.order_id} deed er {doorlooptijd} min over ({te_laat_min} min te laat), "
        f"waarvan {wachten_min} min ({wachten_pct:.0f}%) puur wachten was — met de grootste "
        f"vertraging bij '{biggest_wait.stap}' ({biggest_wait.duur} min)."
    )

    return {
        "steps": steps,
        "doorlooptijd": doorlooptijd,
        "bezig_min": bezig_min,
        "wachten_min": wachten_min,
        "bezig_pct": bezig_pct,
        "wachten_pct": wachten_pct,
        "te_laat_min": te_laat_min,
        "op_tijd": op_tijd,
        "grootste_wachtstap": biggest_wait.stap,
        "grootste_wacht_min": biggest_wait.duur,
        "actieve_banen": banen,
        "overdrachten_aantal": overdrachten,
        "ceo_zin": ceo_zin,
    }


def compare_orders_lanes(o1: OrderRecord, o2: OrderRecord) -> Dict[str, object]:
    """Vergelijk actieve banen en overdrachten tussen Order 1 en Order 2 (onderdeel 2C1)."""
    a1 = analyze_order(o1)
    a2 = analyze_order(o2)

    events1 = {
        "Stapel van 3 (H2)": not o1.spoed,
        "Direct naar Planning (Spoed)": o1.spoed,
        "Herstelbon Meetbank -> Orderbureau (H3)": o1.afgekeurd > 0,
        "Wachten in Verzendvak op HERSTEL (H7)": o1.afgekeurd > 0,
        "Ketelwachtrij >= 3 vakken (H6)": (not o1.spoed) and (o1.zagerij_klaar - o1.ketel_in > 0),
        "Fabriek overslaan via Voorraadvak (H5)": o1.uit_voorraad,
    }
    events2 = {
        "Stapel van 3 (H2)": not o2.spoed,
        "Direct naar Planning (Spoed)": o2.spoed,
        "Herstelbon Meetbank -> Orderbureau (H3)": o2.afgekeurd > 0 or "-H" in o2.order_id,
        "Wachten in Verzendvak op HERSTEL (H7)": o2.afgekeurd > 0,
        "Ketelwachtrij >= 3 vakken (H6)": (not o2.spoed) and (o2.zagerij_klaar - o2.ketel_in > 0),
        "Fabriek overslaan via Voorraadvak (H5)": o2.uit_voorraad,
    }
    komt_erbij = [k for k in events2 if events2[k] and not events1[k]]
    valt_weg = [k for k in events1 if events1[k] and not events2[k]]

    return {
        "order1_banen": a1["actieve_banen"],
        "order2_banen": a2["actieve_banen"],
        "order1_overdrachten": a1["overdrachten_aantal"],
        "order2_overdrachten": a2["overdrachten_aantal"],
        "komt_erbij": komt_erbij or ["Geen extra procesroute t.o.v. Order 1"],
        "valt_weg": valt_weg or ["Geen procesroute valt weg t.o.v. Order 1"],
    }


# ----------------------------------------------------------------------
# HUISREGEL-WIJZIGINGSSCENARIO'S (2C2)
# ----------------------------------------------------------------------
@dataclass
class RuleChangeScenario:
    id: str
    huisregel: str
    titel: str
    oude_situatie: str
    nieuwe_situatie: str
    betrokken_banen: List[str]
    overdrachten_delta: str
    before_steps: List[Tuple[str, str, str]]  # (role, label, shape)
    before_arrows: List[Tuple[int, int, str, str]]  # (src_idx, dst_idx, label, type)
    after_steps: List[Tuple[str, str, str]]
    after_arrows: List[Tuple[int, int, str, str]]
    voorspelling_fn: Callable[[OrderRecord], str]
    predict_order_fn: Callable[[OrderRecord], OrderRecord]


def _predict_h3_direct(o: OrderRecord) -> OrderRecord:
    if o.afgekeurd > 0:
        wacht_nu = max(0, o.meetbank_klaar - o.geleverd)
        besparing = min(wacht_nu, 5)  # geen stapel van 3 + voorrang in zagerij/ketel
        nieuwe_lev = min(o.meetbank_klaar - 1, o.geleverd + besparing)
        return OrderRecord(
            **{
                **o.__dict__,
                "order_id": f"{o.order_id} (H3 nieuw)",
                "geleverd": nieuwe_lev,
                "herstel_opmerking": f"Herstelbon direct naar Planning i.p.v. Orderbureau-stapel: bespaart ~{besparing} min bij Verzending.",
            }
        )
    return OrderRecord(**{**o.__dict__, "order_id": f"{o.order_id} (H3 nieuw)", "herstel_opmerking": "Geen afkeur bij deze order; tijdlijn blijft gelijk."})


def _predict_h2_geen_stapel(o: OrderRecord) -> OrderRecord:
    stapel_wacht = max(0, o.bij_orderbureau - o.naar_planning)
    if stapel_wacht > 0:
        shift = stapel_wacht
        return OrderRecord(
            **{
                **o.__dict__,
                "order_id": f"{o.order_id} (H2 nieuw)",
                "naar_planning": o.bij_orderbureau,
                "bij_zagerij": min(o.bij_orderbureau, o.bij_zagerij + shift),
                "zagerij_klaar": min(o.bij_orderbureau, o.zagerij_klaar + shift),
                "ketel_in": min(o.bij_orderbureau, o.ketel_in + shift),
                "ketel_uit": min(o.bij_orderbureau, o.ketel_uit + shift),
                "meetbank_klaar": min(o.bij_orderbureau, o.meetbank_klaar + shift),
                "geleverd": min(25, o.geleverd + shift),
                "herstel_opmerking": f"Stapelwachttijd van {stapel_wacht} min verdwijnt direct; alle volgende stappen schuiven {shift} min naar voren.",
            }
        )
    return OrderRecord(**{**o.__dict__, "order_id": f"{o.order_id} (H2 nieuw)", "herstel_opmerking": "Stapelwachttijd was al 0 min."})


def _predict_h6_ketel_sneller(o: OrderRecord) -> OrderRecord:
    ketel_wacht = max(0, o.zagerij_klaar - o.ketel_in)
    if ketel_wacht > 1:
        shift = ketel_wacht - 1
        return OrderRecord(
            **{
                **o.__dict__,
                "order_id": f"{o.order_id} (H6 nieuw)",
                "ketel_in": o.ketel_in + shift,
                "ketel_uit": o.ketel_uit + shift,
                "meetbank_klaar": o.meetbank_klaar + shift,
                "geleverd": min(25, o.geleverd + shift),
                "herstel_opmerking": f"Ketelwachttijd daalt van {ketel_wacht} min naar max 1 min: levert {shift} min eerder op.",
            }
        )
    return OrderRecord(**{**o.__dict__, "order_id": f"{o.order_id} (H6 nieuw)", "herstel_opmerking": "Order wachtte max 1 min voor de ketel; tijdswinst komt vooral vrij bij herstelorder of volle rij."})


def _predict_h5_geen_voorraad(o: OrderRecord) -> OrderRecord:
    # Zagerij heeft minder wachttijd doordat voorraadkaarten de zaagwachtrij niet langer bezet houden
    shift = 1 if (not o.uit_voorraad and o.bij_zagerij - o.zagerij_klaar >= 2) else 0
    return OrderRecord(
        **{
            **o.__dict__,
            "order_id": f"{o.order_id} (H5 nieuw)",
            "zagerij_klaar": o.zagerij_klaar + shift,
            "ketel_in": o.ketel_in + shift,
            "ketel_uit": o.ketel_uit + shift,
            "meetbank_klaar": o.meetbank_klaar + shift,
            "geleverd": o.geleverd + shift,
            "herstel_opmerking": "Zonder ongevraagde voorraadkaarten wordt de zagerij sneller vrij voor klantorders (+1 min winst, geen onnodig materiaal/ketel).",
        }
    )


RULE_SCENARIOS: Dict[str, RuleChangeScenario] = {
    "H3_direct": RuleChangeScenario(
        id="H3_direct",
        huisregel="H3",
        titel="H3 aanpassen · Herstelbon direct naar Planning (niet in stapel van 3)",
        oude_situatie="Meetbank stuurt herstelbon naar Vak In bij Orderbureau; herstelorder wacht daar in de stapel van drie.",
        nieuwe_situatie="Meetbank geeft herstelbon rechtstreeks aan Planning (plek 1 / voorrang), buiten de stapel van drie om.",
        betrokken_banen=["Meetbank", "Orderbureau", "Planning", "Verzending"],
        overdrachten_delta="-1 baanwissel & -1 wachtstap bij Orderbureau (Meetbank -> Planning i.p.v. Meetbank -> Orderbureau -> Planning)",
        before_steps=[
            ("Meetbank", "Stuk afgekeurd ->\nHerstelbon", "activity"),
            ("Orderbureau", "Vak In + Schrijf\nHERSTEL", "activity"),
            ("Orderbureau", "Vak Stapel\n(wacht op 3)", "queue"),
            ("Planning", "Zet op\nZaagwachtrij", "activity"),
            ("Verzending", "Wacht in\nVerzendvak", "queue"),
        ],
        before_arrows=[
            (0, 1, "bon [H3]", "informatie"),
            (1, 2, "HERSTEL", "informatie"),
            (2, 3, "stapel van 3", "informatie"),
            (3, 4, "na productie", "product"),
        ],
        after_steps=[
            ("Meetbank", "Stuk afgekeurd ->\nHerstelbon", "activity"),
            ("Planning", "Direct voorrang\nplek 1 Zaagrij", "activity"),
            ("Verzending", "Sneller compleet\n-> Klant", "activity"),
        ],
        after_arrows=[
            (0, 1, "bon direct [H3 nieuw]", "informatie"),
            (1, 2, "na snelle herstelroute", "product"),
        ],
        voorspelling_fn=lambda o: (
            f"Als H3 wordt aangepast zodat herstelbonnen niet meer via de stapel van drie op het Orderbureau gaan, "
            f"valt de volledige kantoor-wachttijd van de herstelorder weg. Bij {o.order_id} verwachten we dat "
            f"de wachttijd bij Verzending (nu {max(0, o.meetbank_klaar - o.geleverd)} min) met ~5 minuten daalt, "
            f"waardoor de order dichter bij beloofd ({o.beloofd}) geleverd wordt."
        ),
        predict_order_fn=_predict_h3_direct,
    ),
    "H2_geen_stapel": RuleChangeScenario(
        id="H2_geen_stapel",
        huisregel="H2",
        titel="H2 afschaffen · Elke order meteen naar Planning (geen stapel van 3)",
        oude_situatie="Orderbureau wacht tot er drie orderpapiertjes op Vak Stapel liggen voordat het naar Planning loopt.",
        nieuwe_situatie="Orderbureau geeft elk orderpapiertje meteen na overschrijven door aan Planning (batch = 1).",
        betrokken_banen=["Orderbureau", "Planning"],
        overdrachten_delta="Zelfde banen, maar 3x vaker lopen per order zonder batch-wachttijd op Vak Stapel",
        before_steps=[
            ("Orderbureau", "Schrijf\norderpapiertje", "activity"),
            ("Orderbureau", "Vak Stapel\n(wacht op 3)", "queue"),
            ("Planning", "Sorteer & zet\nin Zaagrij", "activity"),
        ],
        before_arrows=[
            (0, 1, "op stapel [H2]", "informatie"),
            (1, 2, "per 3 orders", "informatie"),
        ],
        after_steps=[
            ("Orderbureau", "Schrijf\norderpapiertje", "activity"),
            ("Planning", "Direct sorteren &\nin Zaagrij", "activity"),
        ],
        after_arrows=[
            (0, 1, "direct 1 voor 1 [H2 nieuw]", "informatie"),
        ],
        voorspelling_fn=lambda o: (
            f"Zonder stapel van drie verdwijnt de wachttijd 'Op de stapel' (nu {max(0, o.bij_orderbureau - o.naar_planning)} min) "
            f"voor {o.order_id} volledig, en blijft aan het eind van de ronde geen order meer onverwerkt achter (Wat-als F verdwijnt)."
        ),
        predict_order_fn=_predict_h2_geen_stapel,
    ),
    "H6_ketel_sneller": RuleChangeScenario(
        id="H6_ketel_sneller",
        huisregel="H6",
        titel="H6 versoepelen · Ketel start al bij >= 2 vakken of na max 1 min wachten",
        oude_situatie="Ketel wacht op minimaal 3 gevulde vakken van dezelfde kleur (of 3 minuten wachttijd).",
        nieuwe_situatie="Ketel start al vanaf 2 vakken (of na max 1 minuut wachten); minder wachttijd, maar mogelijk meer € 50 ladingen.",
        betrokken_banen=["Zagerij", "Ketel", "Afwerking"],
        overdrachten_delta="Zelfde banen en overdrachten, maar kortere doorlooptijd in Ketelwachtrij",
        before_steps=[
            ("Zagerij", "Zagerij klaar", "activity"),
            ("Ketel", "Ketelwachtrij\n(>=3 of 3 min)", "queue"),
            ("Ketel", "Impregneer\n(1 min)", "activity"),
        ],
        before_arrows=[
            (0, 1, "tafels", "product"),
            (1, 2, "pas bij 3+ [H6]", "product"),
        ],
        after_steps=[
            ("Zagerij", "Zagerij klaar", "activity"),
            ("Ketel", "Korte wachtrij\n(>=2 of 1 min)", "queue"),
            ("Ketel", "Impregneer\n(1 min)", "activity"),
        ],
        after_arrows=[
            (0, 1, "tafels", "product"),
            (1, 2, "sneller starten [H6 nieuw]", "product"),
        ],
        voorspelling_fn=lambda o: (
            f"Door H6 te versoepelen daalt de wachttijd in de Ketelwachtrij (nu {max(0, o.zagerij_klaar - o.ketel_in)} min). "
            f"De order komt eerder bij Afwerking en Meetbank aan, al stijgt het aantal ketelladingen (€ 50/lading)."
        ),
        predict_order_fn=_predict_h6_ketel_sneller,
    ),
    "H5_geen_voorraad": RuleChangeScenario(
        id="H5_geen_voorraad",
        huisregel="H5",
        titel="H5 aanpassen · Geen voorraadkaarten meer op een lege zaagwachtrij",
        oude_situatie="Bij een lege zaagwachtrij legt Planning voorraadkaarten (2 witte BT) neer; deze bezetten zagerij & ketel.",
        nieuwe_situatie="Alleen op klantorder produceren (make-to-order): geen voorraadkaarten die echte klantorders vertragen.",
        betrokken_banen=["Planning", "Zagerij", "Ketel", "Verzending"],
        overdrachten_delta="Minder interne voorraad-overdrachten; directe witte-BT voorraadlevering vervalt bij leeg voorraadvak",
        before_steps=[
            ("Planning", "Zaagrij leeg?\nLeg voorraadkaart", "activity"),
            ("Zagerij", "Zaag 2 witte BT\n(bezet capaciteit)", "activity"),
            ("Verzending", "Voorraadvak\n(max 10)", "stock"),
        ],
        before_arrows=[
            (0, 1, "voorraadkaart [H5]", "informatie"),
            (1, 2, "voorraadtafels", "product"),
        ],
        after_steps=[
            ("Planning", "Alleen klantorders\nplannen", "activity"),
            ("Zagerij", "Direct beschikbaar\nvoor klantorder", "activity"),
        ],
        after_arrows=[
            (0, 1, "klantorder eerst [H5 nieuw]", "informatie"),
        ],
        voorspelling_fn=lambda o: (
            f"Zonder voorraadkaarten wordt de Zagerij niet geblokkeerd door voorraadwerk en verbruikt de fabriek geen € 20/stuk aan onverkochte tafels."
        ),
        predict_order_fn=_predict_h5_geen_voorraad,
    ),
}
