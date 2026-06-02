"""
Alert engine — generates actionable maintenance alerts from all AI outputs.
"""
from dataclasses import dataclass, field
from typing import List
import time

@dataclass
class Alert:
    alert_id: str
    transformer_id: str
    timestamp: float
    level: str          # "INFO", "WARNING", "CRITICAL"
    module: str         # "LSTM", "DUVAL", "THERMAL", "RUL"
    message: str
    recommended_action: str

_alert_store: List[Alert] = []

def evaluate_alerts(transformer_id: str, reading: dict,
                    anomaly: dict, duval: dict, thermal: dict, rul: dict) -> List[Alert]:
    """Evaluate all conditions and generate alerts."""
    new_alerts = []
    ts = time.time()

    # 1. LSTM anomaly alert
    if anomaly.get("is_anomaly"):
        ratio = anomaly.get("severity_ratio", 1)
        level = "CRITICAL" if ratio > 3 else "WARNING"
        new_alerts.append(Alert(
            alert_id=f"{transformer_id}-LSTM-{int(ts)}",
            transformer_id=transformer_id,
            timestamp=ts,
            level=level,
            module="LSTM",
            message=f"Anomaly detected — reconstruction error {ratio:.1f}x above threshold. "
                    f"Possible incipient fault developing.",
            recommended_action="Schedule inspection within 72 hours. Review DGA trend.",
        ))

    # 2. Duval fault alert
    if duval.get("fault_code") not in ("N", None):
        sev = duval.get("severity", "Low")
        level = "CRITICAL" if sev == "Critical" else "WARNING" if sev in ("High", "Medium") else "INFO"
        new_alerts.append(Alert(
            alert_id=f"{transformer_id}-DUVAL-{int(ts)}",
            transformer_id=transformer_id,
            timestamp=ts,
            level=level,
            module="DUVAL",
            message=f"{duval['description']} detected in {transformer_id}. "
                    f"CH4={duval['pct_ch4']}% C2H4={duval['pct_c2h4']}% C2H2={duval['pct_c2h2']}%",
            recommended_action=_duval_action(duval["fault_code"]),
        ))

    # 3. Thermal limit alert
    if thermal.get("thermal_limit_exceeded"):
        hs = thermal.get("predicted_hot_spot", 0)
        new_alerts.append(Alert(
            alert_id=f"{transformer_id}-THERMAL-{int(ts)}",
            transformer_id=transformer_id,
            timestamp=ts,
            level="CRITICAL",
            module="THERMAL",
            message=f"Hot-spot temperature {hs}°C exceeds IEEE C57.91 limit of 120°C on {transformer_id}.",
            recommended_action=f"Reduce load immediately. Max safe load: {thermal.get('max_safe_mva')} MVA.",
        ))

    # 4. RUL warning
    rul_years = rul.get("rul_years", 999)
    if rul_years < 5:
        new_alerts.append(Alert(
            alert_id=f"{transformer_id}-RUL-{int(ts)}",
            transformer_id=transformer_id,
            timestamp=ts,
            level="WARNING",
            module="RUL",
            message=f"{transformer_id} estimated end-of-life in {rul_years} years ({rul.get('eol_year')}). "
                    f"Insulation DP={rul.get('current_dp')}.",
            recommended_action="Initiate CAPEX planning for transformer replacement.",
        ))

    _alert_store.extend(new_alerts)
    # Keep last 100 alerts
    if len(_alert_store) > 100:
        _alert_store[:] = _alert_store[-100:]

    return new_alerts

def get_all_alerts() -> List[dict]:
    return [vars(a) for a in reversed(_alert_store[-20:])]

def _duval_action(code: str) -> str:
    actions = {
        "PD":  "Monitor closely. Check for moisture ingress and void formation.",
        "T1":  "Inspect cooling system. Check oil circulation pumps.",
        "T2":  "Reduce load by 15%. Schedule oil sampling in 48 hours.",
        "T3":  "Immediate load reduction. High thermal fault — risk of insulation failure.",
        "D1":  "Inspect tap changer contacts. Low-energy arcing detected.",
        "D2":  "EMERGENCY: High-energy arcing. Consider immediate de-energization.",
        "DT":  "Mixed fault — thermal and arcing. Urgent inspection required.",
    }
    return actions.get(code, "Monitor and re-sample.")
