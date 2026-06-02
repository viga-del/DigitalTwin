"""
LSTM Autoencoder for anomaly detection.
Trained on healthy transformer data; reconstruction error flags faults.
"""
import torch
import torch.nn as nn
import numpy as np
from collections import deque

class LSTMAutoencoder(nn.Module):
    def __init__(self, input_size=5, hidden_size=32, seq_len=24):
        super().__init__()
        self.seq_len = seq_len
        # Encoder
        self.encoder = nn.LSTM(input_size, hidden_size, batch_first=True)
        # Decoder
        self.decoder = nn.LSTM(hidden_size, hidden_size, batch_first=True)
        self.output_layer = nn.Linear(hidden_size, input_size)

    def forward(self, x):
        # x: (batch, seq_len, input_size)
        _, (hidden, cell) = self.encoder(x)
        # Repeat hidden state across sequence for decoder
        decoder_input = hidden.permute(1, 0, 2).repeat(1, self.seq_len, 1)
        decoded, _ = self.decoder(decoder_input)
        return self.output_layer(decoded)


class AnomalyDetectorService:
    """
    Maintains a rolling window of sensor readings.
    Flags anomalies when reconstruction error exceeds learned threshold.
    """
    SEQ_LEN = 24
    FEATURES = ["hot_spot_temp", "load_factor", "top_oil_temp",
                 "hydrogen", "methane"]

    def __init__(self):
        self.model = LSTMAutoencoder(input_size=5, hidden_size=32, seq_len=self.SEQ_LEN)
        self.model.eval()
        self.buffer = deque(maxlen=self.SEQ_LEN)
        self.threshold = 0.0
        self._pretrain()

    def _pretrain(self):
        """Pre-train on synthetic healthy data."""
        optimizer = torch.optim.Adam(self.model.parameters(), lr=1e-3)
        self.model.train()
        for _ in range(300):
            # Synthetic healthy sequences
            batch = []
            for _ in range(32):
                t = np.arange(self.SEQ_LEN)
                seq = np.stack([
                    70 + 10 * np.sin(t / 4) + np.random.randn(self.SEQ_LEN) * 1,
                    0.7 + 0.2 * np.sin(t / 4) + np.random.randn(self.SEQ_LEN) * 0.02,
                    60 + 8 * np.sin(t / 4) + np.random.randn(self.SEQ_LEN) * 0.8,
                    50 + np.random.randn(self.SEQ_LEN) * 3,
                    30 + np.random.randn(self.SEQ_LEN) * 2,
                ], axis=1)
                batch.append(seq)
            x = torch.tensor(np.array(batch), dtype=torch.float32)
            # Normalize
            x_norm = (x - x.mean(dim=1, keepdim=True)) / (x.std(dim=1, keepdim=True) + 1e-8)
            x_hat = self.model(x_norm)
            loss = nn.MSELoss()(x_hat, x_norm)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()

        # Set threshold as 3-sigma of reconstruction error on healthy data
        self.model.eval()
        errors = []
        for _ in range(100):
            t = np.arange(self.SEQ_LEN)
            seq = np.stack([
                70 + 10 * np.sin(t / 4) + np.random.randn(self.SEQ_LEN),
                0.7 + 0.2 * np.sin(t / 4) + np.random.randn(self.SEQ_LEN) * 0.02,
                60 + 8 * np.sin(t / 4) + np.random.randn(self.SEQ_LEN) * 0.8,
                50 + np.random.randn(self.SEQ_LEN) * 3,
                30 + np.random.randn(self.SEQ_LEN) * 2,
            ], axis=1)
            x = torch.tensor(seq[np.newaxis], dtype=torch.float32)
            x_norm = (x - x.mean(dim=1, keepdim=True)) / (x.std(dim=1, keepdim=True) + 1e-8)
            with torch.no_grad():
                x_hat = self.model(x_norm)
            errors.append(nn.MSELoss()(x_hat, x_norm).item())
        self.threshold = np.mean(errors) + 3 * np.std(errors)

    def update(self, reading: dict) -> dict:
        """Feed one reading; returns anomaly score and alert if threshold exceeded."""
        vec = [
            reading["hot_spot_temp"],
            reading["load_factor"],
            reading["top_oil_temp"],
            reading["hydrogen"],
            reading["methane"],
        ]
        self.buffer.append(vec)

        if len(self.buffer) < self.SEQ_LEN:
            return {"anomaly_score": 0.0, "is_anomaly": False, "threshold": self.threshold}

        seq = np.array(list(self.buffer), dtype=np.float32)
        x = torch.tensor(seq[np.newaxis], dtype=torch.float32)
        x_norm = (x - x.mean(dim=1, keepdim=True)) / (x.std(dim=1, keepdim=True) + 1e-8)
        with torch.no_grad():
            x_hat = self.model(x_norm)
        score = nn.MSELoss()(x_hat, x_norm).item()

        return {
            "anomaly_score": round(score, 6),
            "threshold": round(self.threshold, 6),
            "is_anomaly": score > self.threshold,
            "severity_ratio": round(score / (self.threshold + 1e-9), 3),
        }
