import random
import struct
import time
from typing import Tuple

START_BYTE = 0xAA
END_BYTE = 0x55

def compute_crc8(data: bytes) -> int:
    """Computes standard CRC-8 checksum to detect UART transmission corruption."""
    crc = 0x00
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 0x80:
                crc = ((crc << 1) ^ 0x07) & 0xFF
            else:
                crc = (crc << 1) & 0xFF
    return crc

def generate_uart_packet(sensor_id: int = 1, inject_noise: bool = True) -> bytes:
    """Packs simulated ADC sensor telemetry into a framed binary UART packet."""
    temp_c = round(random.uniform(28.0, 42.0), 2)
    voltage_v = round(random.uniform(3.25, 3.35), 3)

    # Inject occasional hardware spike or bit corruption
    if inject_noise and random.random() < 0.08:
        voltage_v = round(random.uniform(4.8, 5.5), 3)  # Over-voltage fault

    payload = struct.pack(">Bff", sensor_id, temp_c, voltage_v)
    crc = compute_crc8(payload)

    # Simulate 3% UART EMI bit-flip corruption after CRC calculation
    if inject_noise and random.random() < 0.03:
        corrupted = bytearray(payload)
        corrupted[2] ^= 0xFF
        payload = bytes(corrupted)

    return bytes([START_BYTE]) + payload + bytes([crc, END_BYTE])

def parse_uart_packet(packet: bytes) -> Tuple[bool, dict]:
    """Validates framing bytes and CRC-8 checksum before unpacking telemetry."""
    if len(packet) != 12 or packet[0] != START_BYTE or packet[-1] != END_BYTE:
        return False, {"error": "Invalid frame alignment"}

    payload = packet[1:10]
    received_crc = packet[10]

    if compute_crc8(payload) != received_crc:
        return False, {"error": "CRC-8 checksum mismatch (EMI noise)"}

    sensor_id, temp_c, voltage_v = struct.unpack(">Bff", payload)
    return True, {
        "sensor_id": sensor_id,
        "temperature_c": round(temp_c, 2),
        "voltage_v": round(voltage_v, 3),
        "timestamp": time.time()
    }
