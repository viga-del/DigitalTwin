/**
 * NeuroTwin Dashboard — main application.
 * Connects to backend WebSocket for real-time data, with HTTP polling fallback.
 */
import { useState, useEffect, useRef, useCallback } from 'react';
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, ReferenceLine } from 'recharts';
import Transformer3D from './components/Transformer3D';
import MetricCard from './components/MetricCard';
import AlertPanel from './components/AlertPanel';
import DuvalTriangle from './components/DuvalTriangle';
import RULGauge from './components/RULGauge';
import WhatIfPanel from './components/WhatIfPanel';

const API = 'http://localhost:8000';
const WS_URL = 'ws://localhost:8000/ws/live';
const TRANSFORMERS = ['TR-01', 'TR-02', 'TR-03'];
const MAX_HISTORY = 60;

export default function App() {
  const [selected, setSelected] = useState('TR-01');
  const [liveData, setLiveData] = useState({});
  const [history, setHistory] = useState({});
  const [allAlerts, setAllAlerts] = useState([]);
  const [faultInject, setFaultInject] = useState('normal');
  const [connected, setConnected] = useState(false);
  const ws = useRef(null);

  const processData = useCallback((data) => {
    setLiveData(data);
    setHistory(prev => {
      const next = { ...prev };
      Object.entries(data).forEach(([tid, snap]) => {
        const arr = prev[tid] || [];
        const point = {
          t: new Date().toLocaleTimeString(),
          hs: snap.thermal?.predicted_hot_spot,
          load: snap.sensor?.load_factor,
          anomaly: snap.anomaly?.anomaly_score,
        };
        next[tid] = [...arr.slice(-MAX_HISTORY + 1), point];
      });
      return next;
    });
    const alerts = Object.values(data).flatMap(s => s.active_alerts || []);
    if (alerts.length) setAllAlerts(prev => [...prev.slice(-50), ...alerts]);
  }, []);

  // HTTP polling fallback — fetches all 3 transformers every 2s
  const pollHTTP = useCallback(async () => {
    try {
      const results = await Promise.all(
        TRANSFORMERS.map(tid =>
          fetch(`${API}/api/snapshot/${tid}`).then(r => r.json())
        )
      );
      const data = {};
      TRANSFORMERS.forEach((tid, i) => { data[tid] = results[i]; });
      processData(data);
    } catch (e) {
      console.error('Poll error:', e);
    }
  }, [processData]);

  useEffect(() => {
    let pollInterval = null;

    const connectWS = () => {
      try {
        ws.current = new WebSocket(WS_URL);

        ws.current.onopen = () => {
          setConnected(true);
          // Stop polling if WS connects
          if (pollInterval) { clearInterval(pollInterval); pollInterval = null; }
        };

        ws.current.onmessage = e => {
          try { processData(JSON.parse(e.data)); } catch {}
        };

        ws.current.onerror = () => {
          setConnected(false);
          // Fall back to HTTP polling
          if (!pollInterval) {
            pollHTTP();
            pollInterval = setInterval(pollHTTP, 2000);
          }
        };

        ws.current.onclose = () => {
          setConnected(false);
          if (!pollInterval) {
            pollHTTP();
            pollInterval = setInterval(pollHTTP, 2000);
          }
          // Retry WS after 5s
          setTimeout(connectWS, 5000);
        };
      } catch {
        setConnected(false);
        if (!pollInterval) {
          pollHTTP();
          pollInterval = setInterval(pollHTTP, 2000);
        }
      }
    };

    // Start with HTTP poll immediately so data shows right away
    pollHTTP();
    pollInterval = setInterval(pollHTTP, 2000);
    connectWS();

    return () => {
      ws.current?.close();
      if (pollInterval) clearInterval(pollInterval);
    };
  }, [pollHTTP, processData]);

  const snap = liveData[selected] || {};
  const sensor = snap.sensor || {};
  const thermal = snap.thermal || {};
  const anomaly = snap.anomaly || {};
  const duval = snap.duval || {};
  const rul = snap.rul || {};
  const colorCode = snap.color_code || 'GREEN';
  const hist = history[selected] || [];

  const injectFault = async (fault) => {
    await fetch(`${API}/api/inject_fault`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ transformer_id: selected, fault_type: fault }),
    });
    setFaultInject(fault);
  };

  const statusColor = { GREEN: '#00e676', YELLOW: '#ffea00', RED: '#ff1744' };
  const sc = statusColor[colorCode] || '#00e676';

  return (
    <div style={{ minHeight: '100vh', background: '#0a0e1a', color: '#e0e6f0', padding: 20 }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
        <div>
          <h1 style={{ fontSize: 22, fontWeight: 800, color: '#40c4ff', letterSpacing: 1 }}>
            ⚡ NeuroTwin
          </h1>
          <div style={{ fontSize: 12, color: '#8899aa' }}>
            AI-Driven Digital Twin — Predictive Maintenance for Power Transformers
            <span style={{ marginLeft: 12, color: connected ? '#00e676' : '#ffea00' }}>
              {connected ? '● Live WebSocket' : '● HTTP Polling'}
            </span>
          </div>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          {TRANSFORMERS.map(tid => {
            const c = statusColor[liveData[tid]?.color_code] || '#334466';
            return (
              <button key={tid} onClick={() => setSelected(tid)}
                style={{ background: selected === tid ? '#1565c0' : '#111827',
                         border: `2px solid ${selected === tid ? c : '#334466'}`,
                         color: c, borderRadius: 8, padding: '6px 16px',
                         cursor: 'pointer', fontWeight: 700, fontSize: 13 }}>
                <span style={{ display: 'inline-block', width: 8, height: 8, borderRadius: '50%',
                               background: c, marginRight: 6 }} />
                {tid}
              </button>
            );
          })}
        </div>
      </div>

      {/* No data warning */}
      {!snap.sensor && (
        <div style={{ background: '#1e2d40', border: '1px solid #ffea00', borderRadius: 10,
                      padding: 14, marginBottom: 16, color: '#ffea00', fontSize: 13 }}>
          ⏳ Connecting to backend at {API} — make sure the backend is running on port 8000...
        </div>
      )}

      {/* Main grid */}
      <div style={{ display: 'grid', gridTemplateColumns: '320px 1fr', gap: 16 }}>
        {/* Left column */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <Transformer3D colorCode={colorCode} transformerId={selected} />
          <div style={{ display: 'flex', gap: 8, alignItems: 'center', justifyContent: 'center' }}>
            <div style={{ width: 12, height: 12, borderRadius: '50%', background: sc }} />
            <span style={{ color: sc, fontWeight: 700, fontSize: 14 }}>{colorCode} — {
              colorCode === 'GREEN' ? 'Healthy' : colorCode === 'YELLOW' ? 'Warning' : 'Critical'
            }</span>
          </div>
          <RULGauge healthIndex={rul.health_index} rulYears={rul.rul_years} eolYear={rul.eol_year} />
          <DuvalTriangle pctCH4={duval.pct_ch4} pctC2H4={duval.pct_c2h4}
                         pctC2H2={duval.pct_c2h2} faultCode={duval.fault_code} />
        </div>

        {/* Right column */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          {/* KPI cards */}
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
            <MetricCard label="Hot-Spot Temp" value={thermal.predicted_hot_spot ?? '--'}
              unit="°C" status={thermal.thermal_limit_exceeded ? 'critical' : 'normal'} sub="PINN Predicted" />
            <MetricCard label="Top Oil Temp" value={sensor.top_oil_temp ?? '--'}
              unit="°C" status={sensor.top_oil_temp > 90 ? 'warning' : 'normal'} />
            <MetricCard label="Load Factor" value={sensor.load_factor ?? '--'}
              unit="p.u." status={sensor.load_factor > 1.0 ? 'critical' : 'normal'} />
            <MetricCard label="Max Safe Load" value={thermal.max_safe_mva ?? '--'}
              unit="MVA" status="info" sub="Next 24h DTR" />
            <MetricCard label="Anomaly Score" value={anomaly.anomaly_score?.toFixed(4) ?? '--'}
              unit="" status={anomaly.is_anomaly ? 'critical' : 'normal'}
              sub={`Threshold: ${anomaly.threshold?.toFixed(4) ?? '--'}`} />
            <MetricCard label="Insulation DP" value={rul.current_dp ?? '--'}
              unit="" status={rul.current_dp < 400 ? 'critical' : rul.current_dp < 600 ? 'warning' : 'normal'}
              sub="EOL at DP=200" />
          </div>

          {/* Temperature trend */}
          <div style={{ background: '#111827', borderRadius: 10, padding: 16, border: '1px solid #1e2d40' }}>
            <div style={{ fontSize: 12, color: '#8899aa', marginBottom: 8 }}>
              Hot-Spot Temperature Trend (PINN Predicted)
            </div>
            <ResponsiveContainer width="100%" height={160}>
              <LineChart data={hist}>
                <XAxis dataKey="t" tick={{ fontSize: 9, fill: '#8899aa' }} interval={9} />
                <YAxis tick={{ fontSize: 9, fill: '#8899aa' }} domain={['auto', 'auto']} />
                <Tooltip contentStyle={{ background: '#1e2d40', border: 'none', fontSize: 11 }} />
                <ReferenceLine y={120} stroke="#ff1744" strokeDasharray="4 2"
                  label={{ value: 'IEEE Limit', fill: '#ff1744', fontSize: 9 }} />
                <Line type="monotone" dataKey="hs" stroke="#ff6d00" dot={false} strokeWidth={2} name="Hot-Spot °C" />
              </LineChart>
            </ResponsiveContainer>
          </div>

          {/* Load + Anomaly chart */}
          <div style={{ background: '#111827', borderRadius: 10, padding: 16, border: '1px solid #1e2d40' }}>
            <div style={{ fontSize: 12, color: '#8899aa', marginBottom: 8 }}>
              Load Factor & LSTM Anomaly Score
            </div>
            <ResponsiveContainer width="100%" height={140}>
              <LineChart data={hist}>
                <XAxis dataKey="t" tick={{ fontSize: 9, fill: '#8899aa' }} interval={9} />
                <YAxis yAxisId="left" tick={{ fontSize: 9, fill: '#8899aa' }} />
                <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 9, fill: '#8899aa' }} />
                <Tooltip contentStyle={{ background: '#1e2d40', border: 'none', fontSize: 11 }} />
                <Line yAxisId="left" type="monotone" dataKey="load" stroke="#40c4ff" dot={false} strokeWidth={2} name="Load (p.u.)" />
                <Line yAxisId="right" type="monotone" dataKey="anomaly" stroke="#e040fb" dot={false} strokeWidth={1.5} name="Anomaly Score" />
              </LineChart>
            </ResponsiveContainer>
          </div>

          {/* DGA gases */}
          <div style={{ background: '#111827', borderRadius: 10, padding: 16, border: '1px solid #1e2d40' }}>
            <div style={{ fontSize: 12, color: '#8899aa', marginBottom: 10 }}>DGA Gas Concentrations (ppm)</div>
            <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
              {[['H₂', sensor.hydrogen, '#40c4ff'], ['CH₄', sensor.methane, '#69f0ae'],
                ['C₂H₄', sensor.ethylene, '#ffea00'], ['C₂H₂', sensor.acetylene, '#ff6d00'],
                ['CO', sensor.co, '#8899aa'], ['CO₂', sensor.co2, '#8899aa']].map(([g, v, c]) => (
                <div key={g} style={{ background: '#1e2d40', borderRadius: 8, padding: '8px 14px', minWidth: 80 }}>
                  <div style={{ fontSize: 10, color: '#8899aa' }}>{g}</div>
                  <div style={{ fontSize: 16, fontWeight: 700, color: c }}>{v?.toFixed(1) ?? '--'}</div>
                </div>
              ))}
            </div>
            {duval.fault_code && duval.fault_code !== 'N' && (
              <div style={{ marginTop: 10, padding: '8px 12px', background: '#ff174422',
                            border: '1px solid #ff174466', borderRadius: 8, fontSize: 13, color: '#ff6d00' }}>
                ⚠ Duval Diagnosis: {duval.description}
              </div>
            )}
          </div>

          {/* Fault injection */}
          <div style={{ background: '#111827', borderRadius: 10, padding: 16, border: '1px solid #334466' }}>
            <div style={{ fontSize: 12, color: '#8899aa', marginBottom: 10 }}>🧪 Demo: Inject Fault Scenario</div>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              {[['normal', 'Normal', '#00e676'], ['thermal_t2', 'Thermal T2', '#ffea00'],
                ['arcing_d2', 'Arcing D2', '#ff1744'], ['partial_discharge', 'Partial Discharge', '#40c4ff']].map(([f, label, c]) => (
                <button key={f} onClick={() => injectFault(f)}
                  style={{ background: faultInject === f ? `${c}33` : '#1e2d40',
                           border: `1px solid ${faultInject === f ? c : '#334466'}`,
                           color: c, borderRadius: 8, padding: '6px 14px',
                           cursor: 'pointer', fontSize: 12, fontWeight: 600 }}>
                  {label}
                </button>
              ))}
            </div>
          </div>

          {/* What-If */}
          <WhatIfPanel transformerId={selected} />

          {/* Alerts */}
          <div style={{ background: '#111827', borderRadius: 10, padding: 16, border: '1px solid #334466' }}>
            <div style={{ fontSize: 13, fontWeight: 700, color: '#e0e6f0', marginBottom: 10 }}>
              🔔 Active Alerts
            </div>
            <AlertPanel alerts={allAlerts.slice(-5)} />
          </div>
        </div>
      </div>
    </div>
  );
}
