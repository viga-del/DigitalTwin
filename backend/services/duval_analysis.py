"""
Duval Triangle fault diagnosis.
Maps CH4/C2H4/C2H2 ratios to IEC fault categories.
"""

# Duval Triangle fault zones — defined by percentage boundaries
# Fault codes: PD, T1, T2, T3, D1, D2, DT
FAULT_DESCRIPTIONS = {
    "PD":  "Partial Discharge (< 300°C corona)",
    "T1":  "Thermal Fault T1 (< 300°C)",
    "T2":  "Thermal Fault T2 (300°C – 700°C)",
    "T3":  "Thermal Fault T3 (> 700°C)",
    "D1":  "Low-Energy Arcing (D1)",
    "D2":  "High-Energy Arcing (D2)",
    "DT":  "Mixed Thermal + Arcing (DT)",
    "N":   "Normal — No Fault Detected",
}

FAULT_SEVERITY = {
    "PD": "Medium", "T1": "Low", "T2": "Medium",
    "T3": "High", "D1": "High", "D2": "Critical",
    "DT": "High", "N": "None",
}

def classify_duval(methane: float, ethylene: float, acetylene: float) -> dict:
    """
    Implements Duval Triangle classification.
    Inputs: gas concentrations in ppm.
    Returns fault type, description, severity, and triangle coordinates.
    """
    total = methane + ethylene + acetylene
    if total < 1.0:
        return {"fault_code": "N", "description": FAULT_DESCRIPTIONS["N"],
                "severity": "None", "pct_ch4": 0, "pct_c2h4": 0, "pct_c2h2": 0}

    pct_ch4  = (methane   / total) * 100
    pct_c2h4 = (ethylene  / total) * 100
    pct_c2h2 = (acetylene / total) * 100

    # Duval Triangle zone boundaries (simplified polygon rules)
    fault_code = _duval_zone(pct_ch4, pct_c2h4, pct_c2h2)

    return {
        "fault_code": fault_code,
        "description": FAULT_DESCRIPTIONS[fault_code],
        "severity": FAULT_SEVERITY[fault_code],
        "pct_ch4":  round(pct_ch4, 1),
        "pct_c2h4": round(pct_c2h4, 1),
        "pct_c2h2": round(pct_c2h2, 1),
        "total_combustible_gas": round(total, 1),
    }

def _duval_zone(ch4: float, c2h4: float, c2h2: float) -> str:
    """
    Duval Triangle zone classification based on IEC 60599.
    Coordinates are percentages of (CH4, C2H4, C2H2).
    """
    # Partial Discharge: very high CH4, low C2H2
    if c2h2 < 4 and ch4 > 98:
        return "PD"
    # High-energy arcing D2: high C2H2 + C2H4
    if c2h2 > 29:
        return "D2"
    # Low-energy arcing D1: moderate C2H2
    if c2h2 > 13:
        return "D1"
    # Mixed DT zone
    if c2h2 > 4 and c2h4 > 20:
        return "DT"
    # Thermal T3: high C2H4, low C2H2
    if c2h4 > 50 and c2h2 < 4:
        return "T3"
    # Thermal T2
    if c2h4 > 20 and c2h2 < 4:
        return "T2"
    # Thermal T1
    if ch4 > 80 and c2h4 < 20 and c2h2 < 4:
        return "T1"
    return "N"
