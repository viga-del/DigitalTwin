/**
 * Alert panel — shows active maintenance alerts with severity color coding.
 */
export default function AlertPanel({ alerts = [] }) {
  const levelColor = { CRITICAL: '#ff1744', WARNING: '#ffea00', INFO: '#40c4ff' };
  const levelBg = { CRITICAL: '#ff174422', WARNING: '#ffea0022', INFO: '#40c4ff22' };

  if (!alerts.length) {
    return (
      <div style={{ background: '#111827', borderRadius: 10, padding: 16,
                    border: '1px solid #00e67633', color: '#00e676', fontSize: 13 }}>
        ✅ No active alerts — all systems nominal
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
      {alerts.map((a, i) => (
        <div key={i} style={{
          background: levelBg[a.level] || '#ffffff11',
          border: `1px solid ${levelColor[a.level] || '#ffffff33'}`,
          borderRadius: 10, padding: '12px 16px',
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ color: levelColor[a.level], fontWeight: 700, fontSize: 12 }}>
              [{a.level}] {a.module}
            </span>
            <span style={{ color: '#8899aa', fontSize: 11 }}>
              {new Date(a.timestamp * 1000).toLocaleTimeString()}
            </span>
          </div>
          <div style={{ color: '#e0e6f0', fontSize: 13, marginTop: 4 }}>{a.message}</div>
          <div style={{ color: '#8899aa', fontSize: 12, marginTop: 4 }}>
            → {a.recommended_action}
          </div>
        </div>
      ))}
    </div>
  );
}
