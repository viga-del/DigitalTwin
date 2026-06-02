"""
Remaining Useful Life (RUL) prediction.
Uses Arrhenius thermal aging model on insulation Degree of Polymerization (DP).
"""
import numpy as np

# IEEE C57.91 — insulation end-of-life at DP = 200
DP_NEW = 1000.0
DP_EOL = 200.0
THETA_REF = 98.0  # Reference temperature °C

def aging_acceleration_factor(hot_spot_temp: float) -> float:
    """Arrhenius equation — how much faster insulation ages vs reference."""
    return 2 ** ((hot_spot_temp - THETA_REF) / 6.0)

def estimate_rul(current_dp: float, avg_hot_spot: float,
                 load_profile: list = None) -> dict:
    """
    Estimate remaining useful life in years.
    Simulates forward in time until DP reaches 200.
    """
    dp = current_dp
    hours = 0
    dt = 1.0  # 1-hour steps

    # Use provided load profile or constant average
    if load_profile is None:
        aaf = aging_acceleration_factor(avg_hot_spot)
        dp_loss_per_hour = aaf * 0.0005  # calibrated degradation rate
        if dp_loss_per_hour <= 0:
            return {"rul_years": 999, "eol_year": 2099, "current_dp": round(dp, 1)}
        hours_remaining = (dp - DP_EOL) / dp_loss_per_hour
    else:
        # Simulate with varying load profile
        while dp > DP_EOL and hours < 200_000:
            temp = load_profile[hours % len(load_profile)]
            aaf = aging_acceleration_factor(temp)
            dp -= aaf * 0.0005 * dt
            hours += dt

    rul_years = hours / 8760 if load_profile else (dp - DP_EOL) / (aging_acceleration_factor(avg_hot_spot) * 0.0005 * 8760)
    rul_years = max(0, rul_years)

    import datetime
    eol_year = datetime.datetime.now().year + int(rul_years)

    return {
        "rul_years": round(rul_years, 1),
        "eol_year": eol_year,
        "current_dp": round(current_dp, 1),
        "dp_consumed_pct": round((DP_NEW - current_dp) / (DP_NEW - DP_EOL) * 100, 1),
        "health_index": round(max(0, (current_dp - DP_EOL) / (DP_NEW - DP_EOL) * 100), 1),
    }

def what_if_simulation(current_dp: float, overload_factor: float,
                        ambient_temp: float, duration_hours: float) -> dict:
    """
    Simulate impact of emergency overload on transformer lifespan.
    Returns DP loss and equivalent normal aging hours consumed.
    """
    # Hot-spot under overload (simplified IEEE C57.91)
    hs_overload = ambient_temp + 40 * ((overload_factor**2 * 8 + 1) / 9)**0.8 + 25 * overload_factor**1.6
    aaf = aging_acceleration_factor(hs_overload)
    dp_loss = aaf * 0.0005 * duration_hours
    equivalent_normal_hours = aaf * duration_hours

    return {
        "overload_factor": overload_factor,
        "predicted_hot_spot": round(hs_overload, 1),
        "dp_loss": round(dp_loss, 3),
        "dp_after": round(max(DP_EOL, current_dp - dp_loss), 1),
        "equivalent_normal_aging_hours": round(equivalent_normal_hours, 1),
        "life_consumed_pct": round(dp_loss / (DP_NEW - DP_EOL) * 100, 3),
        "recommendation": "SAFE" if hs_overload < 140 else "RISKY — accelerated aging" if hs_overload < 180 else "CRITICAL — avoid",
    }
