import sqlite3
import threading
from typing import List, Dict

class TelemetryDatabase:
    def __init__(self, db_path: str = "edge_telemetry.db"):
        self.db_path = db_path
        self._lock = threading.Lock()
        self._init_schema()

    def _init_schema(self):
        with self._lock, sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS telemetry (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sensor_id INTEGER,
                    temperature_c REAL,
                    filtered_temp_c REAL,
                    voltage_v REAL,
                    filtered_voltage_v REAL,
                    health_status TEXT,
                    timestamp REAL
                )
            """)

    def insert_record(self, data: Dict):
        with self._lock, sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO telemetry (
                    sensor_id, temperature_c, filtered_temp_c,
                    voltage_v, filtered_voltage_v, health_status, timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                data["sensor_id"], data["temperature_c"], data["filtered_temp_c"],
                data["voltage_v"], data["filtered_voltage_v"], data["health_status"],
                data["timestamp"]
            ))

    def fetch_recent(self, limit: int = 10) -> List[Dict]:
        with self._lock, sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM telemetry ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
            return [dict(row) for row in rows]
