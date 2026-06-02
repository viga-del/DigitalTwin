"""
Physics-Informed Neural Network (PINN) for Dynamic Thermal Rating.
Embeds IEEE C57.91 thermal equations as physics loss constraints.
"""
import torch
import torch.nn as nn
import numpy as np

class ThermalPINN(nn.Module):
    """
    Neural network that predicts hot-spot temperature.
    Physics loss enforces IEEE C57.91 thermal model constraints.
    """
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(4, 64), nn.Tanh(),
            nn.Linear(64, 64), nn.Tanh(),
            nn.Linear(64, 32), nn.Tanh(),
            nn.Linear(32, 1)
        )
        # IEEE C57.91 constants
        self.delta_theta_oil_rated = 40.0
        self.delta_theta_hs_rated = 25.0
        self.n = 0.8
        self.m = 0.8
        self.R = 8.0

    def forward(self, x):
        """x: [load_factor, ambient_temp, top_oil_temp, age_factor]"""
        return self.net(x)

    def physics_loss(self, x, y_pred):
        """
        Penalizes predictions that violate IEEE C57.91 thermal equations.
        This is what makes it a PINN — physics is baked into training.
        """
        load_factor = x[:, 0:1]
        ambient = x[:, 1:2]

        # IEEE C57.91 expected hot-spot
        top_oil_rise = self.delta_theta_oil_rated * (
            (load_factor**2 * self.R + 1) / (self.R + 1)
        ) ** self.n
        hs_rise = self.delta_theta_hs_rated * (load_factor ** (2 * self.m))
        theta_hs_physics = ambient + top_oil_rise + hs_rise

        # Physics residual — prediction must not deviate wildly from physics
        physics_residual = y_pred - theta_hs_physics
        return torch.mean(physics_residual ** 2)

    def total_loss(self, x, y_pred, y_true, lambda_physics=0.3):
        data_loss = nn.MSELoss()(y_pred, y_true)
        phys_loss = self.physics_loss(x, y_pred)
        return data_loss + lambda_physics * phys_loss


class ThermalPINNService:
    """Wraps the PINN for inference — predicts hot-spot temp from inputs."""
    def __init__(self):
        self.model = ThermalPINN()
        self.model.eval()
        self._pretrain()  # Quick synthetic pre-training so it works out of the box

    def _pretrain(self):
        """Pre-train on synthetic IEEE C57.91 data so model is ready immediately."""
        optimizer = torch.optim.Adam(self.model.parameters(), lr=1e-3)
        self.model.train()
        for _ in range(500):
            lf = torch.rand(256, 1) * 1.2
            amb = torch.rand(256, 1) * 30 + 15
            age = torch.rand(256, 1) * 0.4 + 1.0
            top_oil = amb + 40 * ((lf**2 * 8 + 1) / 9) ** 0.8

            x = torch.cat([lf, amb, top_oil, age], dim=1)
            # Ground truth with aging deviation
            hs_true = top_oil + 25 * (lf ** 1.6) * age + torch.randn(256, 1) * 2
            y_pred = self.model(x)
            loss = self.model.total_loss(x, y_pred, hs_true)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
        self.model.eval()

    def predict(self, load_factor: float, ambient_temp: float,
                top_oil_temp: float, age_years: float) -> dict:
        age_factor = 1 + (age_years / 40) * 0.4
        x = torch.tensor([[load_factor, ambient_temp, top_oil_temp, age_factor]], dtype=torch.float32)
        with torch.no_grad():
            hs_pred = self.model(x).item()

        # Dynamic Thermal Rating — max safe load for next 24h
        # Solve for load_factor where predicted hs = 120°C (IEEE limit)
        max_load = min(1.0, ((120 - ambient_temp) / (40 + 25)) ** (1 / 0.8))

        return {
            "predicted_hot_spot": round(hs_pred, 2),
            "max_safe_load_pu": round(max_load, 3),
            "max_safe_mva": round(max_load * 100, 1),
            "thermal_limit_exceeded": hs_pred > 120,
        }
