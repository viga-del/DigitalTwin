# NeuroTwin — AI-Driven Digital Twin for Power Transformers

## Project Structure
```
DigitalTwin/
├── backend/
│   ├── main.py                    # FastAPI server, REST + WebSocket APIs
│   ├── simulator.py               # Synthetic sensor data generator
│   ├── models/
│   │   ├── pinn_thermal.py        # Physics-Informed Neural Network (PINN) for DTR
│   │   ├── lstm_autoencoder.py    # LSTM Autoencoder for anomaly detection
│   │   └── rul_predictor.py       # Remaining Useful Life (Arrhenius model)
│   └── services/
│       ├── duval_analysis.py      # Duval Triangle DGA fault classification
│       └── alert_engine.py        # Automated alert generation
├── frontend/
│   └── src/
│       ├── App.jsx                # Main dashboard
│       └── components/
│           ├── Transformer3D.jsx  # Three.js 3D transformer model
│           ├── MetricCard.jsx     # KPI display cards
│           ├── AlertPanel.jsx     # Alert display
│           ├── DuvalTriangle.jsx  # SVG Duval Triangle visualization
│           ├── RULGauge.jsx       # Circular RUL health gauge
│           └── WhatIfPanel.jsx    # What-If overload simulation UI
├── requirements.txt
└── start.bat                      # One-click startup
```

## Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+

### Run
```bash
# Option 1: One-click
start.bat

# Option 2: Manual
# Terminal 1 — Backend
cd backend
pip install -r ../requirements.txt
uvicorn main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm start
```

- Dashboard: http://localhost:3000
- API Docs (Swagger): http://localhost:8000/docs

## Architecture

### Phase 1 — Edge Simulation
`simulator.py` generates realistic multimodal sensor streams:
- Thermal: top-oil temp, hot-spot, ambient (IEEE C57.91 model)
- Electrical: load MVA, current, power factor
- DGA: H₂, CH₄, C₂H₄, C₂H₂, CO, CO₂ (ppm)
- Mechanical: oil moisture, acidity

### Phase 2 — Hybrid Modeling
- **PINN** (`pinn_thermal.py`): Neural network with IEEE C57.91 physics loss
- **LSTM Autoencoder** (`lstm_autoencoder.py`): Trained on healthy data; anomaly = high reconstruction error

### Phase 3 — AI Pipeline
- **DTR**: PINN predicts real-time hot-spot + max safe MVA for next 24h
- **Anomaly Detection**: LSTM reconstruction error vs. 3-sigma threshold
- **Duval Triangle**: CH₄/C₂H₄/C₂H₂ ratios → PD/T1/T2/T3/D1/D2/DT classification

### Phase 4 — RUL
- Arrhenius thermal aging model on insulation DP
- What-If simulation: test overload impact before committing

## API Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/transformers` | List all transformer IDs |
| GET | `/api/snapshot/{id}` | Full AI snapshot for one transformer |
| GET | `/api/alerts` | All recent alerts |
| POST | `/api/whatif` | Run overload simulation |
| POST | `/api/inject_fault` | Inject fault for demo |
| WS | `/ws/live` | Real-time streaming (2s interval) |

## Demo Scenarios
1. **Normal operation** — all green, healthy DGA, DP declining slowly
2. **Thermal T2 fault** — inject via UI → CH₄/C₂H₄ spike → Duval shifts → LSTM anomaly → alert
3. **High-energy arcing D2** — C₂H₂ spike → critical alert → red 3D model
4. **What-If overload** — set 1.3 p.u. for 8 hours → see DP loss and life consumed
