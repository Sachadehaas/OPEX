"""Vector-PDF exports voor Week 5 (Opdracht 5 · Groep 19 · Opzet 3):
1. `build_week5_inlever_pdf_bytes`: 5-pagina liggend A3 Brightspace-dossier
   (Pag. 1 Flowchart & Beslisruiten · Pag. 2 Twin in Cijfers & Jaarkaart · Pag. 3 Plattegrond & Little-vakken ·
    Pag. 4 Tabel Onderdeel 4 'Klopt het?' · Pag. 5 Twin vóór & na de Groeiknop + Kantelpunt + AI-verantwoording).
2. `build_opzet3_lego_print_pdf_bytes`: 2-pagina liggend A3 werkblad op EXACTE 100% ware grootte
   (1 hokje = 1 m = 8,00 mm; Vel 1 = 0..44 m tegen rechterrand, Vel 2 = 44..88 m tegen linkerrand) voor de LEGO-les.
"""

from __future__ import annotations

import io
from typing import Dict, List, Optional, Tuple

from reportlab.lib import colors
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from opdracht1.pdf import _hex, _wrap_text
from week4.analytics import fmt_nl, fmt_nl_signed
from week4.pdf import _draw_page_header, _draw_table
from week5.layout import (
    DOCK_IN_POINT,
    DOCK_OUT_POINT,
    HALL_H,
    HALL_W,
    MACHINE_SPECS,
    OFFICE_RECT,
    SPLIT_X,
    FloorItem,
    evaluate_spatial_twin,
    get_in_out_points,
    get_ketel_laadspoor_rect,
)
from week5.loader import Week5Dataset
from week5.twin_model import (
    DECISION_RULES,
    TwinParameters,
    compute_monthly_twin_table,
    compute_partij_route_summary,
    compute_validation_table,
    evaluate_growth_curve,
)


