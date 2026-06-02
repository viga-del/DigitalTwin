/**
 * RUL Gauge — circular gauge showing remaining useful life percentage.
 */
export default function RULGauge({ healthIndex = 100, rulYears = 30, eolYear = 2055 }) {
  const radius = 60, stroke = 10;
  const circumference = 2 * Math.PI * radius;
  const pct = Math.max(0, Math.min(100, healthIndex));
  const dashOffset = circumference * (1 - pct / 100);
  const color = pct > 60 ? '#00e676' : pct > 30 ? '#ffea00' : '#ff1744';

  return (
    <div style={{ background: '#111827', borderRadius: 10, padding: 16, textAlign: 'center',
                  border: `1px solid ${color}33` }}>
      <div style={{ fontSize: 12, color: '#8899aa', marginBottom: 8 }}>Insulation Health / RUL</div>
      <svg width={150} height={150} viewBox="0 0 150 150">
        <circle cx={75} cy={75} r={radius} fill="none" stroke="#1e2d40" strokeWidth={stroke} />
        <circle cx={75} cy={75} r={radius} fill="none" stroke={color} strokeWidth={stroke}
          strokeDasharray={circumference} strokeDashoffset={dashOffset}
          strokeLinecap="round" transform="rotate(-90 75 75)" />
        <text x={75} y={70} textAnchor="middle" fill={color} fontSize="22" fontWeight="bold">
          {Math.round(pct)}%
        </text>
        <text x={75} y={90} textAnchor="middle" fill="#8899aa" fontSize="10">Health Index</text>
      </svg>
      <div style={{ color, fontWeight: 700, fontSize: 14 }}>{rulYears} years remaining</div>
      <div style={{ color: '#8899aa', fontSize: 12 }}>Est. EOL: {eolYear}</div>
    </div>
  );
}
