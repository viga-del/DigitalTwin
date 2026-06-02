"""
NeuroTwin FastAPI backend — main entry point.
Serves REST endpoints and WebSocket for real-time dashboard.
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import asyncio, json, time
from dataclasses import asdict

from simulator import simulators
from models.pinn_thermal import ThermalPINNService
from models.lstm_autoencoder import AnomalyDetectorService
from models.rul_predictor import estimate_rul, what_if_simulation
from services.duval_analysis import classify_duval
from services.alert_engine import evaluate_alerts, get_all_alerts

app = FastAPI(title="NeuroTwin API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# Initialize AI services (one per transformer)
pinn_services = {tid: ThermalPINNService() for tid in simulators}
anomaly_services = {tid: AnomalyDetectorService() for tid in simulators}

print("✅ NeuroTwin AI models initialized.")

# ─── REST Endpoints ────────────────────────────────────────────────────────────

@app.get("/api/transformers")
def list_transformers():
    return {"transformers": list(simulators.keys())}

@app.get("/api/snapshot/{transformer_id}")
def get_snapshot(transformer_id: str):
    """Get full AI-enriched snapshot for one transformer."""
    if transformer_id not in simulators:
        return {"error": "Unknown transformer"}
    return _build_snapshot(transformer_id)

@app.get("/api/alerts")
def get_alerts():
    return {"alerts": get_all_alerts()}

class WhatIfRequest(BaseModel):
    transformer_id: str
    overload_factor: float
    duration_hours: float

@app.post("/api/whatif")
def what_if(req: WhatIfRequest):
    sim = simulators.get(req.transformer_id)
    if not sim:
        return {"error": "Unknown transformer"}
    reading = sim.step()
    result = what_if_simulation(
        current_dp=reading.insulation_dp,
        overload_factor=req.overload_factor,
        ambient_temp=reading.ambient_temp,
        duration_hours=req.duration_hours,
    )
    return result

class FaultInjectRequest(BaseModel):
    transformer_id: str
    fault_type: str  # "thermal_t2", "arcing_d2", "partial_discharge", "normal"

@app.post("/api/inject_fault")
def inject_fault(req: FaultInjectRequest):
    sim = simulators.get(req.transformer_id)
    if not sim:
        return {"error": "Unknown transformer"}
    sim.inject_fault(req.fault_type)
    return {"status": "injected", "fault": req.fault_type, "transformer": req.transformer_id}

# ─── WebSocket — real-time streaming ──────────────────────────────────────────

@app.websocket("/ws/live")
async def websocket_live(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            payload = {}
            for tid in simulators:
                payload[tid] = _build_snapshot(tid)
            await websocket.send_text(json.dumps(payload))
            await asyncio.sleep(2)  # Push update every 2 seconds
    except WebSocketDisconnect:
        pass

# ─── Core snapshot builder ─────────────────────────────────────────────────────

def _build_snapshot(transformer_id: str) -> dict:
    sim = simulators[transformer_id]
    reading = sim.step()
    r = asdict(reading)

    # PINN thermal prediction
    thermal = pinn_services[transformer_id].predict(
        load_factor=reading.load_factor,
        ambient_temp=reading.ambient_temp,
        top_oil_temp=reading.top_oil_temp,
        age_years=sim.age_years,
    )

    # LSTM anomaly detection
    anomaly = anomaly_services[transformer_id].update(r)

    # Duval Triangle DGA diagnosis
    duval = classify_duval(reading.methane, reading.ethylene, reading.acetylene)

    # RUL estimation
    rul = estimate_rul(
        current_dp=reading.insulation_dp,
        avg_hot_spot=thermal["predicted_hot_spot"],
    )

    # Alert evaluation
    alerts = evaluate_alerts(transformer_id, r, anomaly, duval, thermal, rul)

    return {
        "sensor": r,
        "thermal": thermal,
        "anomaly": anomaly,
        "duval": duval,
        "rul": rul,
        "active_alerts": [vars(a) for a in alerts],
        "color_code": _color_code(thermal, anomaly, duval),
    }

def _color_code(thermal: dict, anomaly: dict, duval: dict) -> str:
    """Traffic-light health indicator for 3D visualization."""
    if thermal.get("thermal_limit_exceeded") or duval.get("fault_code") in ("D2", "T3"):
        return "RED"
    if anomaly.get("is_anomaly") or duval.get("fault_code") not in ("N", None):
        return "YELLOW"
    return "GREEN"
