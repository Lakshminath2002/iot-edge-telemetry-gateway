import os
import unittest
from hardware_sim import generate_uart_packet, parse_uart_packet, compute_crc8
from signal_processor import EdgeSignalProcessor
from database import TelemetryDatabase


class TestHardwareProtocol(unittest.TestCase):
    def test_valid_uart_packet_roundtrip(self):
        packet = generate_uart_packet(sensor_id=42, inject_noise=False)
        is_valid, data = parse_uart_packet(packet)

        self.assertTrue(is_valid)
        self.assertEqual(data["sensor_id"], 42)
        self.assertTrue(28.0 <= data["temperature_c"] <= 42.0)
        self.assertTrue(3.25 <= data["voltage_v"] <= 3.35)

    def test_corrupted_crc_rejection(self):
        packet = bytearray(generate_uart_packet(sensor_id=1, inject_noise=False))
        # Flip a bit inside the payload after CRC generation
        packet[3] ^= 0xFF
        is_valid, error_info = parse_uart_packet(bytes(packet))

        self.assertFalse(is_valid)
        self.assertIn("CRC-8", error_info["error"])

    def test_invalid_frame_boundaries(self):
        bad_packet = b"\x00\x01\x02\x03"
        is_valid, error_info = parse_uart_packet(bad_packet)

        self.assertFalse(is_valid)
        self.assertEqual(error_info["error"], "Invalid frame alignment")


class TestSignalProcessor(unittest.TestCase):
    def test_ema_smoothing_and_normal_status(self):
        dsp = EdgeSignalProcessor(alpha=0.5)
        r1 = dsp.process({"sensor_id": 1, "temperature_c": 30.0, "voltage_v": 3.30, "timestamp": 1.0})
        r2 = dsp.process({"sensor_id": 1, "temperature_c": 34.0, "voltage_v": 3.34, "timestamp": 2.0})

        self.assertEqual(r1["filtered_temp_c"], 30.0)
        self.assertEqual(r2["filtered_temp_c"], 32.0)  # 0.5 * 34 + 0.5 * 30
        self.assertEqual(r2["health_status"], "NORMAL")

    def test_over_voltage_fault_detection(self):
        dsp = EdgeSignalProcessor(alpha=0.25)
        fault_reading = dsp.process({
            "sensor_id": 1,
            "temperature_c": 31.0,
            "voltage_v": 4.95,  # Exceeds 3.6V safe rail limit
            "timestamp": 3.0
        })
        self.assertEqual(fault_reading["health_status"], "CRITICAL_VOLTAGE_FAULT")


class TestTelemetryDatabase(unittest.TestCase):
    def setUp(self):
        self.test_db_path = "test_temp_telemetry.db"
        self.db = TelemetryDatabase(db_path=self.test_db_path)

    def tearDown(self):
        if os.path.exists(self.test_db_path):
            os.remove(self.test_db_path)

    def test_insert_and_fetch_recent(self):
        sample = {
            "sensor_id": 7,
            "temperature_c": 35.2,
            "filtered_temp_c": 34.8,
            "voltage_v": 3.31,
            "filtered_voltage_v": 3.305,
            "health_status": "NORMAL",
            "timestamp": 1700000000.0
        }
        self.db.insert_record(sample)
        records = self.db.fetch_recent(limit=5)

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["sensor_id"], 7)
        self.assertEqual(records[0]["health_status"], "NORMAL")


if __name__ == "__main__":
    unittest.main(verbosity=2)
