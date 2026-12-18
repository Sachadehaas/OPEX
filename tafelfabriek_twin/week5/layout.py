"""Ruimtelijke Digital Twin voor Week 5 · Opzet 3 (Groep 19: hal 88 x 33 m = 2.904 m2).

Bevat:
- Exacte hal-geometrie van werkblad_opzet3.pdf (Laaddock x=0, y=4..28; vast Kantoor 10x10m op x=40..50, y=23..33)
- Alle 8 machines op ware grootte (1 hokje = 1 m) met IN- en UIT-zijde + verplicht 6x6m laadspoor voor de Ketel
- Verschuifbare en schaalbare wachtrij-/opslagvakken met automatische Little's Law & piekdag-vulling
- Expres verbeterbare Startopstelling v1 (geldig bij 0% groei, maar zonder rollerbanen <=3m, met omweg-meters en krappe groeivakken)
- Live validatie (botsingen met muren, kantoor, laadspoor of elkaar), Manhattan-gangpadroute van één partij, rollerbaan-detectie en heftruckuren-berekening
- Interactieve SVG-renderer voor in Streamlit
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass
import html
import json
import math
import os
import re
from typing import Dict, List, Optional, Tuple

import pandas as pd

from shared import ui_theme as ui
from week4.analytics import fmt_nl
from week5.loader import PALLET_CONFIG, Week5Dataset
from week5.twin_model import TwinParameters, compute_monthly_twin_table

HALL_W = 88.0
HALL_H = 33.0
SPLIT_X = 44.0  # Vel 1 = 0..44 m, Vel 2 = 44..88 m

LAYOUTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "layouts")
DEFAULT_GROUP_LAYOUT_FILE = "groep19_opstelling.json"
STARTOPSTELLING_V1_FILE = "startopstelling_v1.json"

# Vaste elementen op werkblad_opzet3.pdf (y=0 ondermuur, y=33 bovenmuur)
OFFICE_RECT = (40.0, 23.0, 10.0, 10.0)  # x, y, w, h -> x=40..50, y=23..33
DOCK_SEGMENT = (0.0, 4.0, 0.0, 28.0)    # x=0, y=4..28 (midden op y=16)
DOCK_IN_POINT = (0.5, 23.0)             # Hout lossen (bovenste vrachtwagenplek)
DOCK_OUT_POINT = (0.5, 9.0)             # Tafels laden (onderste vrachtwagenplek)

# Vaste machine-afmetingen (lengte x breedte in meters) uit machines_ware_grootte.pdf
MACHINE_SPECS: Dict[str, Dict[str, object]] = {
    "afkortzaag": {
        "naam": "Afkortzaag",
        "base_w": 12.0,
        "base_h": 2.0,
        "single_door": False,
        "free_front_m": 0.0,
        "kleur": "#F6D5B0",
        "rand": "#9A5B13",
        "afdeling": "Zagerij",
    },
    "formaatzaag": {
        "naam": "Formaatzaag",
        "base_w": 6.0,
        "base_h": 4.0,
        "single_door": False,
        "free_front_m": 0.0,
        "kleur": "#F6D5B0",
        "rand": "#9A5B13",
        "afdeling": "Zagerij",
    },
    "cnc_frees": {
        "naam": "CNC-frees",
        "base_w": 8.0,
        "base_h": 4.0,
        "single_door": False,
        "free_front_m": 0.0,
        "kleur": "#F6D5B0",
        "rand": "#9A5B13",
        "afdeling": "Zagerij",
    },
    "ketel": {
        "naam": "Impregneerketel",
        "base_w": 8.0,
        "base_h": 6.0,
        "single_door": True,     # 1 deur aan korte kant (6 m) voor IN én UIT
        "door_on_long": False,
        "free_front_m": 6.0,     # Verplicht 6 m vrij laadspoor vóór de deur
        "kleur": "#D8B4AE",
        "rand": "#7F3B32",
        "afdeling": "Ketel",
    },
    "droogkamer": {
        "naam": "Droogkamer",
        "base_w": 10.0,
        "base_h": 8.0,
        "single_door": True,     # Grote deur (4 m) midden lange kant (10 m)
        "door_on_long": True,
        "free_front_m": 0.0,
        "kleur": "#F2D7D5",
        "rand": "#922B21",
        "afdeling": "Ketel",
    },
    "schuurstraat": {
        "naam": "Schuurstraat",
        "base_w": 12.0,
        "base_h": 4.0,
        "single_door": False,
        "free_front_m": 0.0,
        "kleur": "#EFE6D5",
        "rand": "#6E5A3A",
        "afdeling": "Afwerking",
    },
    "lakstraat": {
        "naam": "Lakstraat",
        "base_w": 12.0,
        "base_h": 4.0,
        "single_door": False,
        "free_front_m": 0.0,
        "kleur": "#EFE6D5",
        "rand": "#6E5A3A",
        "afdeling": "Afwerking",
    },
    "schuurstraat_2": {
        "naam": "Schuurstraat 2 (parallel)",
        "base_w": 12.0,
        "base_h": 4.0,
        "single_door": False,
        "free_front_m": 0.0,
        "kleur": "#EFE6D5",
        "rand": "#0F766E",
        "afdeling": "Afwerking",
    },
    "lakstraat_2": {
        "naam": "Lakstraat 2 (parallel)",
        "base_w": 12.0,
        "base_h": 4.0,
        "single_door": False,
        "free_front_m": 0.0,
        "kleur": "#EFE6D5",
        "rand": "#0F766E",
        "afdeling": "Afwerking",
    },
    "meetbank": {
        "naam": "Meetbank",
        "base_w": 4.0,
        "base_h": 2.0,
        "single_door": False,
        "free_front_m": 0.0,
        "kleur": "#D7BDE2",
        "rand": "#6C3483",
        "afdeling": "Meetbank",
    },
    "l0_ontschorsen": {
        "naam": "L0.1 Ontschorsen",
        "base_w": 8.0,
        "base_h": 3.0,
        "single_door": False,
        "free_front_m": 0.0,
        "kleur": "#D1FAE5",
        "rand": "#0F766E",
        "afdeling": "Plankenzagerij L0",
    },
    "l0_zagen_schuren": {
        "naam": "L0.3 Zagen/Schuren",
        "base_w": 10.0,
        "base_h": 4.0,
        "single_door": False,
        "free_front_m": 0.0,
        "kleur": "#D1FAE5",
        "rand": "#0F766E",
        "afdeling": "Plankenzagerij L0",
    },
    "l0_afwerking": {
        "naam": "L0.4 Afwerking (L0)",
        "base_w": 6.0,
        "base_h": 4.0,
        "single_door": False,
        "free_front_m": 0.0,
        "kleur": "#D1FAE5",
        "rand": "#0F766E",
        "afdeling": "Plankenzagerij L0",
    },
}

ORIENTATION_LABELS = {
    "LR": "Horizontaal: IN links -> UIT rechts (of deur links)",
    "RL": "Horizontaal: IN rechts -> UIT links (of deur rechts)",
    "BT": "Verticaal: IN onder -> UIT boven (of deur onder)",
    "TB": "Verticaal: IN boven -> UIT onder (of deur boven)",
}


@dataclass
class FloorItem:
    id: str
    naam: str
    kind: str          # "machine" of "vak"
    x: float           # linkeronderhoek in meters (0..88)
    y: float           # linkeronderhoek in meters (0..33)
    w: float           # breedte langs x in meters
    h: float           # hoogte langs y in meters
    orient: str        # "LR", "RL", "BT", "TB"
    mes_vak_key: str = ""


def _dims_for_machine(m_id: str, orient: str) -> Tuple[float, float]:
    spec = MACHINE_SPECS[m_id]
    bw = float(spec["base_w"])
    bh = float(spec["base_h"])
    if bool(spec.get("door_on_long", False)):
        # Droogkamer: lange zijde = 10m. Als deur onder (BT) of boven (TB) zit, ligt lange zijde horizontaal (10x8).
        # Als deur links (LR) of rechts (RL) zit, ligt lange zijde verticaal (8x10).
        if orient in ("BT", "TB"):
            return bw, bh
        return bh, bw
    # Overige machines: IN/UIT of keteldeur zit op korte kant.
    # Bij LR / RL ligt de lange kant horizontaal (bw x bh); bij BT / TB verticaal (bh x bw).
    if orient in ("LR", "RL"):
        return bw, bh
    return bh, bw


def get_in_out_points(item: FloorItem) -> Tuple[Tuple[float, float], Tuple[float, float]]:
    """Geef exacte (IN_x, IN_y) en (UIT_x, UIT_y) coördinaten in meters op de rand van een machine of vak."""
    cx = item.x + item.w / 2.0
    cy = item.y + item.h / 2.0

    if item.kind == "vak":
        if item.orient == "LR":
            return (item.x, cy), (item.x + item.w, cy)
        if item.orient == "RL":
            return (item.x + item.w, cy), (item.x, cy)
        if item.orient == "BT":
            return (cx, item.y), (cx, item.y + item.h)
        return (cx, item.y + item.h), (cx, item.y)

    spec = MACHINE_SPECS[item.id]
    if bool(spec["single_door"]):
        # Eén grote deur voor IN én UIT op de gekozen zijde
        if item.orient == "LR":  # deur links
            pt = (item.x, cy)
        elif item.orient == "RL":  # deur rechts
            pt = (item.x + item.w, cy)
        elif item.orient == "BT":  # deur onder
            pt = (cx, item.y)
        else:  # TB: deur boven
            pt = (cx, item.y + item.h)
        return pt, pt

    if item.orient == "LR":
        return (item.x, cy), (item.x + item.w, cy)
    if item.orient == "RL":
        return (item.x + item.w, cy), (item.x, cy)
    if item.orient == "BT":
        return (cx, item.y), (cx, item.y + item.h)
    return (cx, item.y + item.h), (cx, item.y)


def get_ketel_laadspoor_rect(ketel_item: FloorItem) -> Tuple[float, float, float, float]:
    """Bereken het verplichte 6 m vrije laadspoor-rechthoek (x, y, w, h) vóór de keteldeur."""
    free_m = 6.0
    if ketel_item.orient == "LR":  # deur links
        return (ketel_item.x - free_m, ketel_item.y, free_m, ketel_item.h)
    if ketel_item.orient == "RL":  # deur rechts
        return (ketel_item.x + ketel_item.w, ketel_item.y, free_m, ketel_item.h)
    if ketel_item.orient == "BT":  # deur onder
        return (ketel_item.x, ketel_item.y - free_m, ketel_item.w, free_m)
    return (ketel_item.x, ketel_item.y + ketel_item.h, ketel_item.w, free_m)


def build_initial_layout_v1() -> List[FloorItem]:
    """Startopstelling v1 (Groep 19 · Opzet 3):
    100% geldig bij 0% groei (geen botsingen, alle piekdag-wachtrijen passen),
    MAAR expres suboptimaal zodat de groep deze zichtbaar kan verbeteren:
    - Zaagmachines en Schuur-/Lakstraat staan > 3 m uit elkaar (0 rollerbanen benut -> extra heftruckritten)
    - Zig-zag opstelling door de 88 m hal geeft veel rijmeters (~250+ m per partij)
    - Rij afwerking (24 m2), Droogvak lak (25 m2) en Verzendzone (35 m2) hebben weinig groeimarge
    """
    return [
        # Opslag- & wachtrijvakken
        FloorItem("houtopslag", "Houtopslag", "vak", x=3.0, y=23.0, w=8.0, h=6.0, orient="LR", mes_vak_key="Houtopslag"),
        FloorItem("rij_zagerij", "Rij zagerij", "vak", x=14.0, y=25.0, w=4.0, h=3.0, orient="LR", mes_vak_key="Rij zagerij"),
        FloorItem("lijm_vak", "Lijm uitharden (24/7)", "vak", x=22.0, y=15.0, w=5.0, h=4.0, orient="LR", mes_vak_key="Lijm uitharden"),
        FloorItem("rij_ketel", "Rij ketel", "vak", x=62.0, y=25.0, w=4.0, h=3.0, orient="LR", mes_vak_key="Rij ketel"),
        FloorItem("rij_afwerking", "Rij afwerking", "vak", x=53.0, y=13.0, w=6.0, h=4.0, orient="RL", mes_vak_key="Rij afwerking"),
        FloorItem("droogvak_lak", "Droogvak lak (24/7)", "vak", x=18.0, y=3.0, w=5.0, h=5.0, orient="RL", mes_vak_key="Droogvak lak"),
        FloorItem("rij_meetbank", "Rij meetbank", "vak", x=55.0, y=3.0, w=4.0, h=3.0, orient="LR", mes_vak_key="Rij meetbank"),
        FloorItem("verzendzone", "Verzendzone", "vak", x=3.0, y=5.0, w=7.0, h=5.0, orient="RL", mes_vak_key="Verzendzone"),
        # De 8 machines op exacte ware grootte
        FloorItem("afkortzaag", "Afkortzaag", "machine", x=20.0, y=28.0, w=12.0, h=2.0, orient="LR"),
        FloorItem("formaatzaag", "Formaatzaag", "machine", x=31.0, y=16.0, w=6.0, h=4.0, orient="RL"),
        FloorItem("cnc_frees", "CNC-frees", "machine", x=42.0, y=15.0, w=8.0, h=4.0, orient="LR"),
        FloorItem("ketel", "Impregneerketel", "machine", x=77.0, y=24.0, w=8.0, h=6.0, orient="LR"),
        FloorItem("droogkamer", "Droogkamer", "machine", x=74.0, y=10.0, w=10.0, h=8.0, orient="BT"),
        FloorItem("schuurstraat", "Schuurstraat", "machine", x=37.0, y=8.0, w=12.0, h=4.0, orient="RL"),
        FloorItem("lakstraat", "Lakstraat", "machine", x=20.0, y=9.0, w=12.0, h=4.0, orient="RL"),
        FloorItem("meetbank", "Meetbank", "machine", x=63.0, y=3.0, w=4.0, h=2.0, orient="RL"),
    ]


def apply_machine_orientation(item: FloorItem, new_orient: str) -> FloorItem:
    """Roteer een machine of vak naar nieuwe oriëntatie met behoud van juiste ware-grootte maten."""
    updated = deepcopy(item)
    updated.orient = new_orient
    if updated.kind == "machine":
        nw, nh = _dims_for_machine(updated.id, new_orient)
        updated.w = nw
        updated.h = nh
    return updated


def ensure_layouts_dir() -> str:
    """Zorg dat `tafelfabriek_twin/week5/layouts/` bestaat en minimaal `startopstelling_v1.json` bevat."""
    os.makedirs(LAYOUTS_DIR, exist_ok=True)
    v1_path = os.path.join(LAYOUTS_DIR, STARTOPSTELLING_V1_FILE)
    if not os.path.isfile(v1_path):
        with open(v1_path, "w", encoding="utf-8") as f:
            json.dump([asdict(it) for it in build_initial_layout_v1()], f, indent=2, ensure_ascii=False)
    return LAYOUTS_DIR


def list_saved_layouts() -> List[str]:
    """Geef alle `.json`-opstellingen in `week5/layouts/` terug (met `groep19_opstelling.json` vooraan indien aanwezig)."""
    ensure_layouts_dir()
    files = sorted(fn for fn in os.listdir(LAYOUTS_DIR) if fn.endswith(".json") and not fn.startswith("."))
    if DEFAULT_GROUP_LAYOUT_FILE in files:
        files.remove(DEFAULT_GROUP_LAYOUT_FILE)
        files.insert(0, DEFAULT_GROUP_LAYOUT_FILE)
    return files


def save_layout_to_dir(items: List[FloorItem], name: str = DEFAULT_GROUP_LAYOUT_FILE) -> str:
    """Sla huidige plattegrond direct op als `.json` in `tafelfabriek_twin/week5/layouts/`."""
    ensure_layouts_dir()
    clean_stem = re.sub(r"[^A-Za-z0-9_-]+", "_", (name or "").strip().replace(".json", "")).strip("_")
    if not clean_stem:
        clean_stem = "groep19_opstelling"
    fn = f"{clean_stem}.json"
    out_path = os.path.join(LAYOUTS_DIR, fn)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump([asdict(it) for it in items], f, indent=2, ensure_ascii=False)
    return fn


def load_layout_from_dir(filename: str) -> List[FloorItem]:
    """Laad een opgeslagen `.json`-plattegrond uit `tafelfabriek_twin/week5/layouts/`."""
    ensure_layouts_dir()
    p = os.path.join(LAYOUTS_DIR, filename)
    if not os.path.isfile(p):
        return build_initial_layout_v1()
    with open(p, "r", encoding="utf-8") as f:
        data = json.load(f)
    loaded = [FloorItem(**d) for d in data]
    return loaded if len(loaded) == 16 else build_initial_layout_v1()


def load_default_or_saved_layout() -> Tuple[List[FloorItem], str]:
    """Laad `groep19_opstelling.json` als de groep al een indeling heeft opgeslagen, anders `startopstelling_v1.json`."""
    ensure_layouts_dir()
    grp_p = os.path.join(LAYOUTS_DIR, DEFAULT_GROUP_LAYOUT_FILE)
    if os.path.isfile(grp_p):
        return load_layout_from_dir(DEFAULT_GROUP_LAYOUT_FILE), DEFAULT_GROUP_LAYOUT_FILE
    return build_initial_layout_v1(), STARTOPSTELLING_V1_FILE


def _rects_overlap(r1: Tuple[float, float, float, float], r2: Tuple[float, float, float, float], eps: float = 0.05) -> bool:
    x1, y1, w1, h1 = r1
    x2, y2, w2, h2 = r2
    return not (
        x1 + w1 <= x2 + eps
        or x2 + w2 <= x1 + eps
        or y1 + h1 <= y2 + eps
        or y2 + h2 <= y1 + eps
    )


def validate_layout(items: List[FloorItem]) -> List[str]:
    """Controleer op botsingen met halmuren (88x33), vast kantoor (10x10), ketel-laadspoor (6x6) en onderlinge overlap."""
    warnings: List[str] = []
    item_map = {it.id: it for it in items}

    for it in items:
        if it.x < -0.01 or it.y < -0.01 or it.x + it.w > HALL_W + 0.01 or it.y + it.h > HALL_H + 0.01:
            warnings.append(f"{it.naam} steekt buiten de halmuren (0..88 x 0..33 m).")
        if _rects_overlap((it.x, it.y, it.w, it.h), OFFICE_RECT):
            warnings.append(f"{it.naam} overlapt met het vaste Kantoor (x=40..50, y=23..33 m).")

    if "ketel" in item_map:
        ket = item_map["ketel"]
        lsp = get_ketel_laadspoor_rect(ket)
        if lsp[0] < -0.01 or lsp[1] < -0.01 or lsp[0] + lsp[2] > HALL_W + 0.01 or lsp[1] + lsp[3] > HALL_H + 0.01:
            warnings.append("Het 6 m laadspoor vóór de Impregneerketel steekt buiten de halmuur.")
        if _rects_overlap(lsp, OFFICE_RECT):
            warnings.append("Het 6 m laadspoor vóór de Impregneerketel botst met het vaste Kantoor.")
        for it in items:
            if it.id != "ketel" and _rects_overlap((it.x, it.y, it.w, it.h), lsp):
                warnings.append(f"{it.naam} blokkeert het verplichte 6 m vrije laadspoor vóór de Impregneerketel.")

    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i], items[j]
            if _rects_overlap((a.x, a.y, a.w, a.h), (b.x, b.y, b.w, b.h)):
                warnings.append(f"Overlap op de vloer tussen {a.naam} en {b.naam}.")

    return warnings


# Volgorde waarin een pallet van een productiepartij door de hal beweegt (steeds van UIT van bron naar IN van doel)
PARTIJ_FLOW_SEQUENCE: List[Tuple[str, str, bool]] = [
    # (from_id, to_id, rollerbaan_toegestaan)
    ("__dock_in__", "houtopslag", False),
    ("houtopslag", "rij_zagerij", False),
    ("rij_zagerij", "afkortzaag", True),
    ("afkortzaag", "formaatzaag", True),
    ("formaatzaag", "lijm_vak", True),
    ("lijm_vak", "cnc_frees", True),
    ("cnc_frees", "rij_ketel", False),
    ("rij_ketel", "ketel", False),
    ("ketel", "droogkamer", False),
    ("droogkamer", "rij_afwerking", False),
    ("rij_afwerking", "schuurstraat", True),
    ("schuurstraat", "lakstraat", True),
    ("lakstraat", "droogvak_lak", True),
    ("droogvak_lak", "rij_meetbank", False),
    ("rij_meetbank", "meetbank", True),
    ("meetbank", "verzendzone", False),
    ("verzendzone", "__dock_out__", False),
]


def _manhattan_dist(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
    """Gangpad-afstand in meters volgens het orthogonale raster (1 hokje = 1 m)."""
    return abs(p2[0] - p1[0]) + abs(p2[1] - p1[1])


def _polyline_dist(pts: List[Tuple[float, float]]) -> float:
    """Totale orthogonale/euclidische lengte van een route langs meerdere tussenpunten."""
    tot = 0.0
    for idx in range(len(pts) - 1):
        x1, y1 = pts[idx]
        x2, y2 = pts[idx + 1]
        tot += math.hypot(x2 - x1, y2 - y1)
    return tot


def _build_leg_geometry(
    src_id: str,
    dst_id: str,
    p_out: Tuple[float, float],
    p_in: Tuple[float, float],
    item_map: Dict[str, FloorItem],
) -> Tuple[List[float], List[float], Tuple[float, float], float, Optional[Tuple[float, float, str]]]:
    """Geef (path_x, path_y, label_xy, dist_m, arrow_hint) voor een route-segment zonder machines te doorkruisen."""
    if src_id == "l0_afwerking" and dst_id == "houtopslag" and "l0_afwerking" in item_map and "houtopslag" in item_map:
        l0_items = [item_map[k] for k in ("l0_ontschorsen", "l0_sorteren", "l0_zagen_schuren", "l0_afwerking") if k in item_map]
        dst_it = item_map["houtopslag"]
        l0_bottom = min(it.y for it in l0_items)
        dst_top = dst_it.y + dst_it.h
        if l0_bottom > dst_top + 0.5:
            aisle_y = (l0_bottom + dst_top) / 2.0
            exit_x = p_out[0] + 1.0 if item_map[src_id].orient == "LR" else p_out[0]
            exit_x = min(HALL_W - 0.5, max(0.5, exit_x))
            enter_x = dst_it.x + dst_it.w / 2.0
            pts = [
                (p_out[0], p_out[1]),
                (exit_x, p_out[1]),
                (exit_x, aisle_y),
                (enter_x, aisle_y),
                (enter_x, dst_top),
            ]
            lbl_xy = ((exit_x + enter_x) / 2.0, aisle_y)
            return [p[0] for p in pts], [p[1] for p in pts], lbl_xy, _polyline_dist(pts), (enter_x, dst_top + 0.25, "▼")

    x1, y1 = p_out
    x2, y2 = p_in
    pts = [(x1, y1), (x2, y1), (x2, y2)]
    lbl_xy = ((x1 + x2) / 2.0, (y1 + y2) / 2.0)
    arrow_hint = None
    if src_id == "__dock_in_teak__":
        lbl_xy = ((x1 + x2) / 2.0, y1 + 1.8)
        arrow_hint = (x2 - 0.15, y2, "►")
    elif src_id == "__dock_in_main__":
        lbl_xy = (x1 + 1.6, y1 - 1.5)
        arrow_hint = (x2 - 0.15, y2, "►")
    elif src_id == "rij_afwerking" and dst_id == "schuurstraat_2":
        mid_x = (x1 + x2) / 2.0
        pts = [(x1, y1), (mid_x, y1), (mid_x, y2), (x2, y2)]
        lbl_xy = (mid_x, y2 - 1.2 if y2 > y1 else y2 + 1.2)
        return [p[0] for p in pts], [p[1] for p in pts], lbl_xy, _manhattan_dist(p_out, p_in), arrow_hint
    elif src_id == "lakstraat_2" and dst_id == "droogvak_lak":
        mid_x = (x1 + x2) / 2.0
        pts = [(x1, y1), (mid_x, y1), (mid_x, y2), (x2, y2)]
        lbl_xy = (mid_x, y1 - 1.5 if y1 > y2 else y1 + 1.5)
        return [p[0] for p in pts], [p[1] for p in pts], lbl_xy, _manhattan_dist(p_out, p_in), arrow_hint
    return [p[0] for p in pts], [p[1] for p in pts], lbl_xy, _manhattan_dist(p_out, p_in), arrow_hint


def _get_teak_share(ds: Week5Dataset) -> float:
    """Bepaal exacte aandeel Teak-tafels op L1 voor verdeling over de 2 aanvoerstromen."""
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


def evaluate_spatial_twin(
    ds: Week5Dataset,
    params: TwinParameters,
    items: List[FloorItem],
    growth_pct: float = 0.0,
    ref_periode: str = "2026-10",
) -> Dict[str, object]:
    """Bereken alle ruimtelijke twin-uitkomsten voor de huidige plattegrond en groeiknop:
    - Vakbezetting volgens Little (gemiddeld) én op één drukke piekdag (m2 vs vakcapaciteit m2)
    - Route in meters van één partij (van UIT naar IN over het gangpad)
    - Rollerbaan-detectie (afstand <= 3,0 m tussen UIT en IN)
    - Totale maandelijkse heftruckritten, heftruckuren en heftruckbezetting (%)
    """
    g_mult = max(0.05, 1.0 + growth_pct / 100.0)
    item_map = {it.id: it for it in items}
    warnings = validate_layout(items)

    mt = compute_monthly_twin_table(ds, params, growth_pct=growth_pct, demand_source="MES_en_ERP", target_periodes=[ref_periode])
    sub_m = mt[(mt["Periode"] == ref_periode) & (mt["Station"] != "Zagerij L1 (personeel totaal)")].set_index("Station")
    workdays = int(sub_m["Werkdagen"].iloc[0]) if len(sub_m) else 22

    # Basis piekdag-verhoudingen uit vloer_einde_dag.csv
    vl_ref = ds.vloer_einde_dag[ds.vloer_einde_dag["Periode"] == ref_periode]
    if vl_ref.empty:
        vl_ref = ds.vloer_einde_dag
    peak_23 = vl_ref.groupby("Vak")["Bezet_m2"].max().to_dict()
    avg_23 = vl_ref.groupby("Vak")["Bezet_m2"].mean().to_dict()

    m0 = compute_monthly_twin_table(ds, params, growth_pct=0.0, demand_source="MES_en_ERP", target_periodes=[ref_periode])
    m0_ref = m0[(m0["Periode"] == ref_periode) & (m0["Station"] != "Zagerij L1 (personeel totaal)")].set_index("Station")
    afw_base_little = max(1.0, float(m0_ref.loc["Afwerking", "Vloer_m2_little"]))
    afw_peak_factor = peak_23.get("Rij afwerking", 21.2) / afw_base_little

    # 1. Bereken Little-m2 en Piekdag-m2 per vak op de plattegrond
    tafels_mnd = float(sub_m.loc["Afkortzaag", "Tafels"]) if "Afkortzaag" in sub_m.index else 500.0 * g_mult
    partijen_dag = (tafels_mnd / max(1.0, params.avg_tafels_per_partij)) / max(1, workdays)
    m2_stroom_per_dag = partijen_dag * params.avg_m2_per_partij

    vak_rows: List[Dict[str, object]] = []
    vak_status_map: Dict[str, Dict[str, object]] = {}

    for it in items:
        if it.kind != "vak":
            continue
        cap_m2 = it.w * it.h
        if it.id == "houtopslag":
            # Houtopslag: ~1 week plankenbuffer (~25-32 m2 bij 0% groei)
            little_m2 = 22.0 * g_mult
            piek_m2 = 30.0 * g_mult
            bron_lbl = "Stuklijst & weekbuffer planken"
        elif it.id == "rij_zagerij":
            little_m2 = float(sub_m.loc["CNC-frees", "Vloer_m2_little"])
            piek_m2 = max(3.0 * g_mult, little_m2 * 1.6)
            bron_lbl = "Little (CNC-frees wacht) & vloer_einde_dag"
        elif it.id == "lijm_vak":
            # Lijm uitharden duurt 12u (0,5 etmaal): Little = m2_per_dag * (12 / 24 * 22/30 factor ~ 0,65 werkdag)
            little_m2 = m2_stroom_per_dag * 0.65
            piek_m2 = max(little_m2 * 1.6, 10.0 * g_mult)
            bron_lbl = "Little (12u uitharden · eventlog.csv)"
        elif it.id == "rij_ketel":
            little_m2 = float(sub_m.loc["Ketel", "Vloer_m2_little"])
            piek_m2 = max(peak_23.get("Rij ketel", 9.2) * (0.4 + 0.6 * g_mult), little_m2 * 2.1)
            bron_lbl = "Little & vloer_einde_dag (piek 9,2 m2)"
        elif it.id == "rij_afwerking":
            little_m2 = float(sub_m.loc["Afwerking", "Vloer_m2_little"])
            piek_m2 = little_m2 * afw_peak_factor
            bron_lbl = "Little & vloer_einde_dag (piek 21,2 m2)"
        elif it.id == "droogvak_lak":
            # 6u drogen (0,25 etmaal), piek om 23:00 was 23,0 m2
            little_m2 = avg_23.get("Droogvak lak", 8.5) * g_mult
            piek_m2 = peak_23.get("Droogvak lak", 23.0) * g_mult
            bron_lbl = "vloer_einde_dag (piek 23,0 m2)"
        elif it.id == "rij_meetbank":
            little_m2 = float(sub_m.loc["Meetbank", "Vloer_m2_little"])
            piek_m2 = max(peak_23.get("Rij meetbank", 8.0) * g_mult, little_m2 * 2.5)
            bron_lbl = "Little & vloer_einde_dag (piek 8,0 m2)"
        elif it.id == "l0_sorteren":
            # Plankmaat 200x20x26 -> diameter-sorteerbuffer voorkomt omstellen stap L0.3
            little_m2 = 12.0 * g_mult
            piek_m2 = 18.0 * g_mult
            bron_lbl = "L0 Ø-sorteerbuffer (plank 200×20×26)"
        else:  # verzendzone
            little_m2 = avg_23.get("Verzendzone (gereed product en verzending)", 27.3) * g_mult
            piek_m2 = peak_23.get("Verzendzone (gereed product en verzending)", 33.3) * g_mult
            bron_lbl = "vloer_einde_dag (piek 33,3 m2)"

        vul_piek_pct = (100.0 * piek_m2 / max(1.0, cap_m2))
        overloop_m2 = max(0.0, piek_m2 - cap_m2)
        past = piek_m2 <= cap_m2 + 0.05

        info = {
            "id": it.id,
            "Vak": it.naam,
            "Positie": f"({it.x:.0f}, {it.y:.0f})",
            "Afmeting_m": f"{it.w:.0f} × {it.h:.0f} m",
            "Vak_cap_m2": cap_m2,
            "Little_gem_m2": little_m2,
            "Piekdag_nodig_m2": piek_m2,
            "Piek_vulling_pct": vul_piek_pct,
            "Gangpad_overloop_m2": overloop_m2,
            "Past_op_drukke_dag": past,
            "Bron": bron_lbl,
        }
        vak_rows.append(info)
        vak_status_map[it.id] = info

    # 2. Bereken route van één partij (UIT -> IN) en heftruckritten / rollerbanen
    tp = ds.transport_params
    rb_max = tp.get("rollerbaan_max_m", 3.0)
    speed = tp.get("rijsnelheid_m_per_min", 60.0)
    load_unload = tp.get("laden_lossen_min", 2.0)
    search_min = tp.get("zoeken_min", 1.5)

    legs: List[Dict[str, object]] = []
    tot_partij_meters = 0.0
    heftruck_meters_per_pallet = 0.0
    heftruck_min_per_pallet_keten = 0.0
    n_rollerbanen = 0
    n_heftruck_stappen = 0

    has_l0 = all(k in item_map for k in ("l0_ontschorsen", "l0_sorteren", "l0_zagen_schuren", "l0_afwerking"))
    has_p2 = ("schuurstraat_2" in item_map and "lakstraat_2" in item_map)

    main_specs: List[Tuple[str, str, bool, str, float]] = []
    for s, d, rb in PARTIJ_FLOW_SEQUENCE[1:]:
        if has_p2 and (s, d) in (
            ("rij_afwerking", "schuurstraat"),
            ("schuurstraat", "lakstraat"),
            ("lakstraat", "droogvak_lak"),
        ):
            main_specs.append((s, d, rb, "Alle tafels (L3 · baan 1)", 0.5))
            if (s, d) == ("lakstraat", "droogvak_lak"):
                main_specs.extend(
                    [
                        ("rij_afwerking", "schuurstraat_2", True, "Alle tafels (L3 · baan 2 parallel)", 0.5),
                        ("schuurstraat_2", "lakstraat_2", True, "Alle tafels (L3 · baan 2 parallel)", 0.5),
                        ("lakstraat_2", "droogvak_lak", True, "Alle tafels (L3 · baan 2 parallel)", 0.5),
                    ]
                )
        else:
            lbl_base = "Alle tafels (L1–L4)" if has_l0 else "Alle tafels"
            main_specs.append((s, d, rb, lbl_base, 1.0))

    if has_l0:
        teak_w = _get_teak_share(ds)
        en_w = max(0.0, 1.0 - teak_w)
        flow_specs: List[Tuple[str, str, bool, str, float]] = [
            # Stroom 1: Teak stammen -> L0 Plankenzagerij -> L1 Houtopslag
            ("__dock_in_teak__", "l0_ontschorsen", True, "Teak (L0)", teak_w),
            ("l0_ontschorsen", "l0_sorteren", True, "Teak (L0)", teak_w),
            ("l0_sorteren", "l0_zagen_schuren", True, "Teak (L0)", teak_w),
            ("l0_zagen_schuren", "l0_afwerking", True, "Teak (L0)", teak_w),
            ("l0_afwerking", "houtopslag", False, "Teak (L0 → L1)", teak_w),
            # Stroom 2: Eiken & Noten planken rechtstreeks vanaf Laaddock naar L1 Houtopslag
            ("__dock_in_main__", "houtopslag", False, "Eiken/Noten (direct)", en_w),
        ] + main_specs
    else:
        flow_specs = [("__dock_in__", "houtopslag", False, "Alle tafels", 1.0)] + main_specs

    for src_id, dst_id, allow_rb, stream_lbl, stream_weight in flow_specs:
        if src_id == "__dock_in__":
            p_out = DOCK_IN_POINT
            src_naam = "Laaddock (hout in)"
        elif src_id == "__dock_in_teak__":
            ont = item_map["l0_ontschorsen"]
            p_out = (0.2, ont.y + ont.h / 2.0)
            src_naam = "Laaddock (Teak stammen)"
        elif src_id == "__dock_in_main__":
            ho = item_map["houtopslag"]
            p_out = (0.2, ho.y + ho.h / 2.0)
            src_naam = "Laaddock (Eiken & Noten)"
        else:
            _, p_out = get_in_out_points(item_map[src_id])
            src_naam = item_map[src_id].naam

        if dst_id == "__dock_out__":
            p_in = DOCK_OUT_POINT
            dst_naam = "Laaddock (vrachtwagen)"
        else:
            p_in, _ = get_in_out_points(item_map[dst_id])
            dst_naam = item_map[dst_id].naam

        path_x, path_y, lbl_xy, dist_m, arrow_hint = _build_leg_geometry(src_id, dst_id, p_out, p_in, item_map)
        is_rb = bool(allow_rb and dist_m <= rb_max + 1e-6)
        tot_partij_meters += dist_m * stream_weight

        if is_rb:
            middel = "Rollerbaan (<= 3 m)"
            rit_min = 1.0
            n_rollerbanen += 1
        else:
            middel = "Heftruck"
            # Heen (met pallet) + leeg terug = 2 * dist_m / 60 + laden/lossen (2,0) + zoeken (1,5)
            rit_min = load_unload + search_min + (2.0 * dist_m / max(1.0, speed))
            heftruck_meters_per_pallet += dist_m * stream_weight
            heftruck_min_per_pallet_keten += rit_min * stream_weight
            n_heftruck_stappen += stream_weight

        legs.append(
            {
                "src_id": src_id,
                "dst_id": dst_id,
                "Stroom": stream_lbl,
                "Gewicht": stream_weight,
                "Van": src_naam,
                "Naar": dst_naam,
                "p_out": p_out,
                "p_in": p_in,
                "path_x": path_x,
                "path_y": path_y,
                "label_xy": lbl_xy,
                "arrow_hint": arrow_hint,
                "Meters_UIT_naar_IN": dist_m,
                "Middel": middel,
                "Is_rollerbaan": is_rb,
                "Minuten_per_pallet": rit_min,
            }
        )

    # Totaal aantal pallets in referentiemaand (bij 1 + groei)
    partijen_mnd = tafels_mnd / max(1.0, params.avg_tafels_per_partij)
    pallets_mnd = partijen_mnd * params.avg_pallets_per_partij
    tot_heftruck_ritten_mnd = pallets_mnd * n_heftruck_stappen
    tot_heftruck_uren_mnd = (pallets_mnd * heftruck_min_per_pallet_keten) / 60.0
    beschikbare_heftruck_uren = workdays * tp.get("heftruck_uren_per_dag", 9.0) * tp.get("heftrucks", 1.0)
    heftruck_bezetting_pct = 100.0 * tot_heftruck_uren_mnd / max(1.0, beschikbare_heftruck_uren)

    def _leg_row(idx: int, lg: Dict[str, object]) -> Dict[str, object]:
        row = {
            "Stap": idx + 1,
            "Van (UIT)": lg["Van"],
            "Naar (IN)": lg["Naar"],
            "Afstand (m)": round(float(lg["Meters_UIT_naar_IN"]), 1),
            "Transportmiddel": lg["Middel"],
            "Tijd / pallet (min)": round(float(lg["Minuten_per_pallet"]), 2),
        }
        if has_l0 or has_p2:
            row["Stroom"] = str(lg["Stroom"])
        return row

    return {
        "warnings": warnings,
        "vak_df": pd.DataFrame(vak_rows),
        "vak_status_map": vak_status_map,
        "legs": legs,
        "legs_df": pd.DataFrame([_leg_row(idx, lg) for idx, lg in enumerate(legs)]),
        "tot_partij_meters": tot_partij_meters,
        "heftruck_meters_per_pallet": heftruck_meters_per_pallet,
        "n_rollerbanen": n_rollerbanen,
        "n_heftruck_stappen": n_heftruck_stappen,
        "pallets_mnd": pallets_mnd,
        "heftruck_ritten_mnd": tot_heftruck_ritten_mnd,
        "heftruck_uren_mnd": tot_heftruck_uren_mnd,
        "heftruck_beschikbaar_u": beschikbare_heftruck_uren,
        "heftruck_bezetting_pct": heftruck_bezetting_pct,
    }


def _esc(s: object) -> str:
    return html.escape(str(s), quote=True)


def build_floorplan_svg(
    items: List[FloorItem],
    spatial_eval: Dict[str, object],
    show_route: bool = True,
    show_sheet_split: bool = True,
    selected_item_id: Optional[str] = None,
) -> str:
    """Render interactieve SVG van Opzet 3 (88 x 33 m, 1 hokje = 1 m) met machines, IN/UIT, vakvulling en partijroute."""
    px = 14.0  # pixels per meter
    pad_l = 96.0   # ruimte links voor laaddock & vrachtwagens op terrein
    pad_r = 28.0
    pad_t = 34.0
    pad_b = 42.0

    svg_w = pad_l + HALL_W * px + pad_r
    svg_h = pad_t + HALL_H * px + pad_b

    def sx(xm: float) -> float:
        return pad_l + xm * px

    def sy(ym: float) -> float:
        # y=0 is ondermuur, y=33 is bovenmuur
        return pad_t + (HALL_H - ym) * px

    parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w:.0f} {svg_h:.0f}" '
        f'width="100%" height="100%" style="background:#FAF8F5; font-family:\'Plus Jakarta Sans\',Helvetica,Arial,sans-serif;">',
        "<defs>",
        '<marker id="arr-route" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">'
        '<path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#2B4C8C"/></marker>',
        '<marker id="arr-rb" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">'
        '<path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#0F766E"/></marker>',
        '<pattern id="office-hatch" width="8" height="8" patternTransform="rotate(45 0 0)" patternUnits="userSpaceOnUse">'
        '<line x1="0" y1="0" x2="0" y2="8" stroke="#64748B" stroke-width="1.6"/></pattern>',
        '<pattern id="l0-hatch" width="7" height="7" patternTransform="rotate(45 0 0)" patternUnits="userSpaceOnUse">'
        '<line x1="0" y1="0" x2="0" y2="7" stroke="#0F766E" stroke-width="1.6"/></pattern>',
        "</defs>",
    ]

    # Terrein links van laaddock (met 2 vrachtwagens zoals op werkblad_opzet3.pdf)
    parts.append(
        f'<rect x="10" y="{sy(HALL_H):.1f}" width="{pad_l - 10:.1f}" height="{HALL_H * px:.1f}" '
        f'fill="#EFECE6" stroke="#D5CFC4" stroke-width="1"/>'
    )
    parts.append(f'<text x="18" y="{sy(HALL_H) + 16:.1f}" font-size="10" fill="#64748B" font-weight="600">terrein</text>')
    for ty_bot, lbl in [(18.0, "vrachtwagen (in)"), (4.0, "vrachtwagen (uit)")]:
        parts.append(
            f'<rect x="22" y="{sy(ty_bot + 10.0):.1f}" width="54" height="{10.0 * px:.1f}" '
            f'fill="#FAF8F5" stroke="#64748B" stroke-width="1.1" stroke-dasharray="4,3"/>'
        )
        parts.append(
            f'<text x="49" y="{sy(ty_bot + 5.0) + 3:.1f}" font-size="8.5" fill="#475569" text-anchor="middle">{_esc(lbl)}</text>'
        )

    # Hal-achtergrond
    parts.append(
        f'<rect x="{sx(0):.1f}" y="{sy(HALL_H):.1f}" width="{HALL_W * px:.1f}" height="{HALL_H * px:.1f}" fill="#FFFFFF"/>'
    )

    # 1m raster + 5m hulplijnen + 10m maatvoering (exact als werkblad_opzet3.pdf)
    for xm in range(0, int(HALL_W) + 1):
        x_p = sx(float(xm))
        is_10 = xm % 10 == 0
        is_5 = xm % 5 == 0
        col = "#BAC4D6" if is_10 else ("#D4DCE8" if is_5 else "#EEF2F6")
        sw = 1.05 if is_10 else (0.75 if is_5 else 0.45)
        parts.append(f'<line x1="{x_p:.1f}" y1="{sy(HALL_H):.1f}" x2="{x_p:.1f}" y2="{sy(0):.1f}" stroke="{col}" stroke-width="{sw}"/>')
        if is_10 and 0 < xm <= 80:
            parts.append(f'<text x="{x_p:.1f}" y="{sy(0) + 14:.1f}" font-size="9.5" fill="#475569" text-anchor="middle" font-weight="600">{xm}</text>')

    for ym in range(0, int(HALL_H) + 1):
        y_p = sy(float(ym))
        is_10 = ym % 10 == 0
        is_5 = ym % 5 == 0
        col = "#BAC4D6" if is_10 else ("#D4DCE8" if is_5 else "#EEF2F6")
        sw = 1.05 if is_10 else (0.75 if is_5 else 0.45)
        parts.append(f'<line x1="{sx(0):.1f}" y1="{y_p:.1f}" x2="{sx(HALL_W):.1f}" y2="{y_p:.1f}" stroke="{col}" stroke-width="{sw}"/>')
        if is_10 and ym > 0:
            parts.append(f'<text x="{sx(0) - 8:.1f}" y="{y_p + 3:.1f}" font-size="9.5" fill="#475569" text-anchor="end" font-weight="600">{ym}</text>')

    # A3-vel splitslijn op x = 44 m (Vel 1 links, Vel 2 rechts)
    if show_sheet_split:
        parts.append(
            f'<line x1="{sx(SPLIT_X):.1f}" y1="{sy(HALL_H) - 10:.1f}" x2="{sx(SPLIT_X):.1f}" y2="{sy(0) + 22:.1f}" '
            f'stroke="#6D28D9" stroke-width="1.2" stroke-dasharray="5,4"/>'
        )
        parts.append(
            f'<text x="{sx(SPLIT_X) - 6:.1f}" y="{sy(HALL_H) - 10:.1f}" font-size="9" fill="#6D28D9" text-anchor="end" font-weight="600">Vel 1 (0–44 m)</text>'
            f'<text x="{sx(SPLIT_X) + 6:.1f}" y="{sy(HALL_H) - 10:.1f}" font-size="9" fill="#6D28D9" text-anchor="start" font-weight="600">Vel 2 (44–88 m)</text>'
        )

    # Vast Kantoor (10 x 10 m op x=40..50, y=23..33)
    ox, oy, ow, oh = OFFICE_RECT
    parts.append(
        f'<rect x="{sx(ox):.1f}" y="{sy(oy + oh):.1f}" width="{ow * px:.1f}" height="{oh * px:.1f}" '
        f'fill="#E2E8F0" stroke="#1E293B" stroke-width="1.8"/>'
        f'<rect x="{sx(ox):.1f}" y="{sy(oy + oh):.1f}" width="{ow * px:.1f}" height="{oh * px:.1f}" fill="url(#office-hatch)" opacity="0.45"/>'
        f'<rect x="{sx(ox + 1.5):.1f}" y="{sy(oy + 7.2):.1f}" width="{7.0 * px:.1f}" height="{4.4 * px:.1f}" rx="3" fill="#FFFFFF" opacity="0.93"/>'
        f'<text x="{sx(ox + 5.0):.1f}" y="{sy(oy + 5.7):.1f}" font-size="10" font-weight="800" fill="#1E293B" text-anchor="middle">KANTOOR</text>'
        f'<text x="{sx(ox + 5.0):.1f}" y="{sy(oy + 4.4):.1f}" font-size="8.5" font-weight="600" fill="#475569" text-anchor="middle">10 × 10 m (vast)</text>'
        f'<text x="{sx(ox + 5.0):.1f}" y="{sy(oy + 3.2):.1f}" font-size="8" fill="#64748B" text-anchor="middle">6–7 mensen</text>'
    )

    # Buitenmuur hal + blauwe Laaddock-balk (y=4..28)
    parts.append(
        f'<rect x="{sx(0):.1f}" y="{sy(HALL_H):.1f}" width="{HALL_W * px:.1f}" height="{HALL_H * px:.1f}" '
        f'fill="none" stroke="#0F172A" stroke-width="2.6"/>'
    )
    parts.append(
        f'<line x1="{sx(0):.1f}" y1="{sy(28.0):.1f}" x2="{sx(0):.1f}" y2="{sy(4.0):.1f}" stroke="#25167A" stroke-width="6.5"/>'
        f'<text x="{sx(1.3):.1f}" y="{sy(16.0):.1f}" font-size="9.5" font-weight="700" fill="#25167A" '
        f'transform="rotate(-90 {sx(1.3):.1f} {sy(16.0):.1f})" text-anchor="middle">LAADDOCK · hout lossen &amp; tafels laden</text>'
    )

    # 1. Teken eerst alle wachtrij- & opslagvakken (met live vullingskleur!)
    vak_status = spatial_eval.get("vak_status_map", {})
    for it in items:
        if it.kind != "vak":
            continue
        vst = vak_status.get(it.id, {})
        vul = float(vst.get("Piek_vulling_pct", 50.0))
        piek_m2 = float(vst.get("Piekdag_nodig_m2", 0.0))
        cap_m2 = it.w * it.h

        if vul > 100.0:
            fill_c, strk_c, badge_c = "#FEE2E2", "#B91C1C", "#B91C1C"
        elif vul >= 85.0:
            fill_c, strk_c, badge_c = "#FEF3C7", "#B45309", "#B45309"
        else:
            fill_c, strk_c, badge_c = "#EFF6FF", "#2B4C8C", "#1E40AF"

        is_sel = it.id == selected_item_id
        sw = 2.8 if is_sel else 1.4
        rx_p, ry_p = sx(it.x), sy(it.y + it.h)
        rw_p, rh_p = it.w * px, it.h * px

        parts.append(
            f'<rect x="{rx_p:.1f}" y="{ry_p:.1f}" width="{rw_p:.1f}" height="{rh_p:.1f}" rx="3" '
            f'fill="{fill_c}" stroke="{strk_c}" stroke-width="{sw}" stroke-dasharray="5,2"/>'
        )
        if it.id.startswith("l0_"):
            parts.append(
                f'<rect x="{rx_p:.1f}" y="{ry_p:.1f}" width="{rw_p:.1f}" height="{rh_p:.1f}" rx="3" '
                f'fill="url(#l0-hatch)" opacity="0.28"/>'
            )
        # Vullingsbalk onderin het vak
        fill_ratio = min(1.0, vul / 100.0)
        parts.append(
            f'<rect x="{rx_p + 2:.1f}" y="{ry_p + rh_p - 6:.1f}" width="{max(0.0, (rw_p - 4) * fill_ratio):.1f}" height="4" '
            f'fill="{badge_c}" opacity="0.55"/>'
        )
        cx_p = rx_p + rw_p / 2.0
        cy_p = ry_p + rh_p / 2.0
        short_nm = it.naam.replace(" (24/7)", "")
        parts.append(
            f'<text x="{cx_p:.1f}" y="{cy_p - 4:.1f}" font-size="8.8" font-weight="700" fill="#0F172A" text-anchor="middle">{_esc(short_nm)}</text>'
            f'<text x="{cx_p:.1f}" y="{cy_p + 7:.1f}" font-size="8.0" font-weight="600" fill="{badge_c}" text-anchor="middle">'
            f'{piek_m2:.1f}/{cap_m2:.0f} m² ({vul:.0f}%)</text>'
        )

    # 2. Teken het verplichte 6 m vrije laadspoor vóór de ketel + alle 8 machines met IN en UIT
    for it in items:
        if it.kind != "machine":
            continue
        spec = MACHINE_SPECS[it.id]
        if it.id == "ketel":
            lx, ly, lw, lh = get_ketel_laadspoor_rect(it)
            parts.append(
                f'<rect x="{sx(lx):.1f}" y="{sy(ly + lh):.1f}" width="{lw * px:.1f}" height="{lh * px:.1f}" '
                f'fill="#EEF2FF" stroke="#4338CA" stroke-width="1.2" stroke-dasharray="4,3"/>'
                f'<text x="{sx(lx + lw / 2):.1f}" y="{sy(ly + lh / 2) + 3:.1f}" font-size="8" font-weight="600" '
                f'fill="#3730A3" text-anchor="middle">laadspoor 6 m vrij</text>'
            )

        is_sel = it.id == selected_item_id
        rx_p, ry_p = sx(it.x), sy(it.y + it.h)
        rw_p, rh_p = it.w * px, it.h * px
        parts.append(
            f'<rect x="{rx_p:.1f}" y="{ry_p:.1f}" width="{rw_p:.1f}" height="{rh_p:.1f}" rx="2" '
            f'fill="{spec["kleur"]}" stroke="{("#1E40AF" if is_sel else spec["rand"])}" stroke-width="{3.0 if is_sel else 1.8}"/>'
        )
        if it.id.startswith("l0_"):
            parts.append(
                f'<rect x="{rx_p:.1f}" y="{ry_p:.1f}" width="{rw_p:.1f}" height="{rh_p:.1f}" rx="2" '
                f'fill="url(#l0-hatch)" opacity="0.32"/>'
            )
        cx_p, cy_p = rx_p + rw_p / 2.0, ry_p + rh_p / 2.0
        parts.append(
            f'<text x="{cx_p:.1f}" y="{cy_p - 2:.1f}" font-size="9.2" font-weight="800" fill="#1C242B" text-anchor="middle">{_esc(it.naam)}</text>'
            f'<text x="{cx_p:.1f}" y="{cy_p + 9:.1f}" font-size="7.8" fill="#475569" text-anchor="middle">{it.w:.0f} × {it.h:.0f} m</text>'
        )

        # Teken duidelijke IN- en UIT-badges op de machine-randen
        p_in, p_out = get_in_out_points(it)
        if bool(spec["single_door"]):
            # Gele deurbalk voor Ketel & Droogkamer (IN én UIT)
            dx_p, dy_p = sx(p_in[0]), sy(p_in[1])
            parts.append(
                f'<circle cx="{dx_p:.1f}" cy="{dy_p:.1f}" r="6.5" fill="#FACC15" stroke="#854D0E" stroke-width="1.4"/>'
                f'<text x="{dx_p:.1f}" y="{dy_p + 2.5:.1f}" font-size="6.5" font-weight="800" fill="#1E293B" text-anchor="middle">I/O</text>'
            )
        else:
            ix_p, iy_p = sx(p_in[0]), sy(p_in[1])
            ox_p, oy_p = sx(p_out[0]), sy(p_out[1])
            parts.append(
                f'<circle cx="{ix_p:.1f}" cy="{iy_p:.1f}" r="6.2" fill="#DBEAFE" stroke="#1E40AF" stroke-width="1.3"/>'
                f'<text x="{ix_p:.1f}" y="{iy_p + 2.4:.1f}" font-size="6.4" font-weight="800" fill="#1E3A8A" text-anchor="middle">IN</text>'
                f'<circle cx="{ox_p:.1f}" cy="{oy_p:.1f}" r="6.2" fill="#FCE7F3" stroke="#9D174D" stroke-width="1.3"/>'
                f'<text x="{ox_p:.1f}" y="{oy_p + 2.4:.1f}" font-size="6.0" font-weight="800" fill="#831843" text-anchor="middle">UIT</text>'
            )

    # 3. Teken route van één partij (orthogonale L-lijnen met afstandslabels in meters)
    if show_route:
        for lg in spatial_eval.get("legs", []):
            x1, y1 = lg["p_out"]
            x2, y2 = lg["p_in"]
            dist_m = float(lg["Meters_UIT_naar_IN"])
            if dist_m < 0.2:
                continue
            is_rb = bool(lg["Is_rollerbaan"])
            stroom = str(lg.get("Stroom", ""))
            if stroom == "Eiken/Noten (direct)":
                col = "#D97706"
                dash = ""
                marker = "url(#arr-route)"
                sw = 2.2
            elif stroom.startswith("Teak"):
                col = "#0F766E"
                dash = "" if is_rb else 'stroke-dasharray="5,3"'
                marker = "url(#arr-rb)"
                sw = 2.5 if is_rb else 1.85
            else:
                col = "#0F766E" if is_rb else "#2B4C8C"
                dash = "" if is_rb else 'stroke-dasharray="4,3"'
                marker = "url(#arr-rb)" if is_rb else "url(#arr-route)"
                sw = 2.6 if is_rb else 1.55

            px_pts = lg.get("path_x", [x1, x2, x2])
            py_pts = lg.get("path_y", [y1, y1, y2])
            poly_pts = " ".join(f"{sx(px_i):.1f},{sy(py_i):.1f}" for px_i, py_i in zip(px_pts, py_pts))
            parts.append(
                f'<polyline points="{poly_pts}" '
                f'fill="none" stroke="{col}" stroke-width="{sw}" {dash} marker-end="{marker}" opacity="0.88"/>'
            )
            if stroom == "Eiken/Noten (direct)":
                lbl_txt = f"Eiken/Noten {dist_m:.0f}m"
            elif stroom == "Teak (L0 → L1)":
                lbl_txt = f"L0.4→L1 {dist_m:.0f}m"
            elif stroom == "Teak (L0)" and str(lg.get("src_id", "")) == "__dock_in_teak__":
                lbl_txt = "Teak"
            else:
                lbl_txt = f"RB {dist_m:.0f}m" if is_rb else f"{dist_m:.0f}m"
            lx_m, ly_m = lg.get("label_xy", ((x1 + x2) / 2.0, (y1 + y2) / 2.0))
            lx_p, ly_p = sx(lx_m), sy(ly_m)
            box_w = max(28, len(lbl_txt) * 5.2 + 8)
            parts.append(
                f'<rect x="{lx_p - box_w / 2:.1f}" y="{ly_p - 7:.1f}" width="{box_w:.1f}" height="12" rx="3" fill="#FFFFFF" stroke="{col}" stroke-width="0.8" opacity="0.94"/>'
                f'<text x="{lx_p:.1f}" y="{ly_p + 2:.1f}" font-size="7.3" font-weight="700" fill="{col}" text-anchor="middle">{_esc(lbl_txt)}</text>'
            )

    # Titel & schaalbalk onderin
    tot_m = float(spatial_eval.get("tot_partij_meters", 0.0))
    n_rb = int(spatial_eval.get("n_rollerbanen", 0))
    parts.append(
        f'<text x="{sx(0):.1f}" y="{svg_h - 10:.1f}" font-size="10" fill="#334155" font-weight="600">'
        f'Opzet 3 · Groep 19 · Hal 88 × 33 m = 2.904 m² (1 hokje = 1 m) · Partijroute: {tot_m:.0f} m totaal · '
        f'{n_rb} rollerbanen (≤ 3 m) actief</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


def build_floorplan_plotly(
    items: List[FloorItem],
    spatial_eval: Dict[str, object],
    show_route: bool = True,
    show_sheet_split: bool = True,
    selected_item_id: Optional[str] = None,
):
    """Interactieve klikbare Plotly-plattegrond (88 x 33 m, 1 hokje = 1 m).

    Elke machine en elk wachtrijvak heeft klikbare selectiepunten (`customdata = item.id`),
    zodat klikken op een onderdeel in de tekening direct de dropdown 'Kies machine of wachtrijvak' bijwerkt.
    """
    import plotly.graph_objects as go

    fig = go.Figure()

    # 1. 1m / 5m / 10m raster (lichte vormen)
    for xm in range(0, int(HALL_W) + 1):
        is_10 = xm % 10 == 0
        is_5 = xm % 5 == 0
        if is_10 or is_5:
            fig.add_shape(
                type="line",
                x0=xm,
                y0=0,
                x1=xm,
                y1=HALL_H,
                line=dict(color="#CBD5E1" if is_10 else "#E2E8F0", width=1.1 if is_10 else 0.7),
                layer="below",
            )
    for ym in range(0, int(HALL_H) + 1):
        is_10 = ym % 10 == 0
        is_5 = ym % 5 == 0
        if is_10 or is_5:
            fig.add_shape(
                type="line",
                x0=0,
                y0=ym,
                x1=HALL_W,
                y1=ym,
                line=dict(color="#CBD5E1" if is_10 else "#E2E8F0", width=1.1 if is_10 else 0.7),
                layer="below",
            )

    # Buitenmuren hal + Laaddock links + Kantoor (vast)
    fig.add_shape(
        type="rect",
        x0=0,
        y0=0,
        x1=HALL_W,
        y1=HALL_H,
        line=dict(color="#0F172A", width=2.4),
        fillcolor="rgba(255,255,255,0.92)",
        layer="below",
    )
    fig.add_shape(
        type="line",
        x0=0,
        y0=4.0,
        x1=0,
        y1=28.0,
        line=dict(color="#25167A", width=6.0),
    )
    fig.add_annotation(
        x=-1.6,
        y=16.0,
        text="<b>LAADDOCK</b>",
        textangle=-90,
        showarrow=False,
        font=dict(size=10, color="#25167A"),
    )

    ox, oy, ow, oh = OFFICE_RECT
    fig.add_shape(
        type="rect",
        x0=ox,
        y0=oy,
        x1=ox + ow,
        y1=oy + oh,
        line=dict(color="#1E293B", width=1.8),
        fillcolor="#E2E8F0",
    )
    fig.add_annotation(
        x=ox + ow / 2.0,
        y=oy + oh / 2.0,
        text="<b>KANTOOR</b><br>10×10 m (vast)",
        showarrow=False,
        font=dict(size=9.5, color="#1E293B"),
    )

    if show_sheet_split:
        fig.add_shape(
            type="line",
            x0=SPLIT_X,
            y0=-0.6,
            x1=SPLIT_X,
            y1=HALL_H + 0.6,
            line=dict(color="#6D28D9", width=1.3, dash="dash"),
        )
        fig.add_annotation(
            x=SPLIT_X,
            y=HALL_H + 1.0,
            text="Vel 1 (0–44 m) | Vel 2 (44–88 m)",
            showarrow=False,
            font=dict(size=9.5, color="#6D28D9"),
        )

    # 2. Wachtrij- & opslagvakken
    vak_status = spatial_eval.get("vak_status_map", {})
    click_x: List[float] = []
    click_y: List[float] = []
    click_ids: List[str] = []
    click_hover: List[str] = []

    def _add_hit_points(it: FloorItem, hover_txt: str) -> None:
        # Plaats klikpunten op een fijn raster binnen het object zodat elke klik raak is
        nx = max(1, min(4, int(round(it.w / 3.2))))
        ny = max(1, min(3, int(round(it.h / 2.8))))
        for ix in range(nx):
            for iy in range(ny):
                px_c = it.x + it.w * (ix + 0.5) / nx
                py_c = it.y + it.h * (iy + 0.5) / ny
                click_x.append(px_c)
                click_y.append(py_c)
                click_ids.append(it.id)
                click_hover.append(hover_txt)

    for it in items:
        if it.kind != "vak":
            continue
        vst = vak_status.get(it.id, {})
        vul = float(vst.get("Piek_vulling_pct", 50.0))
        piek_m2 = float(vst.get("Piekdag_nodig_m2", 0.0))
        cap_m2 = it.w * it.h
        if vul > 100.0:
            fill_c, strk_c, badge_c = "#FEE2E2", "#B91C1C", "#B91C1C"
        elif vul >= 85.0:
            fill_c, strk_c, badge_c = "#FEF3C7", "#B45309", "#B45309"
        else:
            fill_c, strk_c, badge_c = "#EFF6FF", "#2B4C8C", "#1E40AF"

        is_sel = it.id == selected_item_id
        fig.add_shape(
            type="rect",
            x0=it.x,
            y0=it.y,
            x1=it.x + it.w,
            y1=it.y + it.h,
            line=dict(color="#1E40AF" if is_sel else strk_c, width=3.0 if is_sel else 1.4, dash="solid" if is_sel else "dot"),
            fillcolor=fill_c,
        )
        if it.id.startswith("l0_"):
            # Diagonale arcering voor nieuwe L0 Plankenzagerij stap
            hx, hy = [], []
            step = 1.6
            d = 0.0
            while d < it.w + it.h:
                x_s = it.x + max(0.0, d - it.h)
                y_s = it.y + min(it.h, d)
                x_e = it.x + min(it.w, d)
                y_e = it.y + max(0.0, d - it.w)
                hx.extend([x_s, x_e, None])
                hy.extend([y_s, y_e, None])
                d += step
            fig.add_trace(
                go.Scatter(
                    x=hx,
                    y=hy,
                    mode="lines",
                    line=dict(color="#0F766E", width=1.0),
                    opacity=0.35,
                    hoverinfo="skip",
                    showlegend=False,
                )
            )
        short_nm = it.naam.replace(" (24/7)", "")
        fig.add_annotation(
            x=it.x + it.w / 2.0,
            y=it.y + it.h / 2.0,
            text=f"<b>{short_nm}</b><br><span style='color:{badge_c}'>{piek_m2:.1f}/{cap_m2:.0f} m² ({vul:.0f}%)</span>",
            showarrow=False,
            font=dict(size=9.2, color="#0F172A"),
        )
        _add_hit_points(
            it,
            f"<b>[Vak] {it.naam}</b><br>Positie: ({it.x:.0f}, {it.y:.0f}) · Maat: {it.w:.0f}×{it.h:.0f} m ({cap_m2:.0f} m²)"
            f"<br>Piekdag: {piek_m2:.1f} m² ({vul:.0f}%)<br><i>Klik om te selecteren</i>",
        )

    # 3. Ketel-laadspoor + alle 8 machines op ware grootte
    in_pts_x, in_pts_y, in_txt = [], [], []
    out_pts_x, out_pts_y, out_txt = [], [], []
    for it in items:
        if it.kind != "machine":
            continue
        spec = MACHINE_SPECS[it.id]
        if it.id == "ketel":
            lx, ly, lw, lh = get_ketel_laadspoor_rect(it)
            fig.add_shape(
                type="rect",
                x0=lx,
                y0=ly,
                x1=lx + lw,
                y1=ly + lh,
                line=dict(color="#4338CA", width=1.2, dash="dot"),
                fillcolor="#EEF2FF",
            )
            fig.add_annotation(
                x=lx + lw / 2.0,
                y=ly + lh / 2.0,
                text="laadspoor<br>6 m vrij",
                showarrow=False,
                font=dict(size=8.2, color="#3730A3"),
            )

        is_sel = it.id == selected_item_id
        fig.add_shape(
            type="rect",
            x0=it.x,
            y0=it.y,
            x1=it.x + it.w,
            y1=it.y + it.h,
            line=dict(color="#1E40AF" if is_sel else str(spec["rand"]), width=3.2 if is_sel else 1.8),
            fillcolor=str(spec["kleur"]),
        )
        if it.id.startswith("l0_"):
            hx, hy = [], []
            step = 1.6
            d = 0.0
            while d < it.w + it.h:
                x_s = it.x + max(0.0, d - it.h)
                y_s = it.y + min(it.h, d)
                x_e = it.x + min(it.w, d)
                y_e = it.y + max(0.0, d - it.w)
                hx.extend([x_s, x_e, None])
                hy.extend([y_s, y_e, None])
                d += step
            fig.add_trace(
                go.Scatter(
                    x=hx,
                    y=hy,
                    mode="lines",
                    line=dict(color="#0F766E", width=1.05),
                    opacity=0.38,
                    hoverinfo="skip",
                    showlegend=False,
                )
            )
        fig.add_annotation(
            x=it.x + it.w / 2.0,
            y=it.y + it.h / 2.0,
            text=f"<b>{it.naam}</b><br>{it.w:.0f}×{it.h:.0f} m",
            showarrow=False,
            font=dict(size=9.4, color="#1C242B"),
        )
        _add_hit_points(
            it,
            f"<b>[Machine] {it.naam}</b><br>Positie: ({it.x:.0f}, {it.y:.0f}) · Maat: {it.w:.0f}×{it.h:.0f} m"
            f"<br>Richting: {ORIENTATION_LABELS.get(it.orient, it.orient)}<br><i>Klik om te selecteren</i>",
        )

        p_in, p_out = get_in_out_points(it)
        if bool(spec["single_door"]):
            in_pts_x.append(p_in[0])
            in_pts_y.append(p_in[1])
            in_txt.append("I/O")
        else:
            in_pts_x.append(p_in[0])
            in_pts_y.append(p_in[1])
            in_txt.append("IN")
            out_pts_x.append(p_out[0])
            out_pts_y.append(p_out[1])
            out_txt.append("UIT")

    if in_pts_x:
        fig.add_trace(
            go.Scatter(
                x=in_pts_x,
                y=in_pts_y,
                mode="markers+text",
                text=in_txt,
                textposition="middle center",
                textfont=dict(size=7.5, color="#1E3A8A"),
                marker=dict(size=16, color="#DBEAFE", line=dict(width=1.2, color="#1E40AF")),
                hoverinfo="skip",
                showlegend=False,
            )
        )
    if out_pts_x:
        fig.add_trace(
            go.Scatter(
                x=out_pts_x,
                y=out_pts_y,
                mode="markers+text",
                text=out_txt,
                textposition="middle center",
                textfont=dict(size=7.0, color="#831843"),
                marker=dict(size=16, color="#FCE7F3", line=dict(width=1.2, color="#9D174D")),
                hoverinfo="skip",
                showlegend=False,
            )
        )

    # 4. Route van één partij (UIT -> IN)
    if show_route:
        for lg in spatial_eval.get("legs", []):
            x1, y1 = lg["p_out"]
            x2, y2 = lg["p_in"]
            dist_m = float(lg["Meters_UIT_naar_IN"])
            if dist_m < 0.2:
                continue
            is_rb = bool(lg["Is_rollerbaan"])
            stroom = str(lg.get("Stroom", ""))
            if stroom == "Eiken/Noten (direct)":
                col = "#D97706"
                line_w = 2.4
                line_dash = "solid"
            elif stroom.startswith("Teak"):
                col = "#0F766E"
                line_w = 2.6 if is_rb else 2.1
                line_dash = "solid" if is_rb else "dash"
            else:
                col = "#0F766E" if is_rb else "#2B4C8C"
                line_w = 2.6 if is_rb else 1.5
                line_dash = "solid" if is_rb else "dot"

            px_pts = lg.get("path_x", [x1, x2, x2])
            py_pts = lg.get("path_y", [y1, y1, y2])
            fig.add_trace(
                go.Scatter(
                    x=px_pts,
                    y=py_pts,
                    mode="lines",
                    line=dict(color=col, width=line_w, dash=line_dash),
                    hoverinfo="skip",
                    showlegend=False,
                )
            )
            arrow_hint = lg.get("arrow_hint")
            if arrow_hint:
                ax, ay, achar = arrow_hint
                fig.add_annotation(
                    x=ax,
                    y=ay,
                    text=f"<b>{achar}</b>",
                    showarrow=False,
                    font=dict(size=11, color=col),
                )
            if stroom == "Eiken/Noten (direct)":
                lbl_txt = f"Eiken/Noten {dist_m:.0f}m"
            elif stroom == "Teak (L0 → L1)":
                lbl_txt = f"Teak L0.4 → L1 ({dist_m:.0f}m)"
            elif stroom == "Teak (L0)" and str(lg.get("src_id", "")) == "__dock_in_teak__":
                lbl_txt = "Teak"
            else:
                lbl_txt = f"RB {dist_m:.0f}m" if is_rb else f"{dist_m:.0f}m"
            lx_m, ly_m = lg.get("label_xy", ((x1 + x2) / 2.0, (y1 + y2) / 2.0))
            fig.add_annotation(
                x=lx_m,
                y=ly_m,
                text=f"<b>{lbl_txt}</b>",
                showarrow=False,
                bgcolor="rgba(255,255,255,0.92)",
                bordercolor=col,
                borderwidth=0.8,
                font=dict(size=8.2, color=col),
            )

    # 5. Klikbare selectie-laag (bovenop alle vormen zodat klikken op elke machine/vak werkt)
    fig.add_trace(
        go.Scatter(
            x=click_x,
            y=click_y,
            mode="markers",
            marker=dict(size=26, color="rgba(30, 64, 175, 0.01)"),
            customdata=click_ids,
            text=click_hover,
            hovertemplate="%{text}<extra></extra>",
            showlegend=False,
        )
    )

    tot_m = float(spatial_eval.get("tot_partij_meters", 0.0))
    n_rb = int(spatial_eval.get("n_rollerbanen", 0))
    fig.update_layout(
        title=dict(
            text=f"<b>Opzet 3 · Hal 88 × 33 m (1 hokje = 1 m)</b> · Partijroute: {tot_m:.0f} m · {n_rb} rollerbanen (≤ 3 m)",
            x=0.0,
            font=dict(size=13, color="#1C242B"),
        ),
        height=515,
        margin=dict(l=34, r=14, t=42, b=34),
        plot_bgcolor="#FAF8F5",
        paper_bgcolor="#FFFFFF",
        clickmode="event+select",
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor="#DDD6CC", font=dict(size=11.5, color="#1C242B")),
    )
    fig.update_xaxes(
        range=[-3.5, HALL_W + 1.0],
        dtick=10,
        showgrid=False,
        zeroline=False,
        ticksuffix=" m",
        tickfont=dict(size=10.5, color="#475569"),
    )
    fig.update_yaxes(
        range=[-1.2, HALL_H + 2.0],
        dtick=10,
        scaleanchor="x",
        scaleratio=1,
        showgrid=False,
        zeroline=False,
        ticksuffix=" m",
        tickfont=dict(size=10.5, color="#475569"),
    )
    return fig
