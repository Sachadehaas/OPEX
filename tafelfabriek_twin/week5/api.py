"""FastAPI backend voor de Week 5 Digital Twin (Groep 19 · Opzet 3).

Wordt automatisch op de achtergrond gestart door Streamlit op http://127.0.0.1:8502
zodat je maar 1 commando (`streamlit run app.py`) hoeft te draaien, maar wél een echte
REST-API + caching-laag hebt. Kan ook los gedraaid worden met:
    uvicorn week5.api:app --port 8502
"""

from __future__ import annotations

from functools import lru_cache
import socket
import threading
from typing import Any, Dict, List, Optional

from week4 import loader as w4l
from week5 import layout as w5ly, loader as w5l, twin_model as w5m

BACKEND_HOST = "127.0.0.1"
BACKEND_PORT = 8502
_BACKEND_LOCK = threading.Lock()
_BACKEND_STARTED = False


@lru_cache(maxsize=1)
def get_bundle():
    w4_ds = w4l.load_and_clean_dataset()
    ds5 = w5l.load_week5_dataset(w4_ds=w4_ds)
    params = w5m.extract_twin_parameters(ds5)
    return ds5, params


def create_fastapi_app():
    from fastapi import FastAPI
    from pydantic import BaseModel

    api = FastAPI(title="De Tafelfabriek · Digital Twin API (Groep 19)", version="1.0.0")

    class GrowthReq(BaseModel):
        vak_caps_m2: Dict[str, float]
        ref_periode: str = "2026-10"

    @api.get("/health")
    def health() -> Dict[str, Any]:
        ds5, _ = get_bundle()
        return {"status": "ok", "eventlog_rows": len(ds5.eventlog), "mes_dir": ds5.mes_dir}

    @api.get("/w5/monthly")
    def monthly(growth_pct: float = 0.0, target_periode: Optional[str] = None) -> List[Dict[str, Any]]:
        ds5, params = get_bundle()
        tp = [target_periode] if target_periode else None
        df = w5m.compute_monthly_twin_table(ds5, params, growth_pct=growth_pct, demand_source="MES_en_ERP", target_periodes=tp)
        return df.to_dict(orient="records")

    @api.get("/w5/validation")
    def validation(periode_choice: str = "2026-10") -> Dict[str, Any]:
        ds5, params = get_bundle()
        res = w5m.compute_validation_table(ds5, params, periode_choice=periode_choice)
        return {**res, "table": res["table"].to_dict(orient="records")}

    @api.post("/w5/growth-curve")
    def growth_curve(req: GrowthReq) -> Dict[str, Any]:
        ds5, params = get_bundle()
        res = w5m.evaluate_growth_curve(ds5, params, req.vak_caps_m2, ref_periode=req.ref_periode)
        return {**res, "curve_df": res["curve_df"].to_dict(orient="records")}

    return api


try:
    app = create_fastapi_app()
except ImportError:
    app = None


def _is_port_open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=0.25):
            return True
    except OSError:
        return False


def ensure_backend_started(host: str = BACKEND_HOST, port: int = BACKEND_PORT) -> Dict[str, str]:
    """Start de FastAPI-backend automatisch in een achtergrond-thread als FastAPI & Uvicorn beschikbaar zijn.

    Valt geruisloos terug op de directe Python-engine als `fastapi` of `uvicorn` niet geïnstalleerd zijn.
    """
    global _BACKEND_STARTED
    if app is None:
        return {"mode": "direct", "url": ""}

    if _is_port_open(host, port):
        _BACKEND_STARTED = True
        return {"mode": "fastapi", "url": f"http://{host}:{port}"}

    with _BACKEND_LOCK:
        if _BACKEND_STARTED or _is_port_open(host, port):
            _BACKEND_STARTED = True
            return {"mode": "fastapi", "url": f"http://{host}:{port}"}

        try:
            import uvicorn
        except ImportError:
            return {"mode": "direct", "url": ""}

        # Warm de data-bundle één keer op zodat eerste API-call direct snel is
        get_bundle()
        cfg = uvicorn.Config(app, host=host, port=port, log_level="warning")
        server = uvicorn.Server(cfg)
        t = threading.Thread(target=server.run, daemon=True, name="w5-fastapi-backend")
        t.start()
        _BACKEND_STARTED = True
        return {"mode": "fastapi", "url": f"http://{host}:{port}"}
