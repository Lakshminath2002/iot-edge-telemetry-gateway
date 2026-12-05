from collections import deque
from typing import Dict

class EdgeSignalProcessor:
    """Applies real-time EMA low-pass filtering and hardware fault detection."""

    def __init__(self, alpha: float = 0.25, window_size: int = 50):
        self.alpha = alpha
        self.ema_temp = None
        self.ema_voltage = None
        self.history = deque(maxlen=window_size)

    def process(self, reading: Dict) -> Dict:
        raw_temp = reading["temperature_c"]
        raw_volt = reading["voltage_v"]

        # Initialize or update Exponential Moving Average (IIR Low-Pass Filter)
        if self.ema_temp is None:
            self.ema_temp = raw_temp
            self.ema_voltage = raw_volt
        else:
            self.ema_temp = self.alpha * raw_temp + (1 - self.alpha) * self.ema_temp
            self.ema_voltage = self.alpha * raw_volt + (1 - self.alpha) * self.ema_voltage

        # Hardware rail health evaluation (3.3V nominal logic rail)
        status = "NORMAL"
        if raw_volt > 3.6 or raw_volt < 3.0:
            status = "CRITICAL_VOLTAGE_FAULT"
        elif raw_temp > 40.0:
            status = "THERMAL_WARNING"

        enriched = {
            **reading,
            "filtered_temp_c": round(self.ema_temp, 2),
            "filtered_voltage_v": round(self.ema_voltage, 3),
            "health_status": status
        }
        self.history.append(enriched)
        return enriched