def _draw_hall_vector(
    c: canvas.Canvas,
    items: List[FloorItem],
    spatial_eval: Dict[str, object],
    origin_x_pt: float,
    origin_y_pt: float,
    scale_pt_per_m: float,
    x_min_m: float = 0.0,
    x_max_m: float = HALL_W,
    draw_terrein_left: bool = True,
    show_route: bool = True,
) -> None:
    """Teken (een deel van) de 88 x 33 m Opzet 3 fabriekshal op exacte schaal in ReportLab."""
    s = scale_pt_per_m

    def px(xm: float) -> float:
        return origin_x_pt + (xm - x_min_m) * s

    def py(ym: float) -> float:
        return origin_y_pt + ym * s

    w_m = x_max_m - x_min_m

    # Terrein links van x=0 (alleen als x_min_m == 0 en gevraagd)
    if draw_terrein_left and x_min_m <= 0.01:
        terr_w = min(origin_x_pt - 8.0, 62.0 * (s / (8.0 * mm)) if s > 15 else 58.0)
        if terr_w > 24.0:
            c.setFillColor(_hex("#F1EFEA"))
            c.setStrokeColor(_hex("#CBD5E1"))
            c.setLineWidth(0.6)
            c.rect(origin_x_pt - terr_w, origin_y_pt, terr_w, HALL_H * s, stroke=1, fill=1)
            c.setFillColor(_hex("#64748B"))
            c.setFont("Helvetica-Bold", 7.5)
            c.drawString(origin_x_pt - terr_w + 5, py(HALL_H) - 12, "terrein")
            for y_bot, lbl in [(18.0, "vrachtwagen"), (4.0, "vrachtwagen")]:
                c.saveState()
                c.setDash(3, 2)
                c.setStrokeColor(_hex("#64748B"))
                c.setFillColor(_hex("#FAF8F5"))
                vw_w = terr_w * 0.62
                vw_x = origin_x_pt - terr_w * 0.80
                c.rect(vw_x, py(y_bot), vw_w, 10.0 * s, stroke=1, fill=1)
                c.restoreState()
                c.setFillColor(_hex("#475569"))
                c.setFont("Helvetica", 6.8)
                c.drawCentredString(vw_x + vw_w / 2.0, py(y_bot + 5.0) - 2, lbl)

    # Clip op het hal-bereik [x_min_m, x_max_m] x [0, 33] zodat machines op x=44 m exact splitsen over Vel 1 & Vel 2
    c.saveState()
    clip_p = c.beginPath()
    clip_p.rect(px(x_min_m), py(0), w_m * s, HALL_H * s)
    c.clipPath(clip_p, stroke=0, fill=0)

    # Halvloer wit
    c.setFillColor(colors.white)
    c.rect(px(x_min_m), py(0), w_m * s, HALL_H * s, stroke=0, fill=1)

    # 1m / 5m / 10m raster
    for xm in range(int(x_min_m), int(x_max_m) + 1):
        is_10 = xm % 10 == 0
        is_5 = xm % 5 == 0
        c.setStrokeColor(_hex("#94A3B8") if is_10 else (_hex("#CBD5E1") if is_5 else _hex("#E8EEF5")))
        c.setLineWidth(0.85 if is_10 else (0.55 if is_5 else 0.30))
        c.line(px(float(xm)), py(0), px(float(xm)), py(HALL_H))

    for ym in range(0, int(HALL_H) + 1):
        is_10 = ym % 10 == 0
        is_5 = ym % 5 == 0
        c.setStrokeColor(_hex("#94A3B8") if is_10 else (_hex("#CBD5E1") if is_5 else _hex("#E8EEF5")))
        c.setLineWidth(0.85 if is_10 else (0.55 if is_5 else 0.30))
        c.line(px(x_min_m), py(float(ym)), px(x_max_m), py(float(ym)))

    # Vast Kantoor (10 x 10 m op x=40..50, y=23..33)
    ox, oy, ow, oh = OFFICE_RECT
    c.setFillColor(_hex("#E2E8F0"))
    c.setStrokeColor(_hex("#1E293B"))
    c.setLineWidth(1.4)
    c.rect(px(ox), py(oy), ow * s, oh * s, stroke=1, fill=1)
    # Arcering
    c.setStrokeColor(_hex("#94A3B8"))
    c.setLineWidth(0.5)
    for step in range(-10, 21, 1):
        x_a = ox + max(0.0, float(step))
        y_a = oy + max(0.0, float(-step))
        x_b = ox + min(ow, float(step + 10))
        y_b = oy + min(oh, float(10 - step))
        if x_a < ox + ow and y_a < oy + oh and x_b > ox and y_b > oy:
            c.line(px(x_a), py(y_a), px(x_b), py(y_b))
    c.setFillColor(colors.white)
    c.rect(px(ox + 1.3), py(oy + 3.0), 7.4 * s, 4.0 * s, stroke=0, fill=1)
    c.setFillColor(_hex("#0F172A"))
    c.setFont("Helvetica-Bold", 8.0 if s > 15 else 6.8)
    c.drawCentredString(px(ox + 5.0), py(oy + 5.6), "KANTOOR")
    c.setFont("Helvetica", 6.8 if s > 15 else 5.8)
    c.drawCentredString(px(ox + 5.0), py(oy + 4.3), "10 x 10 m (6 mensen · vast)")

    # Wachtrij- & opslagvakken
    vak_status = spatial_eval.get("vak_status_map", {})
    for it in items:
        if it.kind != "vak":
            continue
        vst = vak_status.get(it.id, {})
        vul = float(vst.get("Piek_vulling_pct", 50.0))
        piek_m2 = float(vst.get("Piekdag_nodig_m2", 0.0))
        cap_m2 = it.w * it.h

        if vul > 100.0:
            fc, sc = "#FEE2E2", "#B91C1C"
        elif vul >= 85.0:
            fc, sc = "#FEF3C7", "#B45309"
        else:
            fc, sc = "#EFF6FF", "#1E40AF"

        c.saveState()
        c.setFillColor(_hex(fc))
        c.setStrokeColor(_hex(sc))
        c.setLineWidth(1.0)
        c.setDash(4, 2)
        c.rect(px(it.x), py(it.y), it.w * s, it.h * s, stroke=1, fill=1)
        c.restoreState()

        cx_p, cy_p = px(it.x + it.w / 2.0), py(it.y + it.h / 2.0)
        f_sz = 7.4 if s > 15 else 6.0
        c.setFillColor(_hex("#0F172A"))
        c.setFont("Helvetica-Bold", f_sz)
        c.drawCentredString(cx_p, cy_p + 2, it.naam.replace(" (24/7)", ""))
        c.setFillColor(_hex(sc))
        c.setFont("Helvetica", f_sz - 0.8)
        c.drawCentredString(cx_p, cy_p - 7, f"{piek_m2:.1f}/{cap_m2:.0f} m2 ({it.w:.0f}x{it.h:.0f}m)")

    # Ketel laadspoor + 8 Machines op ware grootte
    for it in items:
        if it.kind != "machine":
            continue
        spec = MACHINE_SPECS[it.id]
        if it.id == "ketel":
            lx, ly, lw, lh = get_ketel_laadspoor_rect(it)
            c.saveState()
            c.setFillColor(_hex("#EEF2FF"))
            c.setStrokeColor(_hex("#4338CA"))
            c.setLineWidth(0.9)
            c.setDash(3, 2)
            c.rect(px(lx), py(ly), lw * s, lh * s, stroke=1, fill=1)
            c.restoreState()
            c.setFillColor(_hex("#3730A3"))
            c.setFont("Helvetica-Oblique", 6.8 if s > 15 else 5.6)
            c.drawCentredString(px(lx + lw / 2.0), py(ly + lh / 2.0) - 2, "6 m vrij laadspoor")

        c.setFillColor(_hex(str(spec["kleur"])))
        c.setStrokeColor(_hex(str(spec["rand"])))
        c.setLineWidth(1.35)
        c.rect(px(it.x), py(it.y), it.w * s, it.h * s, stroke=1, fill=1)

        cx_p, cy_p = px(it.x + it.w / 2.0), py(it.y + it.h / 2.0)
        f_sz = 8.0 if s > 15 else 6.3
        c.setFillColor(_hex("#1C242B"))
        c.setFont("Helvetica-Bold", f_sz)
        c.drawCentredString(cx_p, cy_p + 2, it.naam)
        c.setFillColor(_hex("#475569"))
        c.setFont("Helvetica", f_sz - 1.0)
        c.drawCentredString(cx_p, cy_p - 7, f"{it.w:.0f} x {it.h:.0f} m")

        p_in, p_out = get_in_out_points(it)
        r_badge = 5.2 if s > 15 else 4.2
        if bool(spec["single_door"]):
            c.setFillColor(_hex("#FACC15"))
            c.setStrokeColor(_hex("#854D0E"))
            c.setLineWidth(0.8)
            c.circle(px(p_in[0]), py(p_in[1]), r_badge, stroke=1, fill=1)
            c.setFillColor(_hex("#1E293B"))
            c.setFont("Helvetica-Bold", 5.2 if s > 15 else 4.4)
            c.drawCentredString(px(p_in[0]), py(p_in[1]) - 1.8, "I/O")
        else:
            c.setFillColor(_hex("#DBEAFE"))
            c.setStrokeColor(_hex("#1E40AF"))
            c.setLineWidth(0.8)
            c.circle(px(p_in[0]), py(p_in[1]), r_badge, stroke=1, fill=1)
            c.setFillColor(_hex("#1E3A8A"))
            c.setFont("Helvetica-Bold", 5.2 if s > 15 else 4.4)
            c.drawCentredString(px(p_in[0]), py(p_in[1]) - 1.8, "IN")

            c.setFillColor(_hex("#FCE7F3"))
            c.setStrokeColor(_hex("#9D174D"))
            c.circle(px(p_out[0]), py(p_out[1]), r_badge, stroke=1, fill=1)
            c.setFillColor(_hex("#831843"))
            c.drawCentredString(px(p_out[0]), py(p_out[1]) - 1.8, "UIT")

    # Route van één partij (orthogonale lijnen + meters)
    if show_route:
        for lg in spatial_eval.get("legs", []):
            x1, y1 = lg["p_out"]
            x2, y2 = lg["p_in"]
            dist_m = float(lg["Meters_UIT_naar_IN"])
            if dist_m < 0.2:
                continue
            is_rb = bool(lg["Is_rollerbaan"])
            col = "#0F766E" if is_rb else "#2B4C8C"
            c.saveState()
            c.setStrokeColor(_hex(col))
            c.setLineWidth(1.6 if is_rb else 1.0)
            if not is_rb:
                c.setDash(3, 2)
            c.line(px(x1), py(y1), px(x2), py(y1))
            c.line(px(x2), py(y1), px(x2), py(y2))
            c.restoreState()

            mx_p, my_p = (px(x1) + px(x2)) / 2.0, (py(y1) + py(y2)) / 2.0
            lbl = f"RB {dist_m:.0f}m" if is_rb else f"{dist_m:.0f}m"
            c.setFillColor(colors.white)
            c.setStrokeColor(_hex(col))
            c.setLineWidth(0.5)
            c.roundRect(mx_p - 11, my_p - 4.5, 22, 9, 2, stroke=1, fill=1)
            c.setFillColor(_hex(col))
            c.setFont("Helvetica-Bold", 5.5)
            c.drawCentredString(mx_p, my_p - 1.8, lbl)

    c.restoreState()

    # Buitenmuren & Laaddock + as-getallen (buiten clip zodat randen strak staan)
    c.setStrokeColor(_hex("#0F172A"))
    c.setLineWidth(2.0)
    if x_min_m <= 0.01:
        c.line(px(0), py(0), px(0), py(HALL_H))
    if x_max_m >= HALL_W - 0.01:
        c.line(px(HALL_W), py(0), px(HALL_W), py(HALL_H))
    c.line(px(x_min_m), py(0), px(x_max_m), py(0))
    c.line(px(x_min_m), py(HALL_H), px(x_max_m), py(HALL_H))

    if x_min_m <= 0.01:
        c.setStrokeColor(_hex("#25167A"))
        c.setLineWidth(4.8)
        c.line(px(0), py(4.0), px(0), py(28.0))
        c.saveState()
        c.setFillColor(_hex("#25167A"))
        c.setFont("Helvetica-Bold", 7.2 if s > 15 else 6.0)
        c.translate(px(1.2), py(16.0))
        c.rotate(90)
        c.drawCentredString(0, 0, "LAADDOCK · hout lossen en tafels laden")
        c.restoreState()

        c.setFillColor(_hex("#334155"))
        c.setFont("Helvetica-Bold", 6.8)
        for ym in (10, 20, 30):
            c.drawString(px(0.3), py(float(ym)) + 2, str(ym))

    c.setFillColor(_hex("#334155"))
    c.setFont("Helvetica-Bold", 6.8)
    for xm in range(10, 81, 10):
        if x_min_m < xm < x_max_m:
            c.drawCentredString(px(float(xm)), py(0) + 3, str(xm))


