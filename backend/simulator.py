"""
Synthetic transformer sensor data simulator.
Generates realistic multimodal data streams for demo/testing.
"""
import numpy as np
import time
from dataclasses import dataclass, asdict

@dataclass
class TransformerReading:
    transformer_id: str
    timestamp: float
    # Thermal
    top_oil_temp: float       # °C
    ambient_temp: float       # °C
    hot_spot_temp: float      # °C (calculated)
    # Electrical
    load_mva: float
    rated_mva: float
    load_factor: float        # per unit
    voltage_kv: float
    current_a: float
    power_factor: float
    # DGA gases (ppm)
    hydrogen: float
    methane: float
    ethylene: float
    acetylene: float
    co: float
    co2: float
    # Mechanical
    oil_moisture_ppm: float
    oil_acidity: float
    # Derived
    insulation_dp: float      # Degree of Polymerization (200=end-of-life, 1000=new)
    health_index: float       # 0-100
    fault_state: str          # "normal", "thermal", "arcing", "partial_discharge"

class TransformerSimulator:
    def __init__(self, transformer_id: str, rated_mva: float = 100.0, age_years: float = 10.0):
        self.transformer_id = transformer_id
        self.rated_mva = rated_mva
        self.age_years = age_years
        self.t = 0
        # Aging degrades insulation DP from 1000 (new) toward 200 (end-of-life)
        self.insulation_dp = max(200, 1000 - age_years * 40)
        self.fault_state = "normal"
        self.fault_severity = 0.0  # 0-1, grows over time if fault injected

    def inject_fault(self, fault_type: str):
        """Inject a fault for demo purposes."""
        self.fault_state = fault_type
        self.fault_severity = 0.01

    def step(self) -> TransformerReading:
        self.t += 1
        dt_hours = 0.25  # 15-minute intervals

        # Ambient temperature — daily cycle
        ambient = 30 + 10 * np.sin(2 * np.pi * self.t / 96) + np.random.normal(0, 0.5)

        # Load — daily demand curve with noise
        load_factor = 0.6 + 0.3 * np.sin(2 * np.pi * self.t / 96 - np.pi / 2) + np.random.normal(0, 0.03)
        load_factor = np.clip(load_factor, 0.1, 1.2)
        load_mva = load_factor * self.rated_mva

        # IEEE C57.91 thermal model
        delta_theta_oil_rated = 40.0   # rated top-oil rise
        delta_theta_hs_rated = 25.0    # rated hot-spot rise over top-oil
        n = 0.8  # oil exponent
        m = 0.8  # winding exponent
        R = 8.0  # ratio of load losses to no-load losses

        top_oil_rise = delta_theta_oil_rated * ((load_factor**2 * R + 1) / (R + 1)) ** n
        hs_rise = delta_theta_hs_rated * (load_factor ** (2 * m))

        # Aging factor — older transformers run hotter
        aging_factor = 1 + (self.age_years / 40) * 0.3
        top_oil_temp = ambient + top_oil_rise * aging_factor + np.random.normal(0, 0.8)
        hot_spot_temp = top_oil_temp + hs_rise * aging_factor + np.random.normal(0, 0.5)

        # DGA baseline (healthy)
        h2 = 50 + np.random.normal(0, 3)
        ch4 = 30 + np.random.normal(0, 2)
        c2h4 = 20 + np.random.normal(0, 1.5)
        c2h2 = 1 + np.random.normal(0, 0.2)
        co = 200 + np.random.normal(0, 10)
        co2 = 2000 + np.random.normal(0, 50)

        # Fault injection modifies sensor readings
        if self.fault_state != "normal":
            self.fault_severity = min(1.0, self.fault_severity + 0.005)
            s = self.fault_severity

            if self.fault_state == "thermal_t2":
                hot_spot_temp += s * 200
                ch4 += s * 500
                c2h4 += s * 800
                h2 += s * 100
            elif self.fault_state == "arcing_d2":
                c2h2 += s * 300
                c2h4 += s * 200
                h2 += s * 400
                hot_spot_temp += s * 80
            elif self.fault_state == "partial_discharge":
                h2 += s * 600
                ch4 += s * 100
                c2h2 += s * 5

        # Insulation aging (Arrhenius model)
        theta_ref = 98.0
        aging_rate = 2 ** ((hot_spot_temp - theta_ref) / 6)
        self.insulation_dp -= (aging_rate * dt_hours * 0.001)
        self.insulation_dp = max(200, self.insulation_dp)

        health_index = np.clip((self.insulation_dp - 200) / 800 * 100, 0, 100)

        return TransformerReading(
            transformer_id=self.transformer_id,
            timestamp=time.time(),
            top_oil_temp=round(top_oil_temp, 2),
            ambient_temp=round(ambient, 2),
            hot_spot_temp=round(hot_spot_temp, 2),
            load_mva=round(load_mva, 2),
            rated_mva=self.rated_mva,
            load_factor=round(load_factor, 3),
            voltage_kv=220.0 + np.random.normal(0, 0.5),
            current_a=round(load_mva * 1000 / (np.sqrt(3) * 220), 2),
            power_factor=round(0.92 + np.random.normal(0, 0.01), 3),
            hydrogen=round(max(0, h2), 2),
            methane=round(max(0, ch4), 2),
            ethylene=round(max(0, c2h4), 2),
            acetylene=round(max(0, c2h2), 2),
            co=round(max(0, co), 2),
            co2=round(max(0, co2), 2),
            oil_moisture_ppm=round(15 + self.age_years * 0.5 + np.random.normal(0, 1), 2),
            oil_acidity=round(0.05 + self.age_years * 0.003 + np.random.normal(0, 0.002), 4),
            insulation_dp=round(self.insulation_dp, 1),
            health_index=round(health_index, 1),
            fault_state=self.fault_state,
        )

# Global simulators for 3 transformers
simulators = {
    "TR-01": TransformerSimulator("TR-01", rated_mva=100, age_years=5),
    "TR-02": TransformerSimulator("TR-02", rated_mva=150, age_years=18),
    "TR-03": TransformerSimulator("TR-03", rated_mva=100, age_years=28),
}
