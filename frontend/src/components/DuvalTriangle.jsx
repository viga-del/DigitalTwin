/**
 * Duval Triangle visualization — SVG-based triangle with fault zone labels
 * and a dot showing current gas ratios.
 */
export default function DuvalTriangle({ pctCH4 = 0, pctC2H4 = 0, pctC2H2 = 0, faultCode = 'N' }) {
  const size = 220;
  const cx = size / 2, cy = size * 0.85;
  const h = size * 0.8;

  // Triangle vertices (equilateral)
  const A = [cx, cy - h];           // top — C2H2
  const B = [cx - size / 2, cy];    // bottom-left — CH4
  const C = [cx + size / 2, cy];    // bottom-right — C2H4

  // Convert ternary coordinates to 2D point
  const toXY = (ch4, c2h4, c2h2) => {
    const total = ch4 + c2h4 + c2h2 || 1;
    const a = c2h2 / total, b = ch4 / total;
    const x = A[0] * a + B[0] * b + C[0] * (1 - a - b);
    const y = A[1] * a + B[1] * b + C[1] * (1 - a - b);
    return [x, y];
  };

  const [dotX, dotY] = toXY(pctCH4, pctC2H4, pctC2H2);
  const faultColors = { PD:'#40c4ff', T1:'#69f0ae', T2:'#ffea00', T3:'#ff6d00', D1:'#ff9100', D2:'#ff1744', DT:'#e040fb', N:'#00e676' };
  const dotColor = faultColors[faultCode] || '#ffffff';

  return (
    <div style={{ background: '#111827', borderRadius: 10, padding: 12, textAlign: 'center' }}>
      <div style={{ fontSize: 12, color: '#8899aa', marginBottom: 6 }}>Duval Triangle — DGA Diagnosis</div>
      <svg width={size} height={size * 0.95} viewBox={`0 0 ${size} ${size * 0.95}`}>
        {/* Triangle */}
        <polygon points={`${A} ${B} ${C}`} fill="#1a2a4a" stroke="#334466" strokeWidth="1.5" />
        {/* Zone labels */}
        <text x={cx} y={A[1] - 8} textAnchor="middle" fill="#8899aa" fontSize="9">C2H2</text>
        <text x={B[0] - 4} y={B[1] + 14} textAnchor="middle" fill="#8899aa" fontSize="9">CH4</text>
        <text x={C[0] + 4} y={C[1] + 14} textAnchor="middle" fill="#8899aa" fontSize="9">C2H4</text>
        {/* Fault zone labels inside triangle */}
        <text x={cx} y={cy - h * 0.15} textAnchor="middle" fill="#ff174488" fontSize="8">D2</text>
        <text x={cx - 30} y={cy - h * 0.3} textAnchor="middle" fill="#ff910088" fontSize="8">D1</text>
        <text x={cx + 35} y={cy - h * 0.25} textAnchor="middle" fill="#ff6d0088" fontSize="8">T3</text>
        <text x={cx + 20} y={cy - h * 0.1} textAnchor="middle" fill="#ffea0088" fontSize="8">T2</text>
        <text x={cx - 20} y={cy - h * 0.08} textAnchor="middle" fill="#69f0ae88" fontSize="8">T1</text>
        <text x={cx - 50} y={cy - h * 0.05} textAnchor="middle" fill="#40c4ff88" fontSize="8">PD</text>
        {/* Current reading dot */}
        <circle cx={dotX} cy={dotY} r={6} fill={dotColor} opacity={0.9} />
        <circle cx={dotX} cy={dotY} r={10} fill="none" stroke={dotColor} strokeWidth="1.5" opacity={0.5} />
      </svg>
      <div style={{ fontSize: 13, fontWeight: 700, color: dotColor, marginTop: 4 }}>
        {faultCode === 'N' ? '✅ Normal' : `⚠ ${faultCode}`}
      </div>
    </div>
  );
}
