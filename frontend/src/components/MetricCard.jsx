/**
 * Metric card — displays a single KPI with color-coded status.
 */
export default function MetricCard({ label, value, unit, status = 'normal', sub }) {
  const colors = { normal: '#00e676', warning: '#ffea00', critical: '#ff1744', info: '#40c4ff' };
  const color = colors[status] || colors.normal;
  return (
    <div style={{
      background: '#111827', border: `1px solid ${color}33`,
      borderRadius: 10, padding: '14px 18px', minWidth: 140,
    }}>
      <div style={{ fontSize: 11, color: '#8899aa', textTransform: 'uppercase', letterSpacing: 1 }}>{label}</div>
      <div style={{ fontSize: 26, fontWeight: 700, color, marginTop: 4 }}>
        {value}<span style={{ fontSize: 13, fontWeight: 400, marginLeft: 4, color: '#8899aa' }}>{unit}</span>
      </div>
      {sub && <div style={{ fontSize: 11, color: '#8899aa', marginTop: 2 }}>{sub}</div>}
    </div>
  );
}