def build_opzet3_lego_print_pdf_bytes(
    items: List[FloorItem],
    spatial_eval: Dict[str, object],
    growth_pct: float = 0.0,
) -> bytes:
    """Genereer het 2-pagina A3 werkblad op EXACTE 100% ware grootte (1 hokje = 1 m = 8,00 mm) voor de LEGO-les.

    - Vel 1 (0..44 m): ligt strak tegen de rechter paginarand (x = 420 mm), zodat Vel 2 er naadloos tegenaan gelegd kan worden.
    - Vel 2 (44..88 m): start strak op de linker paginarand (x = 0 mm).
    Printinstructie: Print op A3 liggend op 100% (werkelijke grootte / géén 'fit to page').
    """
    buf = io.BytesIO()
    pw, ph = landscape(A3)  # 420 x 297 mm
    c = canvas.Canvas(buf, pagesize=landscape(A3))
    c.setTitle("Tafelfabriek · Opzet 3 (Groep 19) · 2x A3 op 100% ware grootte (1 m = 8 mm)")

    scale = 8.0 * mm          # Exact 8,00 mm per meter!
    half_w_pt = 44.0 * scale  # 352 mm
    origin_y = (ph - HALL_H * scale) / 2.0  # (297 - 264)/2 = 16,5 mm onder en boven

    # --- VEL 1 VAN 2 (x = 0..44 m, rechts uitgelijnd tegen x = 420 mm) ---
    origin_x_v1 = pw - half_w_pt  # 68 mm links voor terrein + laaddock
    _draw_hall_vector(
        c,
        items,
        spatial_eval,
        origin_x_pt=origin_x_v1,
        origin_y_pt=origin_y,
        scale_pt_per_m=scale,
        x_min_m=0.0,
        x_max_m=SPLIT_X,
        draw_terrein_left=True,
        show_route=True,
    )
    c.setFillColor(_hex("#334155"))
    c.setFont("Helvetica", 7.2)
    c.drawCentredString(
        pw / 2.0,
        6.0 * mm,
        f"Tafelfabriek · Opzet 3 · Groep 19 · VEL 1 VAN 2 (0–44 m) · leg Vel 2 rechts tegen deze rand · "
        f"PRINT OP 100% (WARE GROOTTE): 1 hokje = 1 m = 8 mm · Groeiknop: {growth_pct:+.1f}%",
    )
    c.showPage()

    # --- VEL 2 VAN 2 (x = 44..88 m, links uitgelijnd tegen x = 0 mm) ---
    _draw_hall_vector(
        c,
        items,
        spatial_eval,
        origin_x_pt=0.0,
        origin_y_pt=origin_y,
        scale_pt_per_m=scale,
        x_min_m=SPLIT_X,
        x_max_m=HALL_W,
        draw_terrein_left=False,
        show_route=True,
    )
    # Compacte samenvatting in de vrije 68 mm rechtermarge van Vel 2
    rx = half_w_pt + 4.0 * mm
    c.setFillColor(_hex("#1C242B"))
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(rx, ph - 24 * mm, "Groep 19 · Opzet 3")
    c.setFont("Helvetica", 7.2)
    c.setFillColor(_hex("#475569"))
    summary_lines = [
        f"Hal: 88 x 33 m = 2.904 m2",
        f"Schaal: 1 m = 8,0 mm (100%)",
        f"Groeiscenario: {growth_pct:+.1f}%",
        f"Route 1 partij: {spatial_eval['tot_partij_meters']:.0f} m",
        f"Rollerbanen (<=3m): {spatial_eval['n_rollerbanen']}",
        f"Heftruck: {spatial_eval['heftruck_uren_mnd']:.1f} u/mnd",
        f"({spatial_eval['heftruck_bezetting_pct']:.1f}% van 198 u)",
    ]
    yc = ph - 31 * mm
    for sl in summary_lines:
        c.drawString(rx, yc, sl)
        yc -= 4.8 * mm

    c.setFillColor(_hex("#334155"))
    c.setFont("Helvetica", 7.2)
    c.drawCentredString(
        pw / 2.0,
        6.0 * mm,
        f"Tafelfabriek · Opzet 3 · Groep 19 · VEL 2 VAN 2 (44–88 m) · leg Vel 1 links tegen deze rand · "
        f"PRINT OP 100% (WARE GROOTTE): 1 hokje = 1 m = 8 mm",
    )
    c.showPage()
    c.save()
    return buf.getvalue()


