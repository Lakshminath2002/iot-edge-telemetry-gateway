import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from hardware_sim import generate_uart_packet, parse_uart_packet
from signal_processor import EdgeSignalProcessor
from database import TelemetryDatabase

db = TelemetryDatabase()
processor = EdgeSignalProcessor(alpha=0.25)
stats = {"packets_received": 0, "crc_errors": 0, "faults_detected": 0}

def acquisition_loop():
    """Background worker simulating continuous 2Hz UART hardware polling."""
    while True:
        raw_frame = generate_uart_packet(sensor_id=101, inject_noise=True)
        stats["packets_received"] += 1

        is_valid, payload = parse_uart_packet(raw_frame)
        if not is_valid:
            stats["crc_errors"] += 1
            print(f"[UART DROP] {payload['error']}")
        else:
            processed = processor.process(payload)
            if processed["health_status"] != "NORMAL":
                stats["faults_detected"] += 1
            db.insert_record(processed)
            print(
                f"[OK] T={processed['filtered_temp_c']}°C | "
                f"V={processed['filtered_voltage_v']}V | Status={processed['health_status']}"
            )
        time.sleep(0.5)

class GatewayAPIHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            self._send_json({"gateway_status": "ONLINE", "metrics": stats})
        elif self.path == "/telemetry":
            self._send_json({"recent_readings": db.fetch_recent(limit=10)})
        else:
            self._send_json({"endpoints": ["/health", "/telemetry"]}, status=404)

    def _send_json(self, data: dict, status: int = 200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data, indent=2).encode("utf-8"))

    def log_message(self, format, *args):
        return  # Suppress noisy HTTP access logs in console

if __name__ == "__main__":
    worker = threading.Thread(target=acquisition_loop, daemon=True)
    worker.start()

    server = HTTPServer(("127.0.0.1", 8000), GatewayAPIHandler)
    print("IoT Edge Gateway running on http://127.0.0.1:8000 (Endpoints: /health, /telemetry)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down gateway safely.")
        server.server_close()
