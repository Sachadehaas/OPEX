"""Pure-Python loader voor orderlijsten_per_fabriek.xlsx (sheets F1 t/m F8)."""

from __future__ import annotations

import os
import xml.etree.ElementTree as ET
import zipfile
from typing import Dict, List

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_DIR = os.path.dirname(_BASE_DIR)
_WEEK_DIR = os.path.dirname(_PROJECT_DIR)

CANDIDATE_XLSX_PATHS = [
    os.path.join(_WEEK_DIR, "Opdracht", "orderlijsten_per_fabriek.xlsx"),
    os.path.join(_WEEK_DIR, "orderlijsten_per_fabriek.xlsx"),
    os.path.join(_PROJECT_DIR, "orderlijsten_per_fabriek.xlsx"),
]


def resolve_xlsx_path(xlsx_path: str | None = None) -> str:
    if xlsx_path and os.path.exists(xlsx_path):
        return xlsx_path
    for candidate in CANDIDATE_XLSX_PATHS:
        if os.path.exists(candidate):
            return candidate
    return CANDIDATE_XLSX_PATHS[0]

_NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def _col_index(cell_ref: str) -> int:
    col = 0
    for ch in cell_ref:
        if ch.isalpha():
            col = col * 26 + (ord(ch.upper()) - ord("A") + 1)
        else:
            break
    return max(0, col - 1)


def _read_shared_strings(z: zipfile.ZipFile) -> List[str]:
    if "xl/sharedStrings.xml" not in z.namelist():
        return []
    root = ET.fromstring(z.read("xl/sharedStrings.xml"))
    out: List[str] = []
    for si in root.findall("s:si", _NS):
        out.append("".join(t.text or "" for t in si.findall(".//s:t", _NS)))
    return out


def _read_row_cells(row: ET.Element, shared: List[str]) -> List[str]:
    cells: Dict[int, str] = {}
    max_idx = -1
    for idx_fallback, c in enumerate(row.findall("s:c", _NS)):
        ref = c.attrib.get("r", "")
        col_idx = _col_index(ref) if ref else idx_fallback
        max_idx = max(max_idx, col_idx)
        t = c.attrib.get("t")
        if t == "inlineStr":
            val = "".join(x.text or "" for x in c.findall(".//s:t", _NS))
        else:
            v = c.find("s:v", _NS)
            if v is None or v.text is None:
                val = ""
            elif t == "s":
                val = shared[int(v.text)]
            else:
                val = v.text
        cells[col_idx] = val
    if max_idx < 0:
        return []
    return [cells.get(i, "") for i in range(max_idx + 1)]


def _to_int(val: str, default: int = 0) -> int:
    try:
        return int(float(val))
    except (TypeError, ValueError):
        return default


def load_all_orders(xlsx_path: str | None = None) -> Dict[str, List[Dict[str, object]]]:
    """Laad alle orders per fabriek (F1 t/m F8) uit orderlijsten_per_fabriek.xlsx."""
    resolved = resolve_xlsx_path(xlsx_path)
    factories: Dict[str, List[Dict[str, object]]] = {}
    with zipfile.ZipFile(resolved) as z:
        shared = _read_shared_strings(z)
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        rel_map = {el.attrib["Id"]: el.attrib["Target"].lstrip("/") for el in rels}

        for sheet in wb.findall(".//s:sheet", _NS):
            name = sheet.attrib.get("name", "")
            if not (name.startswith("F") and name[1:].isdigit()):
                continue
            rid = sheet.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
            target = rel_map[rid]
            if not target.startswith("xl/"):
                target = "xl/" + target
            ws = ET.fromstring(z.read(target))
            rows = ws.findall(".//s:row", _NS)

            header_idx = None
            for i, r in enumerate(rows[:10]):
                vals = _read_row_cells(r, shared)
                if vals and vals[0] == "Ronde":
                    header_idx = i
                    break
            if header_idx is None:
                continue

            orders: List[Dict[str, object]] = []
            for r in rows[header_idx + 1 :]:
                vals = _read_row_cells(r, shared)
                if len(vals) < 10 or not vals[1]:
                    continue
                orders.append(
                    {
                        "fabriek": name,
                        "ronde": _to_int(vals[0]),
                        "order": vals[1].strip(),
                        "afgeven": _to_int(vals[2]),
                        "klant": vals[3].strip(),
                        "tafel": vals[4].strip(),
                        "kleur": vals[5].strip(),
                        "aantal": _to_int(vals[6]),
                        "spoed": vals[7].strip().lower() == "ja",
                        "uiterlijk": _to_int(vals[8]),
                        "waarde": _to_int(vals[9]),
                    }
                )
            factories[name] = orders
    return factories