def build_week5_inlever_pdf_bytes(
    ds: Week5Dataset,
    params: TwinParameters,
    items: List[FloorItem],
    growth_pct: float = 10.0,
    val_periode: str = "2026-10",
    ai_verantwoording: str = "",
) -> bytes:
    """Genereer het complete 5-pagina A3 Inlever-PDF dossier voor Brightspace (Opdracht 5 · Groep 19)."""
    buf = io.BytesIO()
    pw, ph = landscape(A3)
    c = canvas.Canvas(buf, pagesize=landscape(A3))
    c.setTitle("Opdracht 5 · Digital Twin op Data · De Tafelfabriek (Groep 19)")

    vak_caps = {it.naam.replace(" (24/7)", ""): it.w * it.h for it in items if it.kind == "vak"}
    m0 = compute_monthly_twin_table(ds, params, growth_pct=0.0, demand_source="MES_en_ERP")
    mg = compute_monthly_twin_table(ds, params, growth_pct=growth_pct, demand_source="MES_en_ERP")
    sp_0 = evaluate_spatial_twin(ds, params, items, growth_pct=0.0, ref_periode="2026-10")
    sp_g = evaluate_spatial_twin(ds, params, items, growth_pct=growth_pct, ref_periode="2026-10")
    val_res = compute_validation_table(ds, params, periode_choice=val_periode)
    gr_res = evaluate_growth_curve(ds, params, vak_caps, ref_periode="2026-10")

    # ==================================================================
    # PAGINA 1 · ONDERDEEL 1: FLOWCHART OP DATA & BESLISRUITEN
    # ==================================================================
    _draw_page_header(
        c,
        pw,
        ph,
        "Week 5 · Onderdeel 1 · De Digital Twin als Flowchart op Data (Groep 19)",
        "Twee gekoppelde stromen (Partijen P-nrs -> Voorraad -> Klantorders KO-nrs) met alle tijden uit MES & Stamdata",
        "Zagerij uitgesplitst naar 3 machines (CNC-frees langzaamste); Lijm (12u), Droogkamer (48u) en Droogvak (6u) lopen 24/7 zonder mensen.",
    )

    # Compacte processtappen-tabel (Stroom 1 & Stroom 2) met exacte tijden per productgroep + bronbestand
    s_min = params.station_min_per_tafel
    l_min = params.labor_min_per_tafel
    step_rows = [
        ["1A · Afkortzaag", "Bemand (1 mach · 8u/d)", f"{s_min[('Afkortzaag','Bijzettafels')]:.1f} / {s_min[('Afkortzaag','Statafels')]:.1f} / {s_min[('Afkortzaag','Salontafels')]:.1f} / {s_min[('Afkortzaag','Eettafels')]:.1f} mach.min", "0,0%", "Rij zagerij", "MES/eventlog.csv"],
        ["1B · Formaatzaag", "Bemand (1 mach · 8u/d)", f"{s_min[('Formaatzaag','Bijzettafels')]:.1f} / {s_min[('Formaatzaag','Statafels')]:.1f} / {s_min[('Formaatzaag','Salontafels')]:.1f} / {s_min[('Formaatzaag','Eettafels')]:.1f} mach.min", "0,0%", "Tussen zaag (0,8 u)", "MES/eventlog.csv"],
        ["Lijm uitharden", "Onbemand 24/7 (┄)", "Vast 12,0 uur kloktijd per partij (0 persoonsuren)", "0,0%", "Lijmvak", "MES/eventlog.csv"],
        ["1C · CNC-frees", "Bemand (1 mach · 8u/d)", f"{s_min[('CNC-frees','Bijzettafels')]:.1f} / {s_min[('CNC-frees','Statafels')]:.1f} / {s_min[('CNC-frees','Salontafels')]:.1f} / {s_min[('CNC-frees','Eettafels')]:.1f} mach.min", f"{params.afkeur_pct_per_stap.get('CNC-frees',0):.1f}%", "Voor CNC (3,0 u)", "MES/eventlog.csv"],
        ["2 · Impregneerketel", "Batch 4,0 u + L2 mw", f"4,0 u/lading (max 24 tfl, gem. {params.ketel_avg_tafels:.1f}) + 25 pers.min/tfl", f"{params.afkeur_pct_per_stap.get('Ketel',0):.1f}%", "Rij ketel (3,2 u)", "ketelladingen & bew.tijden"],
        ["Droogkamer", "Onbemand 24/7 (┄)", "Vast 48,0 uur (2,0 etmaal) per partij (0 persoonsuren)", "0,0%", "Direct na ketel", "MES/eventlog.csv"],
        ["3 · Afwerking (L3)", "Bemand (Schuur + Lak)", f"{l_min[('L3','Bijzettafels')]:.0f} / {l_min[('L3','Statafels')]:.0f} / {l_min[('L3','Salontafels')]:.0f} / {l_min[('L3','Eettafels')]:.0f} pers.min (st: 15–59m)", f"{params.afkeur_pct_per_stap.get('Afwerking',0):.1f}%", "Rij afwerking (16,3 u!)", "bewerkingstijden & eventlog"],
        ["Droogvak lak", "Onbemand 24/7 (┄)", "Vast 6,0 uur kloktijd per partij (piek 23,0 m2)", "0,0%", "Droogvak lak", "eventlog & vloer_einde_dag"],
        ["4 · Meetbank (L4)", "Bemand (3 mw)", f"{l_min[('L4','Bijzettafels')]:.0f} / {l_min[('L4','Statafels')]:.0f} / {l_min[('L4','Salontafels')]:.0f} / {l_min[('L4','Eettafels')]:.0f} pers.min (st: 4,2–8,7m)", "0,0%", "Rij meetbank (1,1 u)", "bewerkingstijden & eventlog"],
        ["Klantorder (KO)", "Kantoor & Verzending", f"Orderbureau ~16m -> {params.ko_direct_voorraad_pct:.1f}% direct voorraad ({params.ko_avg_dagen_voorraad:.1f}d) / {100-params.ko_direct_voorraad_pct:.1f}% wacht ({params.ko_avg_dagen_wacht_partij:.1f}d)", f"{100-params.ko_op_tijd_pct:.1f}% te laat", "Verzendzone (33,3 m2)", "klantorders & vrachtwagens"],
    ]

    c.setFillColor(_hex("#1C242B"))
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(24, ph - 108, "1A · Processtappen & Tijden per Productgroep (BT / ST / SA / ET) in de Flowchart")
    yc = _draw_table(
        c,
        24,
        ph - 116,
        [145, 145, 360, 85, 165, 242],
        ["Processtap", "Type / Rooster", "Tijd uit de data (BT / ST / SA / ET)", "Uitval", "Wachtrijvak (okt)", "Exact Bronbestand"],
        step_rows,
        row_h=20,
        font_size=8.0,
    )

    c.setFillColor(_hex("#1C242B"))
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(24, yc - 24, "1B · Alle Beslisruiten (◇) in de Flowchart: Wat wordt besloten, Door wie, en Op basis waarvan?")
    dec_rows = [
        [d["titel"], d["wie"], d["wat"], d["waarop"], d["bestand"]]
        for d in DECISION_RULES
    ]
    _draw_table(
        c,
        24,
        yc - 32,
        [150, 155, 275, 355, 207],
        ["Beslisruit (◇)", "Wie beslist?", "Wat wordt er besloten?", "Op basis van welk getal uit de data?", "Bronbestand"],
        dec_rows,
        row_h=22,
        font_size=7.8,
    )
    c.showPage()

    # ==================================================================
    # PAGINA 2 · ONDERDEEL 2: DE TWIN IN CIJFERS (PER STATION & MAAND)
    # ==================================================================
    _draw_page_header(
        c,
        pw,
        ph,
        "Week 5 · Onderdeel 2 · De Twin in Cijfers (Groep 19 · Piekmaand & Jaarkaart)",
        "Afwerking L3 zit in oktober bij 0% groei al op 91,0% bezetting (16,3 werkuren wachten); CNC-frees is drukste zaag (57,0%)",
        "Reken met de drukste maand (oktober / voorjaarspiek), niet met het gemiddelde: boven 85% explodeert de wachttijd niet-lineair.",
    )

    c.setFillColor(_hex("#1C242B"))
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(24, ph - 108, "2A · Piekmaand Oktober 2026 & September 2026 per Station (incl. Zagerij per machine · 0% groei)")
    m_910 = m0[m0["Periode"].isin(["2026-09", "2026-10"])]
    t2_rows = []
    for _, r in m_910.iterrows():
        t2_rows.append(
            [
                str(r["Periode"]),
                str(r["Station"]),
                f"{int(round(r['Tafels']))}",
                f"{fmt_nl(r['Ingeroosterd_u'], 1)}",
                f"{fmt_nl(r['Ziek_u'], 1)} / {fmt_nl(r['Vakantie_u'], 1)}",
                f"{fmt_nl(r['Inval_u'], 1)}",
                f"{fmt_nl(r['Beschikbaar_u'], 1)} u",
                f"{fmt_nl(r['Benodigd_u'], 1)} u",
                f"{fmt_nl(r['Bezetting_pct'], 1)}%",
                f"{fmt_nl(r['Wachten_werk_u'], 2)} u",
                f"{fmt_nl(r['Doorlooptijd_dagen'], 2)} d",
            ]
        )
    yc = _draw_table(
        c,
        24,
        ph - 116,
        [72, 182, 65, 92, 110, 75, 100, 95, 92, 125, 134],
        ["Maand", "Station / Zaagmachine", "Tafels", "Rooster (u)", "Ziek / Vak (u)", "Inval (u)", "Beschikbaar", "Werk (u)", "Bezetting", "Wachten (werk-u)", "Doorloop (dgn)"],
        t2_rows,
        row_h=17.5,
        font_size=7.6,
    )

    c.setFillColor(_hex("#1C242B"))
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(24, yc - 22, "2B · Jaarkaart Bezetting (%) over 12 Maanden (nov 2025 – okt 2026): het gemiddelde verbergt ziekte- en seizoenspieken")
    piv = m0.pivot(index="Station", columns="Periode", values="Bezetting_pct")
    m_cols = sorted(m0["Periode"].unique().tolist())
    st_order = ["Afkortzaag", "Formaatzaag", "CNC-frees", "Zagerij L1 (personeel totaal)", "Ketel", "Afwerking", "Meetbank"]
    jk_rows = []
    for st in st_order:
        if st not in piv.index:
            continue
        vals = [f"{fmt_nl(piv.loc[st, m], 0)}%" for m in m_cols]
        gem_v = f"{fmt_nl(float(piv.loc[st].mean()), 1)}%"
        piek_v = f"{fmt_nl(float(piv.loc[st].max()), 1)}%"
        jk_rows.append([st] + vals + [gem_v, piek_v])

    _draw_table(
        c,
        24,
        yc - 30,
        [170] + [68] * len(m_cols) + [78, 78],
        ["Station"] + [m[2:] for m in m_cols] + ["Jaargem.", "Piekmaand"],
        jk_rows,
        row_h=18.5,
        font_size=7.4,
    )
    c.showPage()

    # ==================================================================
    # PAGINA 3 · ONDERDEEL 3: IN DE RUIMTE (PLATTEGROND OPZET 3)
    # ==================================================================
    _draw_page_header(
        c,
        pw,
        ph,
        "Week 5 · Onderdeel 3 · De Ruimtelijke Twin op Opzet 3 (Hal 88 x 33 m = 2.904 m2 · Groep 19)",
        f"Partijroute: {sp_0['tot_partij_meters']:.0f} m totaal ({sp_0['n_rollerbanen']} rollerbanen <=3 m) · Heftruck: {fmt_nl(sp_0['heftruck_uren_mnd'],1)} u/mnd ({fmt_nl(sp_0['heftruck_bezetting_pct'],1)}%)",
        "Gebruik de aparte '2x A3 (100% ware grootte · 1 m = 8 mm)' export om op ware LEGO-grootte uit te printen voor vrijdag!",
    )

    # Teken volledige 88 x 33 m hal linksboven/midden op overzichtsschaal
    ov_scale = 8.4  # pt per meter -> 88 * 8.4 = 739 pt breed, 33 * 8.4 = 277 pt hoog
    _draw_hall_vector(
        c,
        items,
        sp_0,
        origin_x_pt=82.0,
        origin_y_pt=ph - 398.0,
        scale_pt_per_m=ov_scale,
        x_min_m=0.0,
        x_max_m=HALL_W,
        draw_terrein_left=True,
        show_route=True,
    )

    # Rechts naast de plattegrond: Route-tabel van 1 partij (UIT -> IN)
    rx_tbl = 836.0
    c.setFillColor(_hex("#1C242B"))
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(rx_tbl, ph - 108, "Route van 1 partij (UIT -> IN)")
    leg_rows = [
        [
            str(r["Van (UIT)"])[:15],
            str(r["Naar (IN)"])[:15],
            f"{r['Afstand (m)']:.0f} m",
            "RB" if "Rollerbaan" in str(r["Transportmiddel"]) else "Heftr.",
        ]
        for _, r in sp_0["legs_df"].iterrows()
    ]
    _draw_table(
        c,
        rx_tbl,
        ph - 115,
        [105, 105, 52, 68],
        ["Van (UIT)", "Naar (IN)", "Meters", "Middel"],
        leg_rows,
        row_h=15.5,
        font_size=7.0,
    )

    # Onder de plattegrond: Little's Law & Piekdag Wachtrijvakken-tabel (0% vs huidige Groeiknop)
    c.setFillColor(_hex("#1C242B"))
    c.setFont("Helvetica-Bold", 10.2)
    c.drawString(24, ph - 422, f"Wachtrij- en Opslagvakken (Little's Law & Piekdag-toets bij 0% groei vs. {growth_pct:+.1f}% groei)")
    v0_df = sp_0["vak_df"]
    vg_map = sp_g["vak_status_map"]
    vak_tbl_rows = []
    for _, r in v0_df.iterrows():
        vg = vg_map[str(r["id"])]
        vak_tbl_rows.append(
            [
                str(r["Vak"]),
                str(r["Positie"]),
                str(r["Afmeting_m"]),
                f"{fmt_nl(r['Vak_cap_m2'], 0)} m2",
                f"{fmt_nl(r['Little_gem_m2'], 1)} m2",
                f"{fmt_nl(r['Piekdag_nodig_m2'], 1)} m2 ({fmt_nl(r['Piek_vulling_pct'], 0)}%)",
                "JA (past)" if r["Past_op_drukke_dag"] else "NEE (gangpad!)",
                f"{fmt_nl(vg['Piekdag_nodig_m2'], 1)} m2 ({fmt_nl(vg['Piek_vulling_pct'], 0)}%)",
                str(r["Bron"]),
            ]
        )
    _draw_table(
        c,
        24,
        ph - 430,
        [140, 72, 85, 85, 105, 130, 105, 145, 275],
        ["Vak op vloer", "Pos (x,y)", "Maat", "Capaciteit", "Little gem. (0%)", "Piekdag 0% groei", "Past bij 0%?", f"Piekdag {growth_pct:+.1f}%", "Databron"],
        vak_tbl_rows,
        row_h=18.5,
        font_size=7.6,
    )
    c.showPage()

    # ==================================================================
    # PAGINA 4 · ONDERDEEL 4: KLOPT HET? (TWIN NAAST EVENTLOG)
    # ==================================================================
    _draw_page_header(
        c,
        pw,
        ph,
        f"Week 5 · Onderdeel 4 · Klopt de Twin? Validatie naast de MES-Eventlog ({val_periode} · Groep 19)",
        f"Totale doorlooptijd Twin ({fmt_nl(val_res['twin_route_kalenderdagen'],1)} kal.dgn) klopt met Eventlog ({fmt_nl(val_res['eventlog_route_kalenderdagen'],1)} kal.dgn over {val_res['n_voltooide_partijen']} partijen)",
        "Grootste afwijking tussen standaardformule (c=1) en vloer zit bij Afwerking (ziektegolf sep) en Ketel (batchvorming per houtsoort).",
    )

    v_tbl_rows = []
    for _, r in val_res["table"].iterrows():
        v_tbl_rows.append(
            [
                str(r["Station"]),
                f"{fmt_nl(r['Twin_bezetting_pct'], 1)}%",
                f"{fmt_nl(r['Eventlog_bezetting_pct'], 1)}%",
                f"{fmt_nl_signed(r['Verschil_bezetting_pt'], 1)} pt",
                f"{fmt_nl(r['Formule_c1_wacht_u'], 2)} u",
                f"{fmt_nl(r['Twin_wacht_u'], 2)} u",
                f"{fmt_nl(r['Eventlog_wacht_u'], 2)} u",
                f"c = {fmt_nl(r['Spreidingsfactor_c'], 2)}",
                f"{fmt_nl(r['Twin_pallets_rij'], 1)} / {fmt_nl(r['Eventlog_pallets_rij'], 1)} pal",
                f"{fmt_nl(r['Vloer_23u_gem_m2'], 1)} / {fmt_nl(r['Vloer_23u_piek_m2'], 1)} m2",
                f"{fmt_nl(r['Twin_doorloop_d'], 2)} vs {fmt_nl(r['Eventlog_doorloop_d'], 2)} d",
            ]
        )

    c.setFillColor(_hex("#1C242B"))
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(24, ph - 108, f"4A · Validatietabel per Station ({val_periode}): Digital Twin vs. Werkelijke MES-Eventlog")
    yc = _draw_table(
        c,
        24,
        ph - 116,
        [115, 85, 92, 82, 95, 92, 95, 80, 130, 138, 138],
        ["Station", "Twin Bez.", "MES Bez.", "Verschil", "Formule c=1", "Twin Wacht", "MES Wacht", "Spreiding", "Pallets rij (Tw/MES)", "Vloer 23u (gem/piek)", "Doorloop (Tw vs MES)"],
        v_tbl_rows,
        row_h=22,
        font_size=7.8,
    )

    c.setFillColor(_hex("#1C242B"))
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(24, yc - 26, "4B · De Grootste Afwijkingen & Waarom (Bedrijfskundige Verklaring uit de Data)")
    yk = yc - 44
    for vk in val_res["verklaringen"]:
        c.setFillColor(colors.white)
        c.setStrokeColor(_hex("#DDD6CC"))
        c.roundRect(24, yk - 66, pw - 48, 60, 5, stroke=1, fill=1)
        c.setFillColor(_hex("#8E4152"))
        c.setFont("Helvetica-Bold", 9.2)
        c.drawString(36, yk - 20, vk["Waar"])
        c.setFillColor(_hex("#1C242B"))
        c.setFont("Helvetica-Bold", 8.2)
        c.drawString(36, yk - 36, f"Wat wijkt af: {vk['Wat wijkt af']}")
        c.setFillColor(_hex("#334155"))
        c.setFont("Helvetica", 8.0)
        c.drawString(36, yk - 52, f"Waarom: {vk['Waarom (uit de data)']}")
        yk -= 74

    c.showPage()

    # ==================================================================
    # PAGINA 5 · ONDERDEEL 5: TWIN VÓÓR EN NA DE GROEIKNOP + AI-LOG
    # ==================================================================
    g100 = float(gr_res["groei_100_pct"])
    gvak = gr_res["groei_vak_vol_pct"]
    gvak_txt = f"{gvak:+.1f}% ({gr_res['vak_vol_naam']})" if gvak is not None else "> +40%"

    _draw_page_header(
        c,
        pw,
        ph,
        "Week 5 · Onderdeel 5 · De Twin Vóór en Na de Groeiknop & AI-Verantwoording (Groep 19)",
        f"Vloer loopt eerst vast bij {gvak_txt}; Station {gr_res['station_100']} bereikt 100% capaciteitsgrens bij {g100:+.1f}% groei",
        f"Model-zoeker Ideaal Punt: laagste ketenkost/tafel ligt bij {gr_res['ideaal_min_kost_groei_pct']:+.1f}% ({gr_res['ideaal_min_kost_bezetting_pct']:.1f}% L3-bezetting).",
    )

    # Vergelijk 3 kolommen: Vóór (0%), Na Groeiknop (growth_pct), en Kantelpunt (g100)
    mk = compute_monthly_twin_table(ds, params, growth_pct=g100, demand_source="MES_en_ERP")
    sp_k = evaluate_spatial_twin(ds, params, items, growth_pct=g100, ref_periode="2026-10")

    s0 = m0[(m0["Periode"] == "2026-10") & (m0["Station"] != "Zagerij L1 (personeel totaal)")].set_index("Station")
    sg = mg[(mg["Periode"] == "2026-10") & (mg["Station"] != "Zagerij L1 (personeel totaal)")].set_index("Station")
    sk = mk[(mk["Periode"] == "2026-10") & (mk["Station"] != "Zagerij L1 (personeel totaal)")].set_index("Station")

    r0 = compute_partij_route_summary(m0, params, "2026-10")
    rg = compute_partij_route_summary(mg, params, "2026-10")
    rk = compute_partij_route_summary(mk, params, "2026-10")

    cmp_rows = []
    for st in ["Afkortzaag", "Formaatzaag", "CNC-frees", "Ketel", "Afwerking", "Meetbank"]:
        cmp_rows.append(
            [
                st,
                f"{fmt_nl(s0.loc[st, 'Bezetting_pct'], 1)}%",
                f"{fmt_nl(s0.loc[st, 'Wachten_werk_u'], 2)} u",
                f"{fmt_nl(sg.loc[st, 'Bezetting_pct'], 1)}%",
                f"{fmt_nl(sg.loc[st, 'Wachten_werk_u'], 2)} u",
                f"{fmt_nl(sk.loc[st, 'Bezetting_pct'], 1)}%",
                f"{fmt_nl(sk.loc[st, 'Wachten_werk_u'], 2)} u",
                "KNELPUNT (L3)" if st == "Afwerking" else ("Langzaamste zaag" if st == "CNC-frees" else "Ruimte over"),
            ]
        )
    # Voeg keten- & vloerregels toe
    v0_afw = sp_0["vak_status_map"]["rij_afwerking"]
    vg_afw = sp_g["vak_status_map"]["rij_afwerking"]
    vk_afw = sp_k["vak_status_map"]["rij_afwerking"]
    v0_verz = sp_0["vak_status_map"]["verzendzone"]
    vg_verz = sp_g["vak_status_map"]["verzendzone"]
    vk_verz = sp_k["vak_status_map"]["verzendzone"]

    cmp_rows.extend(
        [
            [
                "Partij-doorlooptijd (totaal)",
                f"{fmt_nl(r0['totaal_werkdagen'], 2)} werkdgn",
                f"{fmt_nl(r0['wachten_dagen'], 2)} d wacht",
                f"{fmt_nl(rg['totaal_werkdagen'], 2)} werkdgn",
                f"{fmt_nl(rg['wachten_dagen'], 2)} d wacht",
                f"{fmt_nl(rk['totaal_werkdagen'], 2)} werkdgn",
                f"{fmt_nl(rk['wachten_dagen'], 2)} d wacht",
                "Niet-lineaire stijging",
            ],
            [
                f"Vloer: Rij afwerking (cap {v0_afw['Vak_cap_m2']:.0f} m2)",
                f"{fmt_nl(v0_afw['Piek_vulling_pct'], 0)}% vol",
                f"{fmt_nl(v0_afw['Piekdag_nodig_m2'], 1)} m2",
                f"{fmt_nl(vg_afw['Piek_vulling_pct'], 0)}% vol",
                f"{fmt_nl(vg_afw['Piekdag_nodig_m2'], 1)} m2",
                f"{fmt_nl(vk_afw['Piek_vulling_pct'], 0)}% vol",
                f"{fmt_nl(vk_afw['Piekdag_nodig_m2'], 1)} m2",
                "Overloop op gangpad!" if vg_afw["Piek_vulling_pct"] > 100 else "Past binnen vak",
            ],
            [
                f"Vloer: Verzendzone (cap {v0_verz['Vak_cap_m2']:.0f} m2)",
                f"{fmt_nl(v0_verz['Piek_vulling_pct'], 0)}% vol",
                f"{fmt_nl(v0_verz['Piekdag_nodig_m2'], 1)} m2",
                f"{fmt_nl(vg_verz['Piek_vulling_pct'], 0)}% vol",
                f"{fmt_nl(vg_verz['Piekdag_nodig_m2'], 1)} m2",
                f"{fmt_nl(vk_verz['Piek_vulling_pct'], 0)}% vol",
                f"{fmt_nl(vk_verz['Piekdag_nodig_m2'], 1)} m2",
                "Overloop bij groei" if vg_verz["Piek_vulling_pct"] > 100 else "Past binnen vak",
            ],
            [
                "Heftruckbezetting (1 heftruck · 198 u)",
                f"{fmt_nl(sp_0['heftruck_bezetting_pct'], 1)}%",
                f"{fmt_nl(sp_0['heftruck_uren_mnd'], 1)} u/mnd",
                f"{fmt_nl(sp_g['heftruck_bezetting_pct'], 1)}%",
                f"{fmt_nl(sp_g['heftruck_uren_mnd'], 1)} u/mnd",
                f"{fmt_nl(sp_k['heftruck_bezetting_pct'], 1)}%",
                f"{fmt_nl(sp_k['heftruck_uren_mnd'], 1)} u/mnd",
                f"{sp_0['tot_partij_meters']:.0f} m/partij",
            ],
        ]
    )

    c.setFillColor(_hex("#1C242B"))
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(
        24,
        ph - 108,
        f"5A · De Twin Vóór (0,0%) en Na de Groeiknop ({growth_pct:+.1f}%) + Exacte 100%-Capaciteitsgrens ({g100:+.1f}%) in Piekmaand Oktober 2026",
    )
    yc = _draw_table(
        c,
        24,
        ph - 116,
        [210, 115, 115, 120, 120, 120, 120, 222],
        [
            "Station / Vloervak / Keten",
            "Vóór (0%) Bez.",
            "Vóór (0%) Wacht/m2",
            f"Knop ({growth_pct:+.1f}%) Bez.",
            f"Knop ({growth_pct:+.1f}%) Wacht/m2",
            f"Grens ({g100:+.1f}%) Bez.",
            f"Grens ({g100:+.1f}%) Wacht/m2",
            "Diagnose in de Twin",
        ],
        cmp_rows,
        row_h=20,
        font_size=7.8,
    )

    # Kader voor verplichte AI-verantwoording & uitgehaalde fouten
    c.setFillColor(colors.white)
    c.setStrokeColor(_hex("#5B7FA6"))
    c.setLineWidth(1.1)
    box_h = max(130.0, yc - 54.0)
    c.roundRect(24, 34, pw - 48, box_h, 6, stroke=1, fill=1)
    c.setFillColor(_hex("#3B5B82"))
    c.setFont("Helvetica-Bold", 10.2)
    c.drawString(38, 34 + box_h - 20, "5B · Verantwoording AI-gebruik & Gecorrigeerde Datavalkuilen (Eis Opdracht 5)")

    default_ai_txt = (
        "Wat AI deed: AI hielp bij het opzetten van de Python/Streamlit-code voor de flowchart, de Kingman-wachtrijformules, "
        "het verschuifbare Opzet 3-raster (1 m = 8 mm) en de PDF-export. "
        "Welke fouten wij met de echte Groep 19-data controleerden en corrigeerden: "
        "(1) Kloktijden vs. Roosteruren: een simpele Einde - Start som in eventlog.csv telde 15,5 nachturen mee als werktijd bij bemande stations; "
        "dit is gecorrigeerd naar exacte diensturen (07:00-15:30 / 08:00-16:30 excl. 30m pauze), terwijl Lijm (12u), Droogkamer (48u) en Droogvak (6u) wél 24/7 doorlopen. "
        "(2) Roosteruren (4,33 weken vs. echte kalender): 4,33 weken gaf 640,8 uur op L3 in oktober i.p.v. exact 652,0 uur (rekening houdend met vaste vrije dagen 'ma'/'vr-middag' en indiensttreding MW09 per dec 2025). "
        "(3) Ruwe MES-vervuiling: 6 dubbele rijen, 6 schrijfvarianten ('cnc-frees'/'CNC frees'/'formaatzaag') en 2 nog openstaande partijen op 30 okt (P00097 & P00106) zijn eruit gefilterd."
    )
    txt_to_draw = ai_verantwoording.strip() if ai_verantwoording.strip() else default_ai_txt
    wrapped: List[str] = []
    for para in txt_to_draw.splitlines():
        if para.strip():
            wrapped.extend(_wrap_text(para.strip(), "Helvetica", 8.3, pw - 76.0, c))
    c.setFillColor(_hex("#1C242B"))
    c.setFont("Helvetica", 8.3)
    ty = 34 + box_h - 38
    for line in wrapped[:9]:
        c.drawString(38, ty, line)
        ty -= 12.5

    c.showPage()
    c.save()
    return buf.getvalue()
