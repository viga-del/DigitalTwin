/**
 * What-If simulation panel — lets operators test overload scenarios.
 */
import { useState } from 'react';

const API = 'http://localhost:8000';

export default function WhatIfPanel({ transformerId }) {
  const [overload, setOverload] = useState(1.2);
  const [duration, setDuration] = useState(4);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  const run = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API}/api/whatif`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ transformer_id: transformerId, overload_factor: overload, duration_hours: duration }),
      });
      setResult(await res.json());
    } finally { setLoading(false); }
  };

  const recColor = result?.recommendation?.startsWith('SAFE') ? '#00e676'
    : result?.recommendation?.startsWith('RISKY') ? '#ffea00' : '#ff1744';

  return (
    <div style={{ background: '#111827', borderRadius: 10, padding: 16, border: '1px solid #334466' }}>
      <div style={{ fontSize: 13, fontWeight: 700, color: '#40c4ff', marginBottom: 12 }}>
        🔬 What-If Overload Simulation
      </div>
      <div style={{ display: 'flex', gap: 12, alignItems: 'center', flexWrap: 'wrap' }}>
        <label style={{ fontSize: 12, color: '#8899aa' }}>
          Overload Factor (p.u.)
          <input type="number" min="0.5" max="2.0" step="0.05" value={overload}
            onChange={e => setOverload(parseFloat(e.target.value))}
            style={{ display: 'block', marginTop: 4, background: '#1e2d40', border: '1px solid #334466',
                     color: '#e0e6f0', borderRadius: 6, padding: '4px 8px', width: 100 }} />
        </label>
        <label style={{ fontSize: 12, color: '#8899aa' }}>
          Duration (hours)
          <input type="number" min="1" max="72" step="1" value={duration}
            onChange={e => setDuration(parseFloat(e.target.value))}
            style={{ display: 'block', marginTop: 4, background: '#1e2d40', border: '1px solid #334466',
                     color: '#e0e6f0', borderRadius: 6, padding: '4px 8px', width: 100 }} />
        </label>
        <button onClick={run} disabled={loading}
          style={{ marginTop: 16, background: '#1565c0', color: '#fff', border: 'none',
                   borderRadius: 8, padding: '8px 18px', cursor: 'pointer', fontWeight: 600 }}>
          {loading ? 'Simulating...' : 'Run Simulation'}
        </button>
      </div>
      {result && (
        <div style={{ marginTop: 12, display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8 }}>
          {[
            ['Predicted Hot-Spot', `${result.predicted_hot_spot}°C`],
            ['DP Loss', result.dp_loss],
            ['DP After', result.dp_after],
            ['Life Consumed', `${result.life_consumed_pct}%`],
            ['Equiv. Normal Aging', `${result.equivalent_normal_aging_hours}h`],
            ['Recommendation', result.recommendation],
          ].map(([k, v], i) => (
            <div key={i} style={{ background: '#1e2d40', borderRadius: 8, padding: '8px 10px' }}>
              <div style={{ fontSize: 10, color: '#8899aa' }}>{k}</div>
              <div style={{ fontSize: 13, fontWeight: 600,
                            color: k === 'Recommendation' ? recColor : '#e0e6f0' }}>{v}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
